"""Backend-agnostic LLM interface. A backend maps (parent, body) -> Result; probabilities may be None."""
import hashlib
import json
import math
import re
import threading
import time
from dataclasses import dataclass

import requests

from .schema import (AGREEMENT, CHOW_VERSIONS, COMPACT_GBNF, COMPACT_REGEX, COMPACT_VERSIONS, LABELLED_GBNF, LABELLED_REGEX, LABELLED_VERSIONS, SCHEMA,
                     MIN_MAX_TOKENS, field_labels, parse_compact, parse_labelled, schema_for, system_prompt, user_message, user_message_for)


class InvalidOutput(Exception):
    pass


@dataclass
class Result:
    fields: dict            # parsed extraction (validated)
    probs: dict | None      # {"agree":p,"neutral":p,"disagree":p} or None
    latency: float
    n_tokens: int = 0
    field_probs: dict | None = None  # vLLM only: {field: {"p": {label: p}, "mass": raw label mass in the top-k, "missing": [labels not in top-k]}}


def validate(obj, schema: dict = SCHEMA) -> dict:
    """Raise InvalidOutput unless obj matches schema (keys in schema order, values allowed)."""
    if not isinstance(obj, dict) or list(obj) != list(schema["properties"]):
        raise InvalidOutput(f"bad keys: {obj}")
    for k, spec in schema["properties"].items():
        v = obj[k]
        ok = isinstance(v, bool) if spec["type"] == "boolean" else (v in spec["enum"]) if "enum" in spec else isinstance(v, str)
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


_VALUE_START = re.compile(r'"agreement"\s*:\s*"')
_STRIP = ' \t\n\r":,{}'


def label_of_prefix(tok: str, labels: list[str]) -> str | None:
    """Map a value's first token to the unique label it is a prefix of ("dis" -> disagree, "m" -> mild, "re" -> republican)."""
    t = tok.strip(_STRIP).lower()
    if not t:
        return None
    hit = [lab for lab in labels if lab.startswith(t)]
    return hit[0] if len(hit) == 1 else None


def field_value_probs(content: list[dict], field: str, labels: list[str]) -> dict | None:
    """value_token_probs for any field (string enum or JSON boolean). Probabilities are renormalised over the field's labels, which equals a
    softmax over the labels' first-token logits when those first tokens differ (checked for Qwen3.5: agree/neutral/dis, dem/re/dont,
    yes/no/dont, low/medium/high, none/m/strong, true/false). Also returns the raw label mass found in the top-k (vLLM may report logprobs
    from before the grammar mask, so non-label tokens can take part of the top-k) and the labels missing from it (probability 0 after
    renormalising). None if the value token is not found or no label is in its top-k."""
    spans, pos = [], 0
    for tok in content:
        t = tok.get("token") or ""
        spans.append((pos, pos + len(t)))
        pos += len(t)
    text = "".join(tok.get("token") or "" for tok in content)
    m = re.search(r'"%s"\s*:\s*"?' % re.escape(field), text)
    if not m:
        return None
    i = next((k for k, (a, b) in enumerate(spans) if a <= m.end() < b), None)
    if i is None:
        return None
    tok, raw = content[i], {}
    for alt in [{"token": tok["token"], "logprob": tok["logprob"]}] + list(tok.get("top_logprobs") or []):
        lab = label_of_prefix(alt.get("token") or "", labels)
        if lab and alt.get("logprob") is not None and alt["logprob"] > -1e30:
            raw[lab] = max(raw.get(lab, 0.0), math.exp(alt["logprob"]))
    mass = sum(raw.values())
    if mass <= 0:
        return None
    return {"p": {lab: raw.get(lab, 0.0) / mass for lab in labels}, "mass": mass, "missing": [lab for lab in labels if lab not in raw]}


def value_token_probs(content: list[dict], field_re=_VALUE_START) -> dict | None:
    """OpenAI-format logprobs (choices[0].logprobs.content): locate the generated token that covers the FIRST character of the agreement
    value by accumulating the decoded text (tokenisation may merge the opening quote with the value, e.g. '":"ag'), then map that token and
    its top_logprobs alternatives to labels by prefix after stripping quotes/colons/whitespace. Returns None if the value or a label is not found."""
    spans, pos = [], 0
    for tok in content:
        t = tok.get("token") or ""
        spans.append((pos, pos + len(t)))
        pos += len(t)
    text = "".join(tok.get("token") or "" for tok in content)
    m = field_re.search(text)
    if not m:
        return None
    start = m.end()
    i = next((k for k, (a, b) in enumerate(spans) if a <= start < b), None)
    if i is None:
        return None
    tok = content[i]
    raw: dict = {}
    for alt in [{"token": tok["token"], "logprob": tok["logprob"]}] + list(tok.get("top_logprobs") or []):
        lab = label_of_token((alt.get("token") or "").strip(_STRIP))
        if lab and alt.get("logprob") is not None and alt["logprob"] > -1e30:
            raw[lab] = max(raw.get(lab, 0.0), math.exp(alt["logprob"]))
    return normalise(raw)


class BackendDown(Exception):
    """Transport-level failure that persisted through all retries (server dead or unreachable)."""


