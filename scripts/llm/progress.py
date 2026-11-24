"""One-line progress for an extraction run: pairs done / total, rate, ETA, failures, stop time.
usage (WSL, repo root): python scripts/llm/progress.py tier5pct_vllm
Counts rows in the store for the run's cache key (covers relaunches); rate is over the last ~10 min of store inserts."""
import json
import sqlite3
import sys
import time
from glob import glob

name = sys.argv[1] if len(sys.argv) > 1 else "tier5pct_vllm"
runs = sorted(glob(f"runs/llm/*_{name}"))
if not runs:
    sys.exit(f"no runs/llm/*_{name}")
m = json.load(open(f"{runs[-1]}/manifest.json"))
st = json.load(open(f"{runs[-1]}/status.json")) if glob(f"{runs[-1]}/status.json") else {}
cfg = m["config"]
total = st.get("unique") or 0
db = sqlite3.connect(f"file:{m.get('store', cfg['store'])}?mode=ro", uri=True)
key = (cfg["model"], cfg.get("quant_label", "?"), cfg["prompt_version"], cfg["temperature"], cfg["seed"])
q = "FROM extractions WHERE model=? AND quant=? AND prompt_version=? AND temperature=? AND seed=?"
done = db.execute(f"SELECT count(*) {q}", key).fetchone()[0]
now = time.time()
recent = db.execute(f"SELECT count(*), min(created) {q} AND created > ?", key + (now - 600,)).fetchone()
rate = recent[0] / (now - recent[1]) if recent[0] > 1 else 0.0
no_probs = db.execute(f"SELECT count(*) {q} AND p_agree IS NULL", key).fetchone()[0]
eta = (total - done) / rate if rate else float("inf")
fin = time.strftime("%a %H:%M", time.localtime(now + eta)) if rate else "?"
print(f"{name}: {done}/{total} pairs ({100 * done / max(total, 1):.1f}%), {rate:.2f} pairs/s (last 10 min), ETA {eta / 3600:.1f} h (~{fin}), "
      f"failed this attempt {st.get('failed', '?')}, no_probs {no_probs}, state {st.get('state', '?')}, stop-at {m.get('stop_at')}, "
      f"status updated {int(now - st.get('updated', now))} s ago")
