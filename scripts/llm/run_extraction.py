"""Detached, resumable extraction run (config configs/llm/llm.yaml). Selects whole threads per week in a fixed random
order until ~budget edges/week (the crossing thread is included; weeks with fewer edges take everything), then runs the
shared extraction. Stop it by creating <run_dir>/STOP; rerun with the same --budget to resume (cache) or a larger one to extend.
--stop-at stops gracefully at a wall-clock time (finish in-flight requests, flush writes, write the manifest as partial).
Exit codes: 0 finished or stopped on purpose (STOP file, Ctrl-C, --stop-at), 3 backend down (the watcher relaunches).
usage: python scripts/llm/run_extraction.py --rate 0.01 --budget 230 --name tier0 [--backend vllm] [--stop-at 2026-11-25T08:00+02:00] [--plan-only]"""
import argparse
import glob
import json
import signal
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from src.algorithms.llm import extract, provenance
from src.algorithms.llm.backends import load_config, make_backend
from src.algorithms.llm.data import load_shared
from src.algorithms.llm.schema import CHOW_VERSIONS, pair_hash
from src.algorithms.llm.store import Store

ap = argparse.ArgumentParser()
ap.add_argument("--rate", type=float, default=0.01)
ap.add_argument("--budget", type=int, default=230)
ap.add_argument("--name", default="tier0")
ap.add_argument("--backend", choices=["ollama", "vllm", "llama-server", "openai"], default=None, help="default: backend in llm.yaml")
ap.add_argument("--stop-at", default=None, help="ISO time with offset, e.g. 2026-11-25T08:00+02:00")
ap.add_argument("--store", default=None, help="override the store path (scratch stores for smoke tests)")
ap.add_argument("--concurrency", type=int, default=None)
ap.add_argument("--limit", type=int, default=None, help="only the first N unique pairs in processing order (smoke tests)")
ap.add_argument("--plan-only", action="store_true")
ap.add_argument("--prompt-version", default=None, help="override llm.yaml prompt_version: v2 = Pipeline B/shared labels, chow1 = Pipeline A "
                "(Chowdhury); a different prompt version is a different cache key in the same store")
ap.add_argument("--shard", default=None, help="K[,K...]/N: keep only pairs whose hash bucket (sha1 mod N) is in the list, "
                "e.g. 0/2 and 1/2 on two machines, or 0,1/5 and 2,3,4/5 for a 2:3 speed split; buckets are disjoint, "
                "processing order (frac) is unchanged, so the union of all shards at any stopping point is a thread-prefix")
a = ap.parse_args()
shard = None
if a.shard:
    ks, n = a.shard.split("/")
    shard = (sorted({int(k) for k in ks.split(",")}), int(n))
    if not shard[0] or any(k < 0 or k >= shard[1] for k in shard[0]):
        sys.exit(f"bad --shard {a.shard}")
cfg = load_config(backend=a.backend)
if a.prompt_version:
    cfg["prompt_version"] = a.prompt_version
if a.concurrency:
    cfg["concurrency"] = a.concurrency
if a.store:
    cfg["store"] = a.store
stop_ts = datetime.fromisoformat(a.stop_at).timestamp() if a.stop_at else None
if stop_ts and time.time() >= stop_ts:
    sys.exit(f"stop time {a.stop_at} already passed; nothing to do")

for f in glob.glob("runs/*/status.json"):  # hard rule 4
    if json.load(open(f)).get("state") in ("running", "throttled"):
        sys.exit(f"REFUSED: prep job running ({f})")

e = load_shared(a.rate)
sel = []
for wk, g in e.groupby("week"):
    sizes = g.groupby("link_id").size()
    order = sizes.index.to_numpy()[np.random.default_rng([cfg["seed"], int(wk.replace("-", ""))]).permutation(len(sizes))]
    cum, keep, ends = 0, [], {}
    for t in order:
        if cum >= a.budget:
            break
        keep.append(t)
        cum += sizes[t]
        ends[t] = cum
    gk = g[g.link_id.isin(keep)]
    # position of each thread along its week's random thread order, as a fraction of the week's selected edges: processing in
    # ascending order gives a thread-complete subsample at about the same fraction in every week at any stopping point
    sel.append(gk.assign(frac=gk.link_id.map(ends) / cum))
sel = pd.concat(sel).assign(role="edge")
if cfg["prompt_version"] in CHOW_VERSIONS:
    # Pipeline A (Chowdhury): every comment is labelled in its own call as Comment1 with its parent as Comment2, so a reply's parent needs a
    # call of its own too. Parent that is itself a reply in the sample -> its own (grandparent, parent) pair; otherwise (top-level comment,
    # or its own parent was removed/empty) -> a thread-root call with Comment2 = "". Parent rows inherit the earliest frac of their children,
    # so a thread-prefix stop still has the parents of every edge it labelled.
    need = sel[~sel.parent_comment_id.isin(set(sel.comment_id))].groupby("parent_comment_id").agg(frac=("frac", "min"), week=("week", "first"),
                                                                                                   link_id=("link_id", "first"), text=("parent", "first"))
    own = e[e.comment_id.isin(need.index)].drop_duplicates("comment_id").set_index("comment_id")
    par = own.assign(frac=need.frac.reindex(own.index), role="parent").reset_index()
    rest = need[~need.index.isin(own.index)]
    roots = pd.DataFrame({"comment_id": rest.index, "parent_comment_id": None, "link_id": rest.link_id.values, "week": rest.week.values,
                          "parent": "", "body": rest.text.values, "frac": rest.frac.values, "role": "root"})
    print(f"chow: {len(sel)} edges, +{len(par)} parent pairs, +{len(roots)} thread-root calls (Comment2 empty)")
    sel = pd.concat([sel, par[sel.columns], roots[sel.columns]], ignore_index=True)
