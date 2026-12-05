"""GCN monthly 20%: Spearman of monthly scores with the monthly vote GT (pooled replies of the month's full weeks; same recipe as the weekly package) and its residual.
n = 12, SUGGESTIVE. CI: moving-block bootstrap, block 2 (n is 12; block 4 as for weekly series would leave 9 start points), 5,000 draws. POST-FREEZE, EXPLORATORY."""
import sys, json
sys.path.insert(0, r"D:\SNA_final\speccurve\code")
import numpy as np, pandas as pd
import targets as T
S = T.E.S
M = json.load(open(r"D:\SNA_final\timescale\monthly_windows.json"))
keys = sorted(M); gt, ctl_rows = [], []
ctl = pd.read_csv(T.E.sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str}); ctl.index = ctl.week_start.str[:10]
for k in keys:
    d = pd.concat([T.load(w) for w in M[k]], ignore_index=True)
    gt.append(T.weekly_gt(d)[0])
    c = ctl.reindex(M[k]); ctl_rows.append((np.average(c.left_share, weights=c.n_replies), c.n_replies.sum()))
y = np.array(gt); ls, nv = np.array(ctl_rows).T
rk = lambda v: pd.Series(v).rank().to_numpy()
X = np.c_[np.ones(12), rk(ls), rk(np.log(nv))]; res = rk(y) - X @ np.linalg.lstsq(X, rk(y), rcond=None)[0]
sc = pd.read_csv(r"D:\SNA_final\speccurve\monthly_scores_20pct.csv"); sc["m"] = sc.week.str[5:7].astype(int)
out = [{"month": k, "vote_GT_pooled": g} for k, g in zip(keys, gt)]; pd.DataFrame(out).to_csv(r"D:\SNA_final\speccurve\monthly_gt.csv", index=False)
def ci(a, b, block=2, B=5000):
    rng = np.random.default_rng(0); n = len(a); r = []
    for _ in range(B):
        s = rng.integers(0, n - block + 1, int(np.ceil(n / block))); j = (s[:, None] + np.arange(block)).ravel()[:n]
        r.append(S.rho(a[j], b[j]))
    return np.nanpercentile(r, [2.5, 97.5])
rows = []
for v, g in sc.groupby("variant"):
    g = g.sort_values("m")
    for s in ("S1", "S1b", "S3"):
        x = g[s].to_numpy(float)
        for t, tt in (("vote GT", y), ("vote GT residual", res)):
            lo, hi = ci(x, tt); rows.append({"variant": v, "score": s, "target": t, "rho": S.rho(x, tt), "lo": lo, "hi": hi, "n": 12})
R = pd.DataFrame(rows); R["tag"] = "post-freeze, exploratory, n=12 months, suggestive; block bootstrap block 2"; R.to_csv(r"D:\SNA_final\speccurve\monthly_gcn_rho.csv", index=False)
print(R[R.score == "S1"].round(2).to_string(index=False))
