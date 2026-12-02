"""Turns the 4080 evaluation files into extra_*/rel_* inputs for gt_layout/code/score_layout.py. POST-FREEZE, EXPLORATORY.
usage: gcn_layout_inputs.py <weekly_scores_5pct.csv> <reliability_5pct.csv> <out dir> <size label>"""
import sys
from pathlib import Path
import pandas as pd

w = pd.read_csv(sys.argv[1], dtype={"week": str}); r = pd.read_csv(sys.argv[2]); out = Path(sys.argv[3]); size = sys.argv[4]
COLS = [("signed", "S1", "C2 signed S1"), ("nograph", "S1", "C2 no-graph S1"), ("unsigned", "S1", "C2 unsigned S1"), ("shuffled", "S1", "C2 shuffled S1"),
        ("leaky", "S1", "C2 leaky S1"), ("silver", "S1", "C2 silver S1"), ("signed", "S1b", "C2 signed S1b"), ("signed", "S2", "C2 signed S2"),
        ("signed", "S3", "C2 signed S3"), ("nograph", "S3", "C2 no-graph S3"), ("signed", "S1_pred", "C2 signed S1, predicted sides"),
        ("nograph", "S1_pred", "C2 no-graph S1, predicted sides")]
X, R = {}, []
for v, s, name in COLS:
    name = f"{name} {size}"
    X[name] = w[w.variant == v].set_index("week")[s]
    m = r[(r.variant == v) & (r.score == s)]
    if len(m):
        R.append({"score": name, "reliability_SB": m.reliability_SB.iloc[0], "note": "5 seeds; side map not refit per half"})
out.mkdir(parents=True, exist_ok=True)
pd.DataFrame(X).rename_axis("week").to_csv(out / f"extra_gcn_v2_{size.strip('%')}.csv")
pd.DataFrame(R).to_csv(out / f"rel_gcn_v2_{size.strip('%')}.csv", index=False)
print(pd.DataFrame(X).describe().loc[["count", "mean", "std"]].T.round(4).to_string())
print(pd.DataFrame(R).round(3).to_string(index=False))
