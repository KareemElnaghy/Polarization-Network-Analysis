"""Build the frozen evaluation set for the fp8-vs-16-bit check (once, seed 2026). Writes results/quant_check/eval_set.jsonl.
usage: .venv/Scripts/python.exe -I scripts/quant_check/build_eval_set.py
Items: the 100 hand-labelled TEST comments of the random-200 set (odd rows of results/llm/stance_confusion/stance_random200.csv, the split used
during prompt work: dev = even row index, test = odd), plus from the 5% edge sample 1,000 comments for A1 (first 300 also go to A2),
1,000 reply pairs for A3 and 1,000 for B, drawn evenly from 10 weeks spread over the year. Same filters as the labeller's load_shared."""
import os
for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "2"
import json
from pathlib import Path
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/quant_check"
OUT.mkdir(parents=True, exist_ok=True)
DST = OUT / "eval_set.jsonl"
if DST.exists():
    raise SystemExit(f"{DST} already exists (frozen); not rebuilding")
import pandas as pd
SEED = 2026
WEEKS = ["2016-01-18", "2016-02-29", "2016-04-11", "2016-05-23", "2016-07-04", "2016-07-25", "2016-08-29", "2016-09-26", "2016-10-17", "2016-11-07"]

items = []
g = pd.read_csv(ROOT / "results/llm/stance_confusion/stance_random200.csv").fillna("")
test = g.iloc[1::2]
for r in test.itertuples():
    base = {"set": "handtest", "gid": r.gid, "comment1": r.comment1, "comment2": r.comment2,
            "gold_stance": r.gold_v2, "gold_agreement": r.gold_agreement, "gold_affect": r.gold_affect}
    items.append(base | {"call": "A1", "id": f"hand-A1-{r.gid}"})
    items.append(base | {"call": "A2", "id": f"hand-A2-{r.gid}"})
    if r.comment2:
        items.append(base | {"call": "A3", "id": f"hand-A3-{r.gid}"})

t = ds.dataset(ROOT / "data/processed/edges_sampled/rate=0.05", format="parquet", partitioning="hive").to_table(
    columns=["comment_id", "parent_comment_id", "week", "body_clean", "parent_body_clean", "reply_removed", "parent_removed", "subreddit"])
keep = pc.and_(pc.greater(pc.utf8_length(pc.utf8_trim_whitespace(t["body_clean"])), 0), pc.greater(pc.utf8_length(pc.utf8_trim_whitespace(t["parent_body_clean"])), 0))
keep = pc.and_(keep, pc.is_in(t["subreddit"], value_set=pa.array(["politics", "PoliticalDiscussion"])))
keep = pc.and_(keep, pc.and_(pc.invert(t["reply_removed"]), pc.invert(t["parent_removed"])))
e = t.filter(keep).to_pandas()
e["week"] = pd.to_datetime(e.week.astype(str)).dt.strftime("%Y-%m-%d")
e = e[e.week.isin(WEEKS)]
used = set()


def draw(n, salt):
    per = n // len(WEEKS)
    parts = []
    for i, w in enumerate(WEEKS):
        pool = e[(e.week == w) & ~e.comment_id.isin(used)]
        s = pool.sample(per, random_state=SEED + salt * 100 + i)
        used.update(s.comment_id)
        parts.append(s)
    return pd.concat(parts).sample(frac=1, random_state=SEED + salt)


a1 = draw(1000, 1)
for k, r in enumerate(a1.itertuples()):
    base = {"set": "random", "comment_id": r.comment_id, "week": r.week, "comment1": r.body_clean, "comment2": r.parent_body_clean}
    items.append(base | {"call": "A1", "id": f"rnd-A1-{r.comment_id}"})
    if k < 300:
        items.append(base | {"call": "A2", "id": f"rnd-A2-{r.comment_id}"})
for call, salt in (("A3", 2), ("B", 3)):
    for r in draw(1000, salt).itertuples():
        items.append({"set": "random", "call": call, "id": f"rnd-{call}-{r.comment_id}", "comment_id": r.comment_id, "week": r.week,
                      "comment1": r.body_clean, "comment2": r.parent_body_clean})
with open(DST, "w", encoding="utf-8") as f:
    for it in items:
        f.write(json.dumps(it, ensure_ascii=False) + "\n")
print(f"MACHINE = 3090 | wrote {len(items)} items:", pd.Series([(i['set'], i['call']) for i in items]).value_counts().to_dict())
