"""Monthly 20% analysis (post-freeze, exploratory, n=12 months, suggestive). Rules: D:/SNA_final/timescale/monthly20/RULES.md. Reads task jsons (m20_score.py) + A_monthly20_scores.csv (m20_pa.py)."""
import glob, json
import numpy as np, pandas as pd
from scipy.stats import spearmanr
OUT = "D:/SNA_final/timescale/monthly20"
MON = json.load(open("D:/SNA_final/timescale/monthly_windows.json")); keys = sorted(MON)
gt = pd.read_csv("D:/SNA_final/speccurve/monthly_gt.csv").set_index("month").vote_GT_pooled.reindex(keys).to_numpy()
ctl = pd.read_csv("D:/sentiment_B_e298552ea126/ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str}); ctl.index = ctl.week_start.str[:10]
c = [(np.average(ctl.reindex(MON[k]).left_share, weights=ctl.reindex(MON[k]).n_replies), ctl.reindex(MON[k]).n_replies.sum()) for k in keys]
ls, nv = np.array(c).T; rk = lambda v: pd.Series(v).rank().to_numpy()
X = np.c_[np.ones(12), rk(ls), rk(np.log(nv))]; res = rk(gt) - X @ np.linalg.lstsq(X, rk(gt), rcond=None)[0]
def rho(a, b):
    ok = ~(np.isnan(a) | np.isnan(b))
    return float(spearmanr(a[ok], b[ok])[0]) if ok.sum() >= 4 else np.nan
def ci(a, b, block=2, B=5000):
    rng = np.random.default_rng(0); n = len(a); r = []
    for _ in range(B):
        s = rng.integers(0, n - block + 1, int(np.ceil(n / block))); j = (s[:, None] + np.arange(block)).ravel()[:n]; r.append(rho(a[j], b[j]))
    return np.nanpercentile(r, [2.5, 97.5])
# identity: reproduce the existing GCN monthly rho (C_signed S1 vs vote GT, vote GT residual)
g = pd.read_csv("D:/SNA_final/speccurve/monthly_scores_20pct.csv"); g = g[g.variant == "C_signed"].sort_values("week")
old = pd.read_csv("D:/SNA_final/speccurve/monthly_gcn_rho.csv"); old = old[(old.variant == "C_signed") & (old.score == "S1")].set_index("target").rho
print("identity GCN S1:", rho(g.S1.to_numpy(), gt), old["vote GT"], "| residual", rho(g.S1.to_numpy(), res), old["vote GT residual"])
# series
S = {}; cov = []
a = pd.read_csv(f"{OUT}/A_monthly20_scores.csv"); ap = a[a.stage == "point"].set_index("month").P
S["A"] = ap.reindex(keys).to_numpy(float)
for _, r in a[a.stage == "point"].iterrows(): cov.append(dict(arm="A", month=r.month, n_weeks=r.n_weeks, n_replies=r.n_scored, note="scored A edges"))
rows = []
for f in glob.glob(f"{OUT}/tasks/*.json"): rows += json.load(open(f))
T = pd.DataFrame(rows)
if len(T):
    pt = T[T.stage == "point"]
    for arm, g_ in pt.groupby("arm"):
        S[arm] = g_.set_index("month").P_B.reindex(keys).to_numpy(float)
        for _, r in g_.iterrows(): cov.append(dict(arm=arm, month=r.month, n_weeks=r.n_weeks, n_replies=r.n_replies, note=("A3 coverage %.3f" % r.a3_coverage) if arm == "B_a3" else "", R=r.R))
tag = "post-freeze, exploratory, n=12 months, suggestive; block bootstrap block 2, 5000 draws"
out = []
for arm, x in S.items():
    for tn, y in (("vote GT", gt), ("vote GT residual", res)):
        lo, hi = ci(x, y) if np.isfinite(x).sum() == 12 else (np.nan, np.nan)
        out.append(dict(arm=arm, target=tn, rho=rho(x, y), lo=lo, hi=hi, n=int(np.isfinite(x).sum()), tag=tag))
R = pd.DataFrame(out); R.to_csv(f"{OUT}/monthly20_rho.csv", index=False); print(R.round(3).to_string(index=False))
pd.DataFrame(cov).to_csv(f"{OUT}/monthly20_coverage.csv", index=False)
wide = pd.DataFrame(S, index=keys); wide["vote_GT"] = gt; wide["vote_GT_resid"] = res; wide.to_csv(f"{OUT}/monthly20_series.csv"); print(wide.round(4).to_string())
# reliability
rel = []
def one(arm, df, col):
    per = []
    for seed, gg in df.groupby("seed"):
        t = gg.pivot(index="month", columns="half", values=col).dropna()
        if len(t) == 12: per.append(rho(t[0].to_numpy(), t[1].to_numpy()))
    if per:
        m = float(np.mean(per)); rel.append(dict(arm=arm, seeds=len(per), mean_r_half=m, reliability_SB=2 * m / (1 + m), per_seed=[round(x, 3) for x in per], months=12))
one("A", a[a.stage == "split"].assign(seed=lambda d: d.seed.astype(int)), "P")
if len(T):
    for arm, g_ in T[T.stage == "split"].groupby("arm"): one(arm, g_, "P_B")
RL = pd.DataFrame(rel); RL["tag"] = "post-freeze, exploratory; P recomputed on each half (threads split by rq3 draw)"; RL.to_csv(f"{OUT}/monthly20_reliability.csv", index=False); print(RL.round(3).to_string(index=False))
