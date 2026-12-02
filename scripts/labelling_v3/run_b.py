"""Pipeline B (Guo v2, 16-bit, RTX 3090) in WEEK ORDER with per-week completion markers (decision 2026-11-26, Option 2).
The call is exactly the existing v2 extraction (src/algorithms/llm/backends.VLLMBackend, prompt v2, JSON schema, logprobs top 10, temperature 0, seed 0).
Pairs already labelled under the same cache key in the main store (read-only) are reused, not relabelled; new rows go to a NEW store.
usage (WSL, repo root on /mnt/c): ~/pna-env/bin/python scripts/labelling_v3/run_b.py --rate 0.2
Exit codes: 0 done / STOP file, 3 server down (watcher restarts the server and relaunches)."""
import argparse, json, os, queue, signal, sqlite3, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
from src.algorithms.llm.backends import BackendDown, InvalidOutput, VLLMBackend, load_config  # noqa: E402
from src.algorithms.llm.data import load_shared  # noqa: E402
from src.algorithms.llm.schema import pair_hash  # noqa: E402
from src.algorithms.llm.store import Store  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--rate", type=float, default=0.2)
ap.add_argument("--main-store", default=os.path.expanduser("~/pna/data/llm/extractions.sqlite"))
ap.add_argument("--conc", type=int, default=64)
ap.add_argument("--order", choices=["calendar", "events"], default="events",
                help="events (decision 2026-11-26): tier-1 event weeks, then tier-2 weeks, then the rest; calendar order within each group")
a = ap.parse_args()
TIER = f"{int(a.rate * 100)}pct"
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
store = Store(str(STORE))
main = sqlite3.connect(f"file:{a.main_store}?mode=ro", uri=True)
q = "SELECT pair_hash FROM extractions WHERE model=? AND quant=? AND prompt_version=? AND temperature=? AND seed=?"
key = (ctx["model"], ctx["quant"], ctx["prompt_version"], ctx["temperature"], ctx["seed"])
done_main = {r[0] for r in main.execute(q, key)}
done_new = store.have(ctx)
print(f"[B {TIER}] reusable rows: main store {len(done_main):,}, new store {len(done_new):,}", flush=True)

e = load_shared(a.rate)
e["h"] = [pair_hash(p, b, cfg["max_chars"]) for p, b in zip(e.parent, e.body)]
e = e.drop_duplicates("h")
weeks = sorted(e.week.unique())
if a.order == "events":
    import pandas as pd
    ev = pd.read_csv(ROOT / "data/external/events/events_2016.csv")
    ev["week_start"] = pd.to_datetime(ev.week_start).dt.strftime("%Y-%m-%d")
    t1 = set(ev[ev.tier == 1].week_start)
    t2 = set(ev[ev.tier == 2].week_start) - t1
    weeks = [w for w in weeks if w in t1] + [w for w in weeks if w in t2] + [w for w in weeks if w not in t1 | t2]
    print(f"[B] week order: {len([w for w in weeks if w in t1])} tier-1, {len([w for w in weeks if w in t2])} tier-2, then the rest", flush=True)
plan = {w: g for w, g in e.groupby("week")}
todo = {w: [r for r in g.itertuples() if r.h not in done_main and r.h not in done_new] for w, g in plan.items()}
remaining = {w: len(v) for w, v in todo.items()}
stats = {w: {"pairs": len(plan[w]), "reused_main": int(plan[w].h.isin(done_main).sum()), "already_new": int(plan[w].h.isin(done_new).sum()),
             "labelled": 0, "invalid": 0} for w in weeks}
print(f"[B {TIER}] {len(e):,} unique pairs in {len(weeks)} weeks; to label {sum(remaining.values()):,}", flush=True)

lock = threading.Lock()
wq: "queue.Queue" = queue.Queue()
marked = {p.stem.split("__")[0] for p in MARK.glob(f"*__B__{TIER}.json")}
n_done = 0
recent = []


def write_markers():
    """mark every finished week (with --order events weeks finish out of calendar order, so each week is marked on its own)"""
    for w in weeks:
        if remaining[w] > 0:
            if a.order == "calendar":
                break
            continue
        if w in marked:
            continue
        rec = {"week": w, "pipeline": "B", "tier": TIER, "finished": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": "3090", "precision": "bf16",
               "prompt": "v2", "order": a.order, "position": weeks.index(w) + 1, **stats[w]}
        (MARK / f"{w}__B__{TIER}.json").write_text(json.dumps(rec))
        marked.add(w)


def writer():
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
        except requests.HTTPError as ex_:  # over the server's 4096-token limit ('zalgo' text): counted as invalid, left unlabelled
            if ex_.response is None or "maximum context length" not in ex_.response.text:
                raise
            ok = False
            print(f"[B] too long, skipped: {r.week} {r.h}", flush=True)
            break
    with lock:
        n_done += 1
        recent.append(time.time())
        if ok:
            stats[r.week]["labelled"] += 1
        else:
            stats[r.week]["invalid"] += 1
        remaining[r.week] -= 1
        if remaining[r.week] == 0:
            write_markers()


def status(state, extra=None):
    now = time.time()
    with lock:
        r10 = [t for t in recent if t > now - 600]
        recent[:] = r10
        rate = len(r10) / min(600, now - t_start) if r10 else 0.0
        left = sum(remaining.values())
        cur = next((w for w in weeks if remaining[w] > 0), None)
        s = {"pipeline": "B", "tier": TIER, "machine": "3090", "state": state, "updated": time.strftime("%Y-%m-%d %H:%M:%S"),
             "labelled_this_run": n_done, "left": left, "calls_per_s_10min": round(rate, 2),
             "eta_h": round(left / rate / 3600, 1) if rate else None, "eta_h_with_margin": round(left / rate / 3600 * 1.25, 1) if rate else None,
             "weeks_marked": len(marked), "weeks_total": len(weeks), "current_week": cur,
             "invalid_total": sum(v["invalid"] for v in stats.values()), **(extra or {})}
    STATUS.write_text(json.dumps(s, indent=1))


write_markers()
t_start = time.time()  # after data loading, so the rate is not diluted by start-up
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
                while len(futs) > a.conc * 4:  # bounded queue keeps week order
                    f = futs.pop(0); f.result()
        for f in futs:
            f.result()
except BackendDown as ex_:
    print(f"[B {TIER}] server down: {ex_}", flush=True); rc = 3
wq.put(None); wt.join()
state = "done" if sum(remaining.values()) == 0 else ("server_down" if rc == 3 else "stopped")
status(state)
print(f"[B {TIER}] {state}: labelled {n_done:,} this run, weeks marked {len(marked)}/{len(weeks)}", flush=True)
sys.exit(rc)
