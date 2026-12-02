"""Coverage of the 28 Nov suite scores (RoBERTa/toxicity, hash deciles 0-2) on each size's edge-set replies, per week. Post-freeze, exploratory."""
import glob, pandas as pd
W = r"D:\sentiment_B_e298552ea126"
ro = set(pd.concat([pd.read_csv(f, usecols=["comment_id"]) for f in glob.glob(r"D:\SNA_gt\sentiment_suite\scores\roberta\chunk_*.csv")]).comment_id)
tx = set(pd.concat([pd.read_csv(f, usecols=["comment_id"]) for f in glob.glob(r"D:\SNA_gt\sentiment_suite\scores\toxicity\chunk_*.csv")]).comment_id)
rows = []
for size, p in (("5pct", r"D:\analysis_v3\rq3_5pct\edges\replies.parquet"), ("20pct", r"D:\analysis_v3\rq3_20pct\edges\replies.parquet")):
    r = pd.read_parquet(p, columns=["comment_id", "week"])
    for w, g in r.groupby("week"):
        rows.append({"size": size, "week": str(w), "n_replies": len(g), "roberta_cov": g.comment_id.isin(ro).mean(), "toxicity_cov": g.comment_id.isin(tx).mean()})
for f in sorted(glob.glob(r"D:\analysis_v3\rq124_5pct\bfull\full_replies_*.parquet")):
    g = pd.read_parquet(f, columns=["comment_id", "week"])
    rows.append({"size": "full", "week": str(g.week.iloc[0]), "n_replies": len(g), "roberta_cov": g.comment_id.isin(ro).mean(), "toxicity_cov": g.comment_id.isin(tx).mean()})
d = pd.DataFrame(rows)
d.to_csv(W + r"\coverage_suite_scores_per_week.csv", index=False)
for s, g in d.groupby("size"):
    for m in ("roberta_cov", "toxicity_cov"):
        print(s, m, "weeks", len(g), "full", int((g[m] >= 1).sum()), "partial", int(((g[m] > 0) & (g[m] < 1)).sum()), "none", int((g[m] == 0).sum()),
              "share overall", round((g[m] * g.n_replies).sum() / g.n_replies.sum(), 4), "week min/max", round(g[m].min(), 3), round(g[m].max(), 3))
