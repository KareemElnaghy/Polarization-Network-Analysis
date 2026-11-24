"""D-M9 vLLM backend: logprob parsing on OpenAI-format responses, cache-key separation, single-writer concurrency, stop-at."""
import json
import math
import threading
import time

import pandas as pd
import pytest

from src.algorithms.llm import extract
from src.algorithms.llm.backends import BackendDown, MockBackend, Result, VLLMBackend, load_config, value_token_probs
from src.algorithms.llm.schema import SCHEMA, system_prompt, user_message
from src.algorithms.llm.store import Store

CFG = {"model": "m", "temperature": 0.0, "seed": 0, "prompt_version": "v2", "prob_method": "logprobs",
       "max_chars": {"parent": 1200, "body": 1200}, "parallel": 2, "max_retries": 3}
VCFG = {**CFG, "backend": "vllm", "base_url": "http://x:8000", "served_model": "qwen3.5-9b", "model": "qwen3.5-9b@vllm",
        "quant_label": "bf16", "num_predict": 60, "top_logprobs": 10, "down_after_s": 0}


def tok(t, lp=0.0, alts=None):
    return {"token": t, "logprob": lp, "top_logprobs": [{"token": a, "logprob": l} for a, l in (alts or [])]}


def test_merged_quote_token():
    content = [tok('{"'), tok("agreement"), tok('":"ag', math.log(0.7), [('":"ag', math.log(0.7)), ('":"dis', math.log(0.2)),
                                                                         ('":"neu', math.log(0.05)), ('":"', math.log(0.01))]),
               tok("ree"), tok('","'), tok("emotional_charge")]
    p = value_token_probs(content)
    assert p["agree"] == pytest.approx(0.7 / 0.95) and p["disagree"] == pytest.approx(0.2 / 0.95) and sum(p.values()) == pytest.approx(1)


def test_separate_value_token():
    content = [tok('{"'), tok("agreement"), tok('":"'), tok("dis", math.log(0.6), [("dis", math.log(0.6)), ("agree", math.log(0.3)),
                                                                                 ("neutral", math.log(0.1)), ("The", -1.0)]), tok("agree")]
    p = value_token_probs(content)
    assert p == pytest.approx({"agree": 0.3, "neutral": 0.1, "disagree": 0.6})


def test_spaced_json_and_value_with_trailing_quote():
    content = [tok('{"agreement'), tok('": "'), tok('neutral",', math.log(0.9), [('neutral",', math.log(0.9)), ('agree",', math.log(0.1))])]
    p = value_token_probs(content)
    assert p["neutral"] == pytest.approx(0.9) and p["disagree"] == 0


def test_missing_label_gives_none():
    content = [tok('{"'), tok("agreement"), tok('":"'), tok("xyz", -0.1, [("xyz", -0.1), ("foo", -2.0)])]
    assert value_token_probs(content) is None
    assert value_token_probs([tok('{"hostility":"none"}')]) is None
    assert value_token_probs([]) is None


class FakeResp:
    def __init__(self, j, code=200):
        self.j, self.status_code, self.text = j, code, json.dumps(j)

    def json(self):
        return self.j

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def openai_response(fields: dict, lp_agree=0.8):
    text = json.dumps(fields, separators=(",", ":"))
    head, val = '{"agreement":"', fields["agreement"]
    content = [tok('{"'), tok("agreement"), tok('":"'), tok(val[:3], math.log(lp_agree),
                                                           [(val[:3], math.log(lp_agree)), ("neutral", math.log(1 - lp_agree))]),
               tok(text[len(head) + 3:])]
    return {"choices": [{"message": {"content": text}, "logprobs": {"content": content}}], "usage": {"completion_tokens": 23}}


def test_vllm_request_and_parse(monkeypatch):
    b = VLLMBackend(VCFG)
    sent = {}
    fields = {"agreement": "disagree", "emotional_charge": "low", "hostility": "mild", "personal_attack": False}

    def post(url, json=None, timeout=None):
        sent.update(json)
        return FakeResp(openai_response(fields))
    monkeypatch.setattr(b.session, "post", post)
    r = b.extract("the parent", "the reply")
    assert r.fields == fields and r.n_tokens == 23 and r.probs["disagree"] == pytest.approx(0.8)
    # same prompt, schema and decoding as the Ollama backend (D-M9 non-negotiables)
    assert sent["messages"][0]["content"] == system_prompt("v2")
    assert sent["messages"][1]["content"] == user_message("the parent", "the reply", CFG["max_chars"]) and sent["messages"][1]["content"].startswith("PARENT:\n")
    assert sent["response_format"]["json_schema"]["schema"] == SCHEMA and list(SCHEMA["properties"])[0] == "agreement"
    assert (sent["temperature"], sent["seed"], sent["max_tokens"], sent["top_logprobs"], sent["logprobs"]) == (0.0, 0, 60, 10, True)
    assert sent["chat_template_kwargs"] == {"enable_thinking": False} and sent["model"] == "qwen3.5-9b"


