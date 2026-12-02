"""Pipeline B (Guo v2, 16-bit, RTX 3090) on the FULL data of selected weeks (exploratory density check, user request 2026-11-28/29).
Copy of run_b.py; the call is identical (VLLMBackend, prompt v2, JSON schema, logprobs top 10, temperature 0, seed 0). Differences:
  - weeks given explicitly (--weeks, run in that order), data from load_full (no rate=1.0 sample on disk);
  - reuse: every pair hash in --reuse-parquet (main store v2/bf16 rows + the 20% store rows, same cache key) and in the new store is skipped;
  - within a week, pairs are labelled in a fixed random THREAD order (seed 0), so an unfinished week is still a random sample of threads;
  - own store data/llm_v3/pipelineB_v2_full.sqlite, status results/labelling_v3/status_B_full.json, markers <week>__B__full.json.
usage (WSL, repo root on /mnt/c): ~/pna-env/bin/python scripts/labelling_v3/run_b_full.py --weeks 2016-11-07,2016-02-01
Exit codes: 0 done / STOP file, 3 server down (watcher restarts the server and relaunches)."""
import argparse, json, os, queue, signal, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
from src.algorithms.llm.backends import BackendDown, InvalidOutput, VLLMBackend, load_config  # noqa: E402
from src.algorithms.llm.data import load_full  # noqa: E402
from src.algorithms.llm.schema import pair_hash  # noqa: E402
from src.algorithms.llm.store import Store  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--weeks", required=True)
ap.add_argument("--reuse-parquet", default="/mnt/d/analysis_v3/rq124_5pct/b20/b20_labels_union.parquet")
ap.add_argument("--conc", type=int, default=64)
a = ap.parse_args()
TIER = "full"
OUT = ROOT / "results/labelling_v3"
MARK = OUT / "markers"
MARK.mkdir(parents=True, exist_ok=True)
STORE = ROOT / f"data/llm_v3/pipelineB_v2_{TIER}.sqlite"
STATUS = OUT / f"status_B_{TIER}.json"
STOP = OUT / f"STOP_B_{TIER}"

cfg = load_config("configs/llm/llm.yaml", "vllm")
cfg["prompt_version"] = "v2"
be = VLLMBackend(cfg)
ctx = {"model": cfg["model"], "quant": cfg.get("quant_label", "bf16"), "prompt_version": "v2", "temperature": cfg["temperature"],
       "seed": cfg["seed"], "prob_method": cfg["prob_method"]}
assert (ctx["model"], ctx["quant"], ctx["prompt_version"], ctx["temperature"], ctx["seed"]) == ("qwen3.5-9b@vllm", "bf16", "v2", 0.0, 0), ctx
store = Store(str(STORE))
done_main = set(pd.read_parquet(a.reuse_parquet, columns=["pair_hash"]).pair_hash)
done_new = store.have(ctx)
print(f"[B {TIER}] reusable rows: main+20% {len(done_main):,}, new store {len(done_new):,}", flush=True)

weeks = a.weeks.split(",")
e = load_full(weeks=weeks)
e["h"] = [pair_hash(p, b, cfg["max_chars"]) for p, b in zip(e.parent, e.body)]
e = e.drop_duplicates("h")
th = np.sort(e.link_id.unique())
key = dict(zip(np.random.default_rng(0).permutation(th), range(len(th))))
e = e.assign(_k=e.link_id.map(key)).sort_values(["_k"], kind="stable")
plan = {w: g for w, g in e.groupby("week")}
weeks = [w for w in weeks if w in plan]
todo = {w: [r for r in plan[w].itertuples() if r.h not in done_main and r.h not in done_new] for w in weeks}
remaining = {w: len(v) for w, v in todo.items()}
stats = {w: {"pairs": len(plan[w]), "reused_main_20": int(plan[w].h.isin(done_main).sum()), "already_new": int(plan[w].h.isin(done_new).sum()),
             "labelled": 0, "invalid": 0} for w in weeks}
print(f"[B {TIER}] {len(e):,} unique pairs in {len(weeks)} weeks {weeks}; to label {sum(remaining.values()):,} "
      f"({', '.join(f'{w}: {remaining[w]:,}' for w in weeks)})", flush=True)

