"""A3-signs arm: 4080 eval files -> extra_*/rel_* for score_layout. POST-FREEZE, EXPLORATORY. usage: gcn_layout_inputs_a3arm.py <weekly_scores.csv> <reliability.csv> <out dir>"""
import sys
from pathlib import Path
import pandas as pd
w = pd.read_csv(sys.argv[1], dtype={"week": str}); r = pd.read_csv(sys.argv[2]); out = Path(sys.argv[3])
COLS = [("S1", "C2 A3arm signed S1 20%"), ("S1b", "C2 A3arm signed S1b 20%"), ("S2", "C2 A3arm signed S2 20%"), ("S3", "C2 A3arm signed S3 20%"),
        ("S1_pred", "C2 A3arm signed S1, predicted sides 20%")]
X, R = {}, []
for s, name in COLS:
    X[name] = w[w.variant == "signed"].set_index("week")[s]
    m = r[(r.variant == "signed") & (r.score == s)]
    if len(m):
        R.append({"score": name, "reliability_SB": m.reliability_SB.iloc[0], "note": "5 seeds; side map not refit per half"})
out.mkdir(parents=True, exist_ok=True)
pd.DataFrame(X).rename_axis("week").to_csv(out / "extra_gcn_a3arm_20.csv"); pd.DataFrame(R).to_csv(out / "rel_gcn_a3arm_20.csv", index=False)
print(pd.DataFrame(X).describe().loc[["count", "mean", "std"]].T.round(4).to_string()); print(pd.DataFrame(R).round(3).to_string(index=False))