class VLLMBackend:
    """vLLM OpenAI-compatible server (D-M9). Same prompt, schema and decoding as the Ollama backend: temperature 0, seed 0, max_tokens 60,
    thinking off, logprobs with top_logprobs 10, JSON schema enforced server-side through response_format json_schema (xgrammar).
    cfg keys: base_url (…:8000), served_model (name the server exposes), model (cache key, e.g. qwen3.5-9b@vllm), quant_label (bf16),
    weights_path (for provenance). Thread-safe: one requests.Session per thread."""

    def __init__(self, cfg: dict):
        self.cfg, self.url = cfg, cfg["base_url"].rstrip("/")
        self._tls = threading.local()

    @property
    def session(self) -> requests.Session:
        s = getattr(self._tls, "s", None)
        if s is None:
            s = self._tls.s = requests.Session()
        return s

    def info(self) -> dict:
        c = self.cfg
        try:
            v = self.session.get(f"{self.url}/version", timeout=10).json().get("version", "?")
        except Exception:
            v = "?"
        return {"quantization": c.get("quant_label", "bf16"), "ollama_version": f"vllm-{v}", "vllm_version": v,
                "served_model": c["served_model"], "family": "qwen3_5"}

    def alive(self, timeout: float = 5) -> bool:
        try:
            return self.session.get(f"{self.url}/health", timeout=timeout).status_code == 200
        except Exception:
            return False

    def request(self, parent: str, body: str) -> dict:
        c, v = self.cfg, self.cfg["prompt_version"]
        return {"model": c["served_model"],
                "messages": [{"role": "system", "content": system_prompt(v)},
                             {"role": "user", "content": user_message_for(v, parent, body, c["max_chars"])}],
                "temperature": c["temperature"], "seed": c["seed"], "max_tokens": max(c["num_predict"], MIN_MAX_TOKENS.get(v, 0)),
                "logprobs": c["prob_method"] == "logprobs", "top_logprobs": c["top_logprobs"] if c["prob_method"] == "logprobs" else None,
                "chat_template_kwargs": {"enable_thinking": False},
                "response_format": {"type": "json_schema", "json_schema": {"name": "extraction", "strict": True,
                                                                           "schema": schema_for(v, root=not parent)}}}

    def _post(self, req: dict) -> dict:
        """POST with backoff on transport errors / 5xx (server restarts, overload). Raises BackendDown after ~cfg['down_after_s'] seconds."""
        deadline, wait = time.time() + self.cfg.get("down_after_s", 300), 2.0
        while True:
            try:
                r = self.session.post(f"{self.url}/v1/chat/completions", json=req, timeout=self.cfg.get("request_timeout", 600))
                if r.status_code < 500:
                    r.raise_for_status()
                    return r.json()
                err = f"HTTP {r.status_code}: {r.text[:200]}"
            except (requests.ConnectionError, requests.Timeout) as e:
                err = repr(e)
            if time.time() > deadline:
                raise BackendDown(err)
            time.sleep(wait)
            wait = min(wait * 2, 30)

    def extract(self, parent: str, body: str) -> Result:
        c, t0 = self.cfg, time.time()
        j = self._post(self.request(parent, body))
        ch = j["choices"][0]
        schema = schema_for(c["prompt_version"], root=not parent)
        try:
            fields = validate(json.loads(ch["message"].get("content") or ""), schema)
        except ValueError as e:  # JSONDecodeError is a ValueError
            raise InvalidOutput(str(e))
        probs = fprobs = None
        if c["prob_method"] == "logprobs":
            lp = (ch.get("logprobs") or {}).get("content") or []
            fprobs = {k: field_value_probs(lp, k, labs) for k, labs in field_labels(schema).items()}
            if "agreement" in schema["properties"]:  # Pipeline B p_agree/p_neutral/p_disagree columns (unchanged method)
                probs = value_token_probs(lp)
            else:  # chow prompts have no p_ columns; probs == {} means every field's probabilities were found (None counts as no_probs)
                probs = {} if all(f is not None for f in fprobs.values()) else None
        return Result(fields, probs, time.time() - t0, (j.get("usage") or {}).get("completion_tokens", 0), fprobs)


def make_backend(cfg: dict):
    """cfg["backend"]: ollama (default) | vllm | llama-server | openai."""
    if cfg.get("backend") == "vllm":
        return VLLMBackend(cfg)
    if cfg.get("prompt_version") in CHOW_VERSIONS:
        raise ValueError(f"prompt {cfg['prompt_version']} (Pipeline A, Chowdhury) is implemented for the vLLM backend only")
    return OpenAIBackend(cfg) if cfg.get("backend") in ("llama-server", "openai") else OllamaBackend(cfg)


def load_config(path: str = "configs/llm/llm.yaml", backend: str | None = None) -> dict:
    """Top-level keys are the Ollama defaults; a `vllm:` block overrides them when backend == "vllm" (D-M9)."""
    import yaml
    cfg = yaml.safe_load(open(path))
    b = backend or cfg.get("backend", "ollama")
    out = {k: v for k, v in cfg.items() if k not in ("vllm",)}
    if b == "vllm":
        out.update(cfg.get("vllm") or {})
    out["backend"] = b
    return out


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