lock = threading.Lock()
wq: "queue.Queue" = queue.Queue()
marked = {p.stem.split("__")[0] for p in MARK.glob(f"*__B__{TIER}.json")}
n_done = 0
recent = []


def write_markers():
    for w in weeks:
        if remaining[w] > 0 or w in marked:
            continue
        rec = {"week": w, "pipeline": "B", "tier": TIER, "finished": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": "3090", "precision": "bf16",
               "prompt": "v2", "order": "given; random thread order within week (seed 0)", "position": weeks.index(w) + 1, **stats[w]}
        (MARK / f"{w}__B__{TIER}.json").write_text(json.dumps(rec))
        marked.add(w)


def writer():
    try:
        _writer()
    except BaseException:  # 2026-12-02: a dead writer thread must stop the whole run, otherwise calls are made and nothing is saved
        import os, traceback
        traceback.print_exc()
        STOP.write_text("writer failed: store error, see logs/labelling_v3_B_full.log")
        sys.stdout.flush(); sys.stderr.flush(); os._exit(5)


def _writer():
    buf, last = [], time.time()
    while True:
        item = wq.get()
        if item is None:
            break
        buf.append(item)
        if len(buf) >= 200 or time.time() - last > 5:
            store.put_many(buf); buf, last = [], time.time()
    if buf:
        store.put_many(buf)


def one(r):
    global n_done
    for attempt in range(3):
        try:
            res = be.extract(r.parent, r.body)
            wq.put((r.h, ctx, res, attempt))
            ok = True
            break
        except InvalidOutput:
            ok = False
        except requests.HTTPError as ex_:  # over the server's 4096-token limit: counted as invalid, left unlabelled
            if ex_.response is None or "maximum context length" not in ex_.response.text:
                raise
            ok = False
            print(f"[B] too long, skipped: {r.week} {r.h}", flush=True)
            break
    with lock:
        n_done += 1
        recent.append(time.time())
        stats[r.week]["labelled" if ok else "invalid"] += 1
        remaining[r.week] -= 1
        if remaining[r.week] == 0:
            write_markers()


def status(state):
    now = time.time()
    with lock:
        r10 = [t for t in recent if t > now - 600]
        recent[:] = r10
        rate = len(r10) / min(600, now - t_start) if r10 else 0.0
        left = sum(remaining.values())
        cur = next((w for w in weeks if remaining[w] > 0), None)
        s = {"pipeline": "B", "tier": TIER, "machine": "3090", "state": state, "updated": time.strftime("%Y-%m-%d %H:%M:%S"),
             "labelled_this_run": n_done, "left": left, "left_by_week": dict(remaining), "calls_per_s_10min": round(rate, 2),
             "eta_h": round(left / rate / 3600, 1) if rate else None, "eta_h_with_margin": round(left / rate / 3600 * 1.25, 1) if rate else None,
             "weeks_marked": len(marked & set(weeks)), "weeks_total": len(weeks), "current_week": cur,
             "invalid_total": sum(v["invalid"] for v in stats.values())}
    STATUS.write_text(json.dumps(s, indent=1))


write_markers()
t_start = time.time()
wt = threading.Thread(target=writer, daemon=True); wt.start()
stop_flag = threading.Event()
signal.signal(signal.SIGTERM, lambda *_: stop_flag.set())


def reporter():
    while not stop_flag.is_set():
        status("running"); stop_flag.wait(60)


threading.Thread(target=reporter, daemon=True).start()
rc = 0
try:
    with ThreadPoolExecutor(a.conc) as ex:
        futs = []
        for w in weeks:
            for r in todo[w]:
                if STOP.exists() or stop_flag.is_set():
                    break
                futs.append(ex.submit(one, r))
                while len(futs) > a.conc * 4:
                    f = futs.pop(0); f.result()
        for f in futs:
            f.result()
except BackendDown as ex_:
    print(f"[B {TIER}] server down: {ex_}", flush=True); rc = 3
wq.put(None); wt.join()
state = "done" if sum(remaining.values()) == 0 else ("server_down" if rc == 3 else "stopped")
status(state)
print(f"[B {TIER}] {state}: labelled {n_done:,} this run, weeks marked {len(marked & set(weeks))}/{len(weeks)}", flush=True)
sys.exit(rc)
