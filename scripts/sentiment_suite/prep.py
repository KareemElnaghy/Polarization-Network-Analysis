"""A0: verify the reply table, join subreddit + side labels, write the compact base table and the text table (Part B).

Outputs (TMP = D:\\SNA_gt\\tmp\\sentiment_suite):
  base.parquet  comment_id, link_id, week, source, target, subreddit, vader, s_side, t_side (0 left/dem, 1 right/rep,
                NaN = unlabelled or heavy poster of the week, exactly as GT2), par (crc32(comment_id) & 1: odd/even split)
  text.parquet  comment_id, week, text (= body of edges_5pct_labelled = body_clean, the text VADER was computed on), nchar
  prep_info.json
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import ROOT, TMP, log, write_json  # noqa: E402

import hashlib
import zlib

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

pa.set_cpu_count(2)
pa.set_io_thread_count(2)
E = Path(r"D:\analysis_v3\rq3_5pct\edges")
REPLIES = E / "replies.parquet"
LABELLED = E / "edges_5pct_labelled.parquet"
S05 = ROOT / "data/processed/edges_sampled/rate=0.05"
LABELS = ROOT / "data/processed/labels/venue=shared/set=main.parquet"
HEAVY = ROOT / "data/processed/labels/heavy_posters.parquet"
COLS = ["comment_id", "link_id", "week", "source", "target", "h", "f_agreement", "p_agree", "p_neutral", "p_disagree", "vader"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    info = {}
    if (TMP / "base.parquet").exists() and (TMP / "text.parquet").exists() and (TMP / "prep_info.json").exists():
        log("A0: already done")
        return
    hx = sha256(REPLIES)
    info["replies_sha256"] = hx
    if not hx.startswith("038f7fe8"):
        raise SystemExit(f"replies.parquet hash {hx} does not start with 038f7fe8")
    r = pd.read_parquet(REPLIES)
    info["rows"] = len(r)
    info["columns"] = list(r.columns)
    if len(r) != 617_567 or list(r.columns) != COLS:
        raise SystemExit(f"replies.parquet: {len(r)} rows / columns {list(r.columns)}")
    weeks = sorted(r["week"].unique())
    info["weeks"] = [weeks[0], weeks[-1], len(weeks)]
    assert len(weeks) == 53 and weeks[0] == "2015-12-28" and weeks[-1] == "2016-12-26", weeks
    log(f"A0: replies.parquet ok: sha256 {hx[:12]}..., {len(r)} rows, 53 weeks")
    r = r[["comment_id", "link_id", "week", "source", "target", "vader"]]

    # subreddit from the 5% sample the labeller drew from (same comment ids)
    sub = pq.read_table(S05, columns=["comment_id", "subreddit"]).to_pandas().drop_duplicates("comment_id")
    r = r.merge(sub, on="comment_id", how="left", validate="1:1")
    info["subreddit_missing"] = int(r["subreddit"].isna().sum())
    info["subreddit_counts"] = r["subreddit"].value_counts(dropna=False).to_dict()
    log(f"A0: subreddit joined; counts {info['subreddit_counts']}")

    # side labels (dem = left 0, rep = right 1), heavy posters of the week unlabelled at both ends (as GT2)
    lab = pd.read_parquet(LABELS, columns=["author", "side"])
    side_map = dict(zip(lab["author"].astype(str), (lab["side"] == "rep").astype(np.int8)))
    heavy = pd.read_parquet(HEAVY)
    hk = set(zip(heavy["week_start"].astype(str), heavy["author"].astype(str)))
    s = r["source"].astype(str).map(side_map).astype(float)
    t = r["target"].astype(str).map(side_map).astype(float)
    hs = np.fromiter(((w, a) in hk for w, a in zip(r["week"], r["source"].astype(str))), bool, len(r))
    ht = np.fromiter(((w, a) in hk for w, a in zip(r["week"], r["target"].astype(str))), bool, len(r))
    info["labelled_source_raw"] = int(s.notna().sum())
    info["labelled_target_raw"] = int(t.notna().sum())
    info["heavy_source_rows"] = int((hs & s.notna()).sum())
    info["heavy_target_rows"] = int((ht & t.notna()).sum())
    s[hs] = np.nan
    t[ht] = np.nan
    r["s_side"], r["t_side"] = s.to_numpy(), t.to_numpy()
    info["both_labelled"] = int((s.notna() & t.notna()).sum())
    info["self_loops"] = int((r["source"] == r["target"]).sum())
    r["par"] = np.fromiter((zlib.crc32(x.encode()) & 1 for x in r["comment_id"].astype(str)), np.int8, len(r))
    pq.write_table(pa.Table.from_pandas(r, preserve_index=False), TMP / "base.parquet.tmp")
    (TMP / "base.parquet.tmp").replace(TMP / "base.parquet")
    log(f"A0: base.parquet written; both ends labelled {info['both_labelled']} of {len(r)}")

    # text for Part B (body of the labelled 5% table = body_clean, untruncated; VADER used exactly this text)
    tx = pq.read_table(LABELLED, columns=["comment_id", "week", "body"]).to_pandas()
    tx = tx[tx["comment_id"].isin(set(r["comment_id"]))].drop_duplicates("comment_id")
    info["text_rows"] = len(tx)
    info["text_missing"] = int(len(r) - len(tx))
    tx = tx.rename(columns={"body": "text"})
    tx["text"] = tx["text"].fillna("")
    tx["nchar"] = tx["text"].str.len().astype(np.int32)
    info["nchar_quantiles"] = {str(q): float(tx["nchar"].quantile(q)) for q in (0.5, 0.9, 0.99, 1.0)}
    pq.write_table(pa.Table.from_pandas(tx, preserve_index=False), TMP / "text.parquet.tmp")
    (TMP / "text.parquet.tmp").replace(TMP / "text.parquet")
    log(f"A0: text.parquet written: {len(tx)} texts; nchar quantiles {info['nchar_quantiles']}")
    write_json(info, TMP / "prep_info.json")


if __name__ == "__main__":
    main()