def test_vllm_invalid_json_and_down(monkeypatch):
    from src.algorithms.llm.backends import InvalidOutput
    b = VLLMBackend(VCFG)
    monkeypatch.setattr(b.session, "post", lambda *a, **k: FakeResp({"choices": [{"message": {"content": "{bad"}}]}))
    with pytest.raises(InvalidOutput):
        b.extract("p", "r")
    monkeypatch.setattr(b.session, "post", lambda *a, **k: FakeResp({}, 503))
    with pytest.raises(BackendDown):
        b.extract("p", "r")


def test_load_config_vllm_overrides():
    v, o = load_config(backend="vllm"), load_config(backend="ollama")
    assert (v["model"], v["quant_label"], v["backend"]) == ("qwen3.5-9b@vllm", "bf16", "vllm")
    assert o["model"] == "qwen3.5:9b-q4_K_M" and o["backend"] == "ollama"
    for k in ("prompt_version", "temperature", "seed", "max_chars", "num_predict", "top_logprobs", "max_retries", "prob_method"):
        assert v[k] == o[k], k


def edges(n):
    return pd.DataFrame([{"week": f"w{i % 3}", "parent": f"p{i}", "body": f"b{i}"} for i in range(n)])


class InfoMock(MockBackend):
    def __init__(self, quant, **kw):
        super().__init__(**kw)
        self.q = quant

    def info(self):
        return {"quantization": self.q, "ollama_version": "x", "family": "f"}


def test_cache_key_separation_from_ollama_rows(tmp_path):
    s = Store(str(tmp_path / "s.db"))
    ollama_cfg = {**CFG, "model": "qwen3.5:9b-q4_K_M"}
    extract.run(edges(10), InfoMock("Q4_K_M"), s, ollama_cfg)
    vb = InfoMock("bf16")
    c = extract.run(edges(10), vb, s, {**CFG, "model": "qwen3.5-9b@vllm"})
    assert vb.calls == 10 and c["done"] == 10  # no cache hits on the Ollama rows
    keys = s.db.execute("SELECT model, quant, count(*) FROM extractions GROUP BY 1, 2 ORDER BY 1").fetchall()
    assert keys == [("qwen3.5-9b@vllm", "bf16", 10), ("qwen3.5:9b-q4_K_M", "Q4_K_M", 10)]


class SlowMock(MockBackend):
    def extract(self, parent, body):
        time.sleep(0.002)
        with self._lk:
            return super().extract(parent, body)

    def __init__(self, **kw):
        super().__init__(**kw)
        self._lk = threading.Lock()


def test_single_writer_under_concurrency(tmp_path):
    s = Store(str(tmp_path / "s.db"))
    writers = set()
    orig = s.put_many

    def spy(rows):
        writers.add(threading.current_thread().name)
        orig(rows)
    s.put_many = spy
    b = SlowMock()
    c = extract.run(edges(600), b, s, {**CFG, "concurrency": 64, "commit_every": 50})
    assert c["done"] == 600 and c["failed"] == 0 and c["no_probs"] == 0
    assert writers == {"sqlite-writer"}
    assert s.db.execute("SELECT count(*), count(DISTINCT pair_hash) FROM extractions").fetchone() == (600, 600)
    b2 = SlowMock()
    assert extract.run(edges(600), b2, s, {**CFG, "concurrency": 64})["to_run"] == 0 and b2.calls == 0


def test_stop_at_finishes_inflight_and_flushes(tmp_path):
    s = Store(str(tmp_path / "s.db"))
    stop_ts = time.time() + 0.3

    class Slow(MockBackend):
        def extract(self, parent, body):
            time.sleep(0.05)
            return super().extract(parent, body)
    b = Slow()
    c = extract.run(edges(2000), b, s, {**CFG, "concurrency": 16, "commit_every": 1000}, stop=lambda: time.time() >= stop_ts)
    n = s.db.execute("SELECT count(*) FROM extractions").fetchone()[0]
    assert 0 < c["done"] < 2000 and n == c["done"]  # every finished request is committed even though commit_every was not reached
    assert c["done"] + c["failed"] == b.calls  # no request was left in flight / lost


def test_backend_down_aborts(tmp_path):
    class Down(MockBackend):
        def extract(self, parent, body):
            raise BackendDown("dead")
    c = extract.run(edges(500), Down(), Store(str(tmp_path / "s.db")), {**CFG, "concurrency": 8})
    assert c["aborted"] and c["backend_down"] >= 1 and c["done"] == 0
