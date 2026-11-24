"""Backend-agnostic LLM interface. A backend maps (parent, body) -> Result; probabilities may be None."""
import hashlib
import json
import time
from dataclasses import dataclass

import requests

from .schema import (AGREEMENT, COMPACT_GBNF, COMPACT_REGEX, COMPACT_VERSIONS, LABELLED_GBNF, LABELLED_REGEX, LABELLED_VERSIONS, SCHEMA, parse_compact,
                     parse_labelled, system_prompt, user_message)


class InvalidOutput(Exception):
    pass


@dataclass
class Result:
    fields: dict            # parsed extraction (validated)
    probs: dict | None      # {"agree":p,"neutral":p,"disagree":p} or None
    latency: float
    n_tokens: int = 0


def validate(obj) -> dict:
    """Raise InvalidOutput unless obj matches SCHEMA."""
    if not isinstance(obj, dict) or list(obj) != list(SCHEMA["properties"]):
        raise InvalidOutput(f"bad keys: {obj}")
    for k, spec in SCHEMA["properties"].items():
        v = obj[k]
        ok = isinstance(v, bool) if spec["type"] == "boolean" else v in spec["enum"]
        if not ok:
            raise InvalidOutput(f"bad value {k}={v!r}")
    return obj


def normalise(raw: dict) -> dict | None:
    """Normalise masses over the three labels; None when there is no mass at all."""
    s = sum(raw.get(k, 0.0) for k in AGREEMENT)
    return {k: raw.get(k, 0.0) / s for k in AGREEMENT} if s > 0 else None


def label_of_token(tok: str) -> str | None:
    """Map a first value token to a label by prefix ("dis"->disagree, "ag"->agree, "neu"->neutral)."""
    t = tok.strip().lower()
    for lab in AGREEMENT:
        if t and lab.startswith(t) and len(t) >= 2 or t == lab:
            return lab
    return None


def probs_from_logprobs(content: list[dict]) -> dict | None:
    """Find the token after '"agreement": "' (first field) and normalise its top_logprobs over the labels."""
    text = ""
    for i, tok in enumerate(content):
        if text.replace(" ", "").endswith('"agreement":"'):
            raw: dict = {}
            for alt in [{"token": tok["token"], "logprob": tok["logprob"]}] + list(tok.get("top_logprobs", [])):
                lab = label_of_token(alt["token"])
                if lab:
                    raw[lab] = max(raw.get(lab, 0.0), 2.718281828 ** alt["logprob"])
            return normalise(raw)
        text += tok["token"]
    return None


class OllamaBackend:
    def __init__(self, cfg: dict):
        self.cfg, self.url = cfg, cfg["base_url"].rstrip("/")
        self.session = requests.Session()

    def info(self) -> dict:
        d = self.session.post(f"{self.url}/api/show", json={"model": self.cfg["model"]}, timeout=60).json()["details"]
        v = self.session.get(f"{self.url}/api/version", timeout=10).json()["version"]
        return {"quantization": d.get("quantization_level", "?"), "ollama_version": v, "family": d.get("family")}

    def _chat(self, parent: str, body: str, temperature: float, seed: int, logprobs: bool) -> dict:
        c = self.cfg
        req = {"model": c["model"], "stream": False, "format": SCHEMA, "think": False,  # thinking off (D-M2)
               "messages": [{"role": "system", "content": system_prompt(c["prompt_version"])},
                            {"role": "user", "content": user_message(parent, body, c["max_chars"])}],
               "options": {"temperature": temperature, "seed": seed, "num_predict": c["num_predict"]}}
        if logprobs:
            req.update(logprobs=True, top_logprobs=c["top_logprobs"])
        r = self.session.post(f"{self.url}/api/chat", json=req, timeout=300)
        r.raise_for_status()
        return r.json()

    def extract(self, parent: str, body: str) -> Result:
        c, t0 = self.cfg, time.time()
        want_lp = c["prob_method"] == "logprobs"
        j = self._chat(parent, body, c["temperature"], c["seed"], want_lp)
        try:
            fields = validate(json.loads(j["message"]["content"]))
        except (json.JSONDecodeError, KeyError) as e:
            raise InvalidOutput(str(e))
        probs = probs_from_logprobs(j.get("logprobs") or j["message"].get("logprobs") or []) if want_lp else None
        if c["prob_method"] == "samples":
            counts = {k: 0.0 for k in AGREEMENT}
            for i in range(c["k_samples"]):
                try:
                    a = validate(json.loads(self._chat(parent, body, 0.7, c["seed"] + 1 + i, False)["message"]["content"]))
                    counts[a["agreement"]] += 1
                except (InvalidOutput, json.JSONDecodeError, KeyError):
                    pass
            probs = normalise(counts)
        return Result(fields, probs, time.time() - t0, j.get("eval_count", 0))


def probs_after_prefix(content: list[dict], prefix: str = "agreement=") -> dict | None:
    """Labelled answers: the agreement probabilities sit on the token right after 'agreement='."""
    text = ""
    for tok in content:
        if text.replace(" ", "").endswith(prefix):
            raw: dict = {}
            for alt in [{"token": tok["token"], "logprob": tok["logprob"]}] + list(tok.get("top_logprobs", [])):
                lab = label_of_token(alt["token"])
                if lab:
                    raw[lab] = max(raw.get(lab, 0.0), 2.718281828 ** alt["logprob"])
            return normalise(raw)
        text += tok["token"]
    return None


