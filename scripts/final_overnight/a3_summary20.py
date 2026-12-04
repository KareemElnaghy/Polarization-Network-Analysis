import sys, glob
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "results/sentiment_B_e298552ea126/code"))
import numpy as np, pandas as pd
import eval_sb as E
S, sb = E.S, E.sb
W = Path(r"D:\SNA_final\a3signs"); F = list(sb.weeks_full()); NB, BL = 5000, 4
G = E.gt().reindex(F); y = G.gt2_vote_polarization.to_numpy(float)
ctl = pd.read_csv(sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str}); ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(F)
rk = lambda v: pd.Series(v).rank().to_numpy()
X = np.c_[np.ones(len(F)), rk(ctl.left_share.to_numpy(float)), rk(np.log(ctl.n_replies.to_numpy(float)))]; res = rk(y) - X @ np.linalg.lstsq(X, rk(y), rcond=None)[0]
d = pd.concat(pd.read_parquet(f) for f in glob.glob(str(W / "scores/20__*__point__*.parquet")))
Wk = pd.read_csv("D:/SNA_final/layout_all20/out/weekly_scores_all.csv", dtype={"week": str}).set_index("week").reindex(F)
out = []
def ci(a, b):
    m = ~np.isnan(a) & ~np.isnan(b); return S.block_boot(lambda u, v: S.rho(u, v), [a[m], b[m]], NB, BL, 0)
sp = pd.concat(pd.read_parquet(f) for f in glob.glob(str(W / "scores/20__soft__split__*.parquet")))
for v in ("soft",):
    x = d[d.variant == v].set_index("week").P_B.reindex(F).to_numpy(float); name = "B A3 signs 20%"
    for t, tt in (("vote GT", y), ("vote GT residual", res)):
        r, lo, hi = ci(x, tt); out.append({"score": name, "target": t, "rho": r, "lo": lo, "hi": hi, "weeks": int((~np.isnan(x)).sum())})
    if v == "soft": Wk[name] = x
for name in tuple(n for n in ("B LLM (P_B) 20%", "B LLM binary signs 20%", "B VADER signs 20%", "B RoBERTa soft 20%") if n in Wk.columns):
    x = Wk[name].to_numpy(float)
    for t, tt in (("vote GT", y), ("vote GT residual", res)):
        r, lo, hi = ci(x, tt); out.append({"score": name, "target": t, "rho": r, "lo": lo, "hi": hi, "weeks": int((~np.isnan(x)).sum())})
rel = []
for seed, g in sp.groupby("seed"):
    t = g.pivot(index="week", columns="half", values="P_B").dropna(); rel.append(S.rho(t[0].values, t[1].values))
cov = d[d.variant == "soft"].a3_coverage.mean(); sh = d[d.variant == "soft"]
R = pd.DataFrame(out); R.to_csv(W / "a3_signed_20pct_rho.csv", index=False)
print(R.round(2).to_string(index=False)); print("split-half r per seed", np.round(rel, 3), "SB", float(S.spearman_brown(np.mean(rel))), "seeds", len(rel))
print("A3 coverage mean", round(cov, 3), "neg_pair_share", sh.neg_pair_share.mean().round(3), "zero_pair_share", sh.zero_pair_share.mean().round(3), "P_B mean", sh.P_B.mean().round(4), "sd", sh.P_B.std().round(4))
Wk.drop(columns=[c for c in Wk.columns if c == "tag"]).to_csv(W / "weekly_with_a3_20.csv")
