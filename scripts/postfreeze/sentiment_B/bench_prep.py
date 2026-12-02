"""Benchmark input: 2,000 replies drawn (seed 20261202) from the 5% replies that the sentiment suite already scored (fp32, 512 tokens),
so the suite scores are the unquantized reference. Post-freeze, exploratory."""
import glob, pandas as pd
W = r"D:\sentiment_B_e298552ea126\work"
ro = pd.concat([pd.read_csv(f) for f in glob.glob(r"D:\SNA_gt\sentiment_suite\scores\roberta\chunk_*.csv")])
tx = pd.read_parquet(r"D:\SNA_gt\tmp\sentiment_suite\text.parquet", columns=["comment_id", "text"])
s = ro.sample(2000, random_state=20261202)[["comment_id"]].merge(tx, on="comment_id", how="left", validate="1:1")
assert s.text.notna().all()
s.to_parquet(W + r"\bench_2000.parquet", index=False)
print(len(s), s.text.str.len().describe().round(0).to_dict())
