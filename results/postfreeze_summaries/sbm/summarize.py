import pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
O = "D:/SNA_final/sbm/"
pb = pd.read_csv(O + "pb_results.csv").rename(columns={"P_B": "score"}).assign(score_name="P_B")
g = pd.read_csv(O + "gcn_results.csv")
parts = [pb[["score_name", "dens", "acc", "pi", "rep", "score", "n", "m"]]]
for v, nm in (("C_signed", "C_signed S1"), ("C_mlp", "C_mlp S1 (no graph)")):
    d = g[g.variant == v].rename(columns={"S1": "score", "n_users": "n"}).assign(score_name=nm, m=np.nan)
    parts.append(d[["score_name", "dens", "acc", "pi", "rep", "score", "n", "m"]])
d = g[g.variant == "C_signed"].rename(columns={"auc": "score", "n_users": "n"}).assign(score_name="C_signed AUC vs labels (diagnostic)", m=np.nan); parts.append(d[["score_name", "dens", "acc", "pi", "rep", "score", "n", "m"]])
A = pd.concat(parts); A["dens"] = A.dens.astype(str)
A.to_csv(O + "all_scores_long.csv", index=False)
ORDER = ["acc100", "accB73", "accA3_70", "acc50"]
rows, means = [], []
for (sn, dn, ac), s in A.groupby(["score_name", "dens", "acc"]):
    mu = s.groupby("pi").score.agg(["mean", "std", "count"]).reset_index()
    rho, p = spearmanr(s.pi, s.score)
    mono = int((np.diff(mu["mean"].values) > 0).sum())
    rows.append(dict(score=sn, density=dn + "%", acc=ac, n_graphs=len(s), rho_pi_score=rho, p=p, monotone_steps_of_5=mono, mean_pi0=mu["mean"].iloc[0], mean_pi1=mu["mean"].iloc[-1], sd_within_level=mu["std"].mean(),
                     recovers_ordering=bool(rho >= 0.9 and mono == 5)))
    for _, r in mu.iterrows(): means.append(dict(score=sn, density=dn + "%", acc=ac, pi=r["pi"], mean=r["mean"], sd=r["std"], n=r["count"]))
T = pd.DataFrame(rows); T["acc"] = pd.Categorical(T.acc, ORDER); T = T.sort_values(["score", "density", "acc"]); T.to_csv(O + "summary_rho.csv", index=False)
pd.DataFrame(means).to_csv(O + "summary_means.csv", index=False)
print(T.round(3).to_string(index=False))
sc = ["P_B", "C_signed S1", "C_mlp S1 (no graph)"]
fig, ax = plt.subplots(len(sc), 2, figsize=(11, 9), sharex=True)
cols = {"acc100": "#1b9e77", "accB73": "#d95f02", "accA3_70": "#7570b3", "acc50": "#999999"}
M = pd.DataFrame(means)
for i, sn in enumerate(sc):
    for j, dn in enumerate(["5%", "20%"]):
        for ac in ORDER:
            m = M[(M.score == sn) & (M.density == dn) & (M.acc == ac)]
            ax[i, j].errorbar(m.pi, m["mean"], yerr=m.sd, label=ac, color=cols[ac], marker="o", ms=3, capsize=2)
        ax[i, j].set_title(f"{sn}, {dn}-like density", fontsize=9); ax[i, j].set_ylabel("score")
ax[-1, 0].set_xlabel("planted polarization pi"); ax[-1, 1].set_xlabel("planted polarization pi"); ax[0, 0].legend(fontsize=7, title="sign accuracy")
fig.suptitle("Synthetic signed SBM, post-freeze, exploratory (mean +- sd over 6 graphs)", fontsize=10); fig.tight_layout()
import os; os.makedirs(O, exist_ok=True); fig.savefig(O + "fig_sbm_recovery.png", dpi=130)