def probs_from_first_token(content: list[dict]) -> dict | None:
    """Compact answers (prompt v3) start with the agreement word, so the first generated token carries the agreement probabilities."""
    if not content:
        return None
    tok, raw = content[0], {}
    for alt in [{"token": tok["token"], "logprob": tok["logprob"]}] + list(tok.get("top_logprobs", [])):
        lab = label_of_token(alt["token"])
        if lab:
            raw[lab] = max(raw.get(lab, 0.0), 2.718281828 ** alt["logprob"])
    return normalise(raw)


class OpenAIBackend:
    """OpenAI-compatible chat server: llama.cpp `llama-server` or vLLM. cfg keys: base_url, model, prompt_version, temperature, seed, max_chars,
    prob_method, top_logprobs, num_predict, constrain (none | gbnf | vllm_regex | json_schema), max_tokens (optional), quant_label, server_label.
    Prompt versions in COMPACT_VERSIONS answer with four words (parsed back into the same four fields as the JSON answer)."""

    def __init__(self, cfg: dict):
        self.cfg, self.url = cfg, cfg["base_url"].rstrip("/")
        self.session = requests.Session()

    def info(self) -> dict:
        c = self.cfg
        return {"quantization": c.get("quant_label", "?"), "ollama_version": c.get("server_label", c.get("backend", "openai")), "family": c.get("family", "?")}

    def _request(self, parent: str, body: str) -> dict:
        c = self.cfg
        compact = c["prompt_version"] in COMPACT_VERSIONS
        labelled = c["prompt_version"] in LABELLED_VERSIONS
        want_lp = c["prob_method"] == "logprobs"
        req = {"messages": [{"role": "system", "content": system_prompt(c["prompt_version"])},
                            {"role": "user", "content": user_message(parent, body, c["max_chars"])}],
               "temperature": c["temperature"], "seed": c["seed"], "max_tokens": c.get("max_tokens", 40 if labelled else 16 if compact else c["num_predict"]),
               "chat_template_kwargs": {"enable_thinking": False}}
        if want_lp:
            req.update(logprobs=True, top_logprobs=c["top_logprobs"])
        mode = c.get("constrain", "none")
        if (compact or labelled) and mode == "gbnf":
            req["grammar"] = LABELLED_GBNF if labelled else COMPACT_GBNF
        elif (compact or labelled) and mode == "vllm_regex":
            req["structured_outputs"] = {"regex": LABELLED_REGEX if labelled else COMPACT_REGEX}
        elif not (compact or labelled) and mode in ("json_schema", "gbnf"):
            req["response_format"] = {"type": "json_schema", "json_schema": {"name": "extraction", "strict": True, "schema": SCHEMA}}
        return req

    def extract(self, parent: str, body: str) -> Result:
        c, t0 = self.cfg, time.time()
        r = self.session.post(f"{self.url}/v1/chat/completions", json=self._request(parent, body), timeout=600)
        r.raise_for_status()
        j = r.json()
        ch = j["choices"][0]
        compact = c["prompt_version"] in COMPACT_VERSIONS
        labelled = c["prompt_version"] in LABELLED_VERSIONS
        text = ch["message"].get("content") or ""
        try:
            fields = parse_labelled(text) if labelled else parse_compact(text) if compact else validate(json.loads(text))
        except (ValueError, InvalidOutput) as e:  # json.JSONDecodeError is a ValueError
            raise InvalidOutput(str(e))
        lp = (ch.get("logprobs") or {}).get("content") or []
        probs = None
        if c["prob_method"] == "logprobs" and lp:
            probs = probs_after_prefix(lp) if labelled else probs_from_first_token(lp) if compact else probs_from_logprobs(lp)
        return Result(fields, probs, time.time() - t0, j.get("usage", {}).get("completion_tokens", 0))


def make_backend(cfg: dict):
    """cfg["backend"]: ollama (default) | llama-server | vllm | openai."""
    return OpenAIBackend(cfg) if cfg.get("backend") in ("llama-server", "vllm", "openai") else OllamaBackend(cfg)


class MockBackend:
    """Deterministic fake. `fail_first` makes the first n calls per text return invalid output (retry tests)."""

    def __init__(self, cfg: dict | None = None, fail_first: int = 0):
        self.cfg, self.fail_first, self.calls, self._seen = cfg or {}, fail_first, 0, {}

    def info(self) -> dict:
        return {"quantization": "mock", "ollama_version": "mock", "family": "mock"}

    def extract(self, parent: str, body: str) -> Result:
        self.calls += 1
        n = self._seen[body] = self._seen.get(body, 0) + 1
        if n <= self.fail_first:
            raise InvalidOutput("mock invalid")
        h = int(hashlib.sha1(body.encode()).hexdigest(), 16)
        a = AGREEMENT[h % 3]
        p = {k: 0.1 for k in AGREEMENT}
        p[a] = 0.8
        return Result({"agreement": a, "emotional_charge": ["low", "medium", "high"][h // 3 % 3],
                       "hostility": ["none", "mild", "strong"][h // 9 % 3], "personal_attack": bool(h // 27 % 2)},
                      p, 0.0, 10)
