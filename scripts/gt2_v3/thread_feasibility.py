"""Read-only thread feasibility check for ground truth #2 v3 (full run, labelled reply set).

Labelled reply set = the same set gt2lib.analyse_week uses: venue edges (r/politics + r/PoliticalDiscussion)
from data/processed/edges_clean, both source and target labelled in venue=shared/set=main.parquet,
heavy posters of that week treated as unlabelled. Writes nothing; prints only.

    .venv/Scripts/python.exe -I scripts/gt2_v3/thread_feasibility.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
EDGES = ROOT / "data/processed/edges_clean"
LABELS = ROOT / "data/processed/labels/venue=shared/set=main.parquet"
HEAVY = ROOT / "data/processed/labels/heavy_posters.parquet"
VENUE = ["politics", "PoliticalDiscussion"]
TYPES = ["LL", "LR", "RL", "RR"]


def main() -> None:
    lab = pd.read_parquet(LABELS, columns=["author", "side"])
    side = dict(zip(lab["author"].astype(str), np.where(lab["side"] == "rep", "R", "L")))
    heavy = pd.read_parquet(HEAVY, columns=["week_start", "author"])
    heavy["week_start"] = heavy["week_start"].astype(str).str[:10]
    heavy_by_week = heavy.groupby("week_start")["author"].apply(set).to_dict()

    weeks = sorted(p.name[5:] for p in EDGES.glob("week=*"))
    rows, link_parts = [], []
    for w in weeks:
        d = pq.read_table(EDGES / f"week={w}/part.parquet", columns=["link_id", "source", "target"],
                          filters=[("subreddit", "in", VENUE)]).to_pandas()
        hv = heavy_by_week.get(w, set())
        s = d["source"].map(side).where(~d["source"].isin(hv))
        t = d["target"].map(side).where(~d["target"].isin(hv))
        ok = s.notna() & t.notna()
        d = pd.DataFrame({"link_id": d.loc[ok, "link_id"].to_numpy(), "dt": (s[ok] + t[ok]).to_numpy()})
        d["cross"] = d["dt"].isin(["LR", "RL"])
        link_parts.append(pd.DataFrame({"week": w, "link_id": d["link_id"], "cross": d["cross"]}))

        ct = pd.crosstab(d["link_id"], d["dt"]).reindex(columns=TYPES, fill_value=0)
        same = ct["LL"] + ct["RR"]
        cross = ct["LR"] + ct["RL"]
        mixed = ct[(same > 0) & (cross > 0)]
        n_lab = len(d)
        rows.append({"week": w, "n_labelled": n_lab, "n_threads": len(ct), "n_mixed": len(mixed),
                     "share_replies_in_mixed": mixed.to_numpy().sum() / n_lab if n_lab else np.nan,
                     **{f"med_{k}": float(mixed[k].median()) if len(mixed) else np.nan for k in TYPES},
                     "mixed_with_all4": int((mixed > 0).all(axis=1).sum())})

    r = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(f"Labelled reply set: {len(r)} weeks, {int(r['n_labelled'].sum()):,} labelled replies, "
          "venue r/politics + r/PoliticalDiscussion, both ends labelled (heavy posters unlabelled that week).")
    print("Mixed thread = link_id with >= 1 same-side (LL/RR) AND >= 1 cross-side (LR/RL) labelled reply in that week.\n")

    cols = ["n_labelled", "n_threads", "n_mixed", "share_replies_in_mixed", "mixed_with_all4"] + [f"med_{k}" for k in TYPES]
    summ = pd.DataFrame({"mean": r[cols].mean(), "min": r[cols].min(), "week of min": [r.loc[r[c].idxmin(), "week"] for c in cols]})
    print("Weekly summary (median replies per direction type are medians across that week's mixed threads):")
    print(summ.to_string(float_format=lambda x: f"{x:,.3f}"))
    print("\n5 weakest weeks by number of mixed threads:")
    print(r.nsmallest(5, "n_mixed")[["week"] + cols].to_string(index=False, float_format=lambda x: f"{x:,.3f}"))
    print("\n5 weakest weeks by share of labelled replies in mixed threads:")
    print(r.nsmallest(5, "share_replies_in_mixed")[["week"] + cols].to_string(index=False, float_format=lambda x: f"{x:,.3f}"))

    # threads spanning weeks
    L = pd.concat(link_parts, ignore_index=True)
    nweeks = L.groupby("link_id")["week"].nunique()
    multi = nweeks[nweeks > 1].index
    in_multi = L["link_id"].isin(multi)
    print("\nThreads spanning weeks (labelled replies only):")
    print(f"- distinct link_ids: {len(nweeks):,}; in more than one week: {len(multi):,} ({100 * len(multi) / len(nweeks):.2f}%); "
          f"max weeks for one thread: {int(nweeks.max())}")
    print(f"- labelled replies in threads that span weeks: {int(in_multi.sum()):,} of {len(L):,} ({100 * in_multi.mean():.2f}%)")
    print("- weeks spanned, distribution:", nweeks.value_counts().sort_index().to_dict())
    # does pooling across weeks create mixed threads that are not mixed in any single week?
    g = L.groupby("link_id")["cross"].agg(["any", "all"])
    mixed_pooled = set(g[(g["any"]) & (~g["all"])].index)
    gw = L.groupby(["link_id", "week"])["cross"].agg(["any", "all"])
    mixed_weekly = set(gw[(gw["any"]) & (~gw["all"])].index.get_level_values(0))
    print(f"- threads mixed when pooled over the year: {len(mixed_pooled):,}; mixed within at least one single week: "
          f"{len(mixed_weekly):,}; mixed only after pooling across weeks: {len(mixed_pooled - mixed_weekly):,}")


if __name__ == "__main__":
    main()
