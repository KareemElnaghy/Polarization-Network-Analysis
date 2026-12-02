"""Pipeline A work lists for FULL weeks, one file per week (same selection and hashing as build_worklist_a.py).
Output: D:/SNA_A_full/worklist_A_full_<week>.jsonl.gz (existing files are skipped).
usage (Windows, repo venv): python scripts/labelling_v3/build_worklist_a_full.py"""
import csv, gzip, json, os, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
import pyarrow.compute as pc, pyarrow.dataset as ds  # noqa: E402
from src.algorithms.llm.data import SHARED  # noqa: E402
from src.algorithms.llm.schema import pair_hash  # noqa: E402

OUT = Path("D:/SNA_A_full")
OUT.mkdir(parents=True, exist_ok=True)
MAXC = {"parent": 1200, "body": 1200}
weeks = Path("data/llm_v3/b_full_queue.txt").read_text().split()
def load_week(week):
    """data.load_full plus parent_comment_id (same filters)."""
    f = pc.field("subreddit").isin(SHARED) & ~pc.field("reply_removed") & ~pc.field("parent_removed") & (pc.field("week") == week)
    cols = ["comment_id", "parent_comment_id", "week", "body_clean", "parent_body_clean"]
    t = ds.dataset("data/processed/edges_clean", format="parquet", partitioning="hive").to_table(columns=cols, filter=f).to_pandas()
    t = t.rename(columns={"body_clean": "body", "parent_body_clean": "parent"})
    t["week"] = t.week.astype(str)
    return t[(t.body.str.strip() != "") & (t.parent.str.strip() != "")].reset_index(drop=True)


for week in weeks:
    out = OUT / f"worklist_A_full_{week}.jsonl.gz"
    if out.exists():
        continue
    e = load_week(week)
    sel = e.assign(role="edge")
    need = sel[~sel.parent_comment_id.isin(set(sel.comment_id))].groupby("parent_comment_id").agg(week=("week", "first"), text=("parent", "first"))
    own = e[e.comment_id.isin(need.index)].drop_duplicates("comment_id").set_index("comment_id")
    par = own.assign(week=need.week.reindex(own.index).values, role="parent").reset_index()
    rest = need[~need.index.isin(own.index)]
    roots = pd.DataFrame({"comment_id": rest.index, "parent_comment_id": None, "week": rest.week.values, "parent": "", "body": rest.text.values, "role": "root"})
    cols = ["comment_id", "week", "parent", "body", "role"]
    w = pd.concat([sel[cols], par[cols], roots[cols]], ignore_index=True)
    w["h"] = [pair_hash(p, b, MAXC) for p, b in zip(w.parent, w.body)]
    w = w.assign(_p=w.role.map({"edge": 0, "parent": 1, "root": 2})).sort_values(["week", "_p"], kind="stable").drop_duplicates("h")
    tmp = out.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        for r in w.itertuples():
            f.write(json.dumps({"week": r.week, "h": r.h, "role": r.role, "comment_id": r.comment_id, "comment1": r.body, "comment2": r.parent}, ensure_ascii=False) + "\n")
    os.replace(tmp, out)
    print(f"{week}: {len(w):,} items ({(w.role == 'edge').sum():,} reply pairs)", flush=True)
print("all work lists built", flush=True)
