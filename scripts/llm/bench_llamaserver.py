"""Benchmark a llama.cpp `llama-server` (OpenAI-compatible endpoint) on the project's extraction task: same system prompt, same constrained JSON schema,
temperature 0, token log-probabilities for the agreement probabilities. Two parts:
 1. parity: the 150 pilot-slice edges vs a reference store written by bench.py (Ollama), field agreement and |delta p_agree|;
 2. throughput: N random 5%-tier edges at each client concurrency, edges/s plus the server's own prompt/cache/decode timings.
Reads only; never writes the extraction database. No ground truth is used.
usage: python scripts/llm/bench_llamaserver.py --url http://127.0.0.1:8081 --conc 1,8 --n 600 [--ref data/llm/bench/<store>.sqlite] [--tag name]"""
import argparse
import json
import sqlite3
import statistics as st
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yaml

sys.path.insert(0, ".")
from src.algorithms.llm.backends import InvalidOutput, probs_from_logprobs, validate
from src.algorithms.llm.data import load_shared
from src.algorithms.llm.schema import SCHEMA, pair_hash, system_prompt, user_message

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8081")
ap.add_argument("--conc", default="1,8")
ap.add_argument("--n", type=int, default=600)
ap.add_argument("--ref", default="data/llm/bench/qwen3.5_9b-q4_K_M_partest_p8.sqlite")
ap.add_argument("--tag", default="llamaserver")
ap.add_argument("--max-tokens", type=int, default=60)
ap.add_argument("--no-grammar", action="store_true", help="drop response_format (JSON grammar) from the request")
ap.add_argument("--no-logprobs", action="store_true")
ap.add_argument("--no-parity", action="store_true")
ap.add_argument("--greedy-sampler", action="store_true", help="request a minimal sampler chain (top_k 1) to avoid sorting the vocabulary")
ap.add_argument("--top-logprobs", type=int, default=None)
a = ap.parse_args()
cfg = yaml.safe_load(open("configs/llm/llm.yaml"))
mc = cfg["max_chars"]
SYS = system_prompt(cfg["prompt_version"])
local = threading.local()


def session():
    if not hasattr(local, "s"):
        local.s = requests.Session()
    return local.s


def one(parent, body):
    req = {"messages": [{"role": "system", "content": SYS}, {"role": "user", "content": user_message(parent, body, mc)}],
           "temperature": 0, "seed": 0, "max_tokens": a.max_tokens, "chat_template_kwargs": {"enable_thinking": False}}
    if not a.no_logprobs:
        req.update(logprobs=True, top_logprobs=a.top_logprobs or cfg["top_logprobs"])
    if a.greedy_sampler:
        req.update(top_k=1, top_p=1.0, min_p=0.0, samplers=["top_k"])
    if not a.no_grammar:
        req["response_format"] = {"type": "json_schema", "json_schema": {"name": "extraction", "strict": True, "schema": SCHEMA}}
    t0 = time.time()
    r = session().post(f"{a.url}/v1/chat/completions", json=req, timeout=600)
    r.raise_for_status()
    j = r.json()
    ch = j["choices"][0]
    try:
        fields = validate(json.loads(ch["message"]["content"]))
    except (InvalidOutput, json.JSONDecodeError):
        fields = None
    lp = (ch.get("logprobs") or {}).get("content") or []
    return {"fields": fields, "probs": probs_from_logprobs(lp) if lp else None, "sec": time.time() - t0, "timings": j.get("timings", {}),
            "n_out": j.get("usage", {}).get("completion_tokens", 0)}


def run(df, conc):
    t0 = time.time()
    with ThreadPoolExecutor(conc) as ex:
        res = list(ex.map(lambda pb: one(*pb), zip(df.parent, df.body)))
    return res, time.time() - t0


edges = load_shared(0.05)
key = Path("data/llm/pilot/pilot_key_PRIVATE.csv")
pilot = edges[edges.comment_id.isin(pd.read_csv(key).comment_id)].head(150) if key.exists() else edges.sample(150, random_state=0)
pool = edges[~edges.comment_id.isin(pilot.comment_id)].sample(a.n, random_state=7)
one("warm", "up")  # load/warm

# ---- parity vs reference store (same pilot edges)
out = {"tag": a.tag, "url": a.url}
if Path(a.ref).exists() and not a.no_parity:
    res, wall = run(pilot, 8)
    ref = pd.read_sql("select * from extractions", sqlite3.connect(f"file:{a.ref}?mode=ro", uri=True)).set_index("pair_hash")
    h = [pair_hash(p, b, mc) for p, b in zip(pilot.parent, pilot.body)]
    rows = []
    for hh, r in zip(h, res):
        if hh in ref.index and r["fields"] is not None:
            rf = json.loads(ref.loc[hh, "fields"])
            rows.append({**{k: rf[k] == r["fields"][k] for k in rf}, "dp_agree": abs(ref.loc[hh, "p_agree"] - (r["probs"] or {}).get("agree", np.nan)),
                         "dp_disagree": abs(ref.loc[hh, "p_disagree"] - (r["probs"] or {}).get("disagree", np.nan))})
    P = pd.DataFrame(rows)
    out["parity"] = {"n": len(P), "invalid": sum(r["fields"] is None for r in res), "no_probs": sum(r["probs"] is None for r in res),
                     "field_agreement": {c: round(float(P[c].mean()), 3) for c in P.columns if not c.startswith("dp_")},
                     "mean_abs_dp_agree": round(float(P.dp_agree.mean()), 4), "max_abs_dp_agree": round(float(P.dp_agree.max()), 3),
                     "median_abs_dp_agree": round(float(P.dp_agree.median()), 4)}
    print("PARITY", json.dumps(out["parity"]), flush=True)

# ---- throughput
out["throughput"] = []
for c in map(int, a.conc.split(",")):
    res, wall = run(pool, c)
    T = [r["timings"] for r in res if r["timings"]]
    g = lambda k: st.mean(t.get(k, 0) for t in T) if T else float("nan")
    row = {"concurrency": c, "edges": len(res), "edges_per_s": round(len(res) / wall, 2), "wall_s": round(wall, 1),
           "invalid": sum(r["fields"] is None for r in res), "mean_out_tokens": round(st.mean(r["n_out"] for r in res), 1),
           "server_prompt_tokens": round(g("prompt_n"), 0), "server_cached_tokens": round(g("cache_n"), 0),
           "server_prompt_ms": round(g("prompt_ms"), 0), "server_decode_ms": round(g("predicted_ms"), 0)}
    out["throughput"].append(row)
    print("THROUGHPUT", json.dumps(row), flush=True)
Path("results/llm/bench").mkdir(parents=True, exist_ok=True)
Path(f"results/llm/bench/{a.tag}.json").write_text(json.dumps(out, indent=1))