sel["h"] = [pair_hash(p, b, cfg["max_chars"]) for p, b in zip(sel.parent, sel.body)]
if shard:
    n_all = sel.h.nunique()
    sel = sel[[int(h, 16) % shard[1] in shard[0] for h in sel.h]]
    print(f"shard {a.shard}: {sel.h.nunique()} of {n_all} unique pairs")
if a.limit:
    keep_h = sel.sort_values("frac", kind="stable").drop_duplicates("h").h.head(a.limit)
    sel = sel[sel.h.isin(set(keep_h))]
n_unique = sel.h.nunique()
per_week = sel.groupby("week").size()
print(f"selected {len(sel)} edges, {n_unique} unique pairs, {sel.link_id.nunique()} threads; per week min/med/max "
      f"{per_week.min()}/{int(per_week.median())}/{per_week.max()}; at 5 edges/s ~ {n_unique / 5 / 3600:.1f} h")
if a.plan_only:
    sys.exit()

store = Store(cfg["store"])
backend = make_backend(cfg)
info = backend.info()
run = provenance.new_run(a.name, cfg, ["data/processed/edges_sampled/sampled_threads.parquet", "configs/llm/llm.yaml"],
                         sample_rate=a.rate, budget_per_week=a.budget, weeks=[per_week.index.min(), per_week.index.max()],
                         stop_at=a.stop_at, store=cfg["store"], shard=a.shard, engine=provenance.engine_manifest(cfg, info))
sel[["comment_id", "parent_comment_id", "link_id", "week", "h", "frac", "role"]].to_parquet(run / "selected_edges.parquet")
t0 = time.time()
log = run / "status.json"

stop_flag = threading.Event()


def _sig(*_):
    if stop_flag.is_set():
        sys.exit(130)
    stop_flag.set()
    print("\nstop signal: finishing in-flight requests, then saving as partial (signal again to force quit)", flush=True)


signal.signal(signal.SIGINT, _sig)
if hasattr(signal, "SIGTERM"):
    signal.signal(signal.SIGTERM, _sig)
last = {"t": 0.0}


def log_status(c):
    if time.time() - last["t"] >= 15 or c["done"] == c["to_run"]:
        last["t"] = time.time()
        el = time.time() - t0
        rate = c["done"] / el if el > 0 else 0
        log.write_text(json.dumps({**c, "state": "running", "elapsed_h": el / 3600, "pairs_per_s": rate,
                                   "eta_h": (c["to_run"] - c["done"]) / rate / 3600 if rate else None, "updated": time.time()}))


def should_stop() -> bool:
    return stop_flag.is_set() or (run / "STOP").exists() or (stop_ts is not None and time.time() >= stop_ts)


print(f"run folder {run}; {len(sel)} edges, {n_unique} unique pairs; backend {cfg['backend']} key ({cfg['model']}, {info['quantization']}); "
      f"concurrency {cfg.get('concurrency') or cfg['parallel']}; stop with Ctrl-C / STOP file / --stop-at; rerun the same command to resume", flush=True)
c = extract.run(sel, backend, store, cfg, stop=should_stop, progress=extract.bar_progress(log_status), order_col="frac")
reason = ("backend_down" if c.get("aborted") else "stop_at" if stop_ts and time.time() >= stop_ts else
          "stop_file" if (run / "STOP").exists() else "signal" if stop_flag.is_set() else None)
status = "done" if c["done"] + c["failed"] == c["to_run"] and reason is None else "partial"
el = time.time() - t0
log.write_text(json.dumps({**c, "state": status, "stop_reason": reason, "elapsed_h": el / 3600,
                           "pairs_per_s": c["done"] / el if el else None, "updated": time.time()}))
provenance.finish_run(run, status, {k: c[k] for k in ("edges", "unique", "to_run", "done", "failed", "no_probs", "truncation_rate")}
                      | {"stop_reason": reason, "pairs_per_s": round(c["done"] / el, 2) if el else None}, f"{a.name} extraction ({cfg['backend']})")
print(f"\n{status} ({reason}): done {c['done']}/{c['to_run']}, failed {c['failed']}, no_probs {c['no_probs']}, {c['done'] / max(el, 1e-9):.2f} pairs/s", flush=True)
sys.exit(3 if c.get("aborted") else 0)
