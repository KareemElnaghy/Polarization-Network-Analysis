"""Build the Pipeline A work list for one sampling rate, in week order (same selection as scripts/llm/run_extraction.py in chow mode):
every reply pair (role edge) plus, for each parent that is not itself a sampled reply, its own (grandparent, parent) pair if present (role parent)
or a thread-root call with Comment2 = "" (role root). One JSON line per unique pair hash: week, h, role, comment1 (= body), comment2 (= parent).
A1 runs on every line; A3 on role == edge. Output: data/llm_v3/worklist_A_<tier>.jsonl.gz
usage (WSL, repo root): ~/pna-env/bin/python scripts/labelling_v3/build_worklist_a.py --rate 0.05"""
import argparse, gzip, json, os, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from src.algorithms.llm.data import load_shared  # noqa: E402
from src.algorithms.llm.schema import pair_hash  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--rate", type=float, required=True); a = ap.parse_args()
MAXC = {"parent": 1200, "body": 1200}
e = load_shared(a.rate)
sel = e.assign(role="edge")
need = sel[~sel.parent_comment_id.isin(set(sel.comment_id))].groupby("parent_comment_id").agg(week=("week", "first"), text=("parent", "first"))
own = e[e.comment_id.isin(need.index)].drop_duplicates("comment_id").set_index("comment_id")
par = own.assign(week=need.week.reindex(own.index).values, role="parent").reset_index()
rest = need[~need.index.isin(own.index)]
roots = pd.DataFrame({"comment_id": rest.index, "parent_comment_id": None, "week": rest.week.values, "parent": "", "body": rest.text.values, "role": "root"})
cols = ["comment_id", "week", "parent", "body", "role"]
w = pd.concat([sel[cols], par[cols], roots[cols]], ignore_index=True)
w["h"] = [pair_hash(p, b, MAXC) for p, b in zip(w.parent, w.body)]
pri = {"edge": 0, "parent": 1, "root": 2}
w = w.assign(_p=w.role.map(pri)).sort_values(["week", "_p"], kind="stable").drop_duplicates("h")
tier = f"{int(a.rate * 100)}pct"
out = ROOT / f"data/llm_v3/worklist_A_{tier}.jsonl.gz"
out.parent.mkdir(parents=True, exist_ok=True)
with gzip.open(out, "wt", encoding="utf-8") as f:
    for r in w.itertuples():
        f.write(json.dumps({"week": r.week, "h": r.h, "role": r.role, "comment_id": r.comment_id, "comment1": r.body, "comment2": r.parent}, ensure_ascii=False) + "\n")
print(f"{tier}: {len(w):,} unique A1 items ({(w.role == 'edge').sum():,} reply pairs for A3) in {w.week.nunique()} weeks -> {out}")
