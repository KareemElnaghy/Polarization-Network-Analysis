"""W5 summary: rho of rescored P_B with the primary vote GT and its residual (T1), per family/level, mean and range over repeats; figures per family."""
import sys, glob
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "results/sentiment_B_e298552ea126/code"))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import eval_sb as E
S, sb = E.S, E.sb
OUT = Path(r"D:\SNA_final\perturb"); F = list(sb.weeks_full())
G = E.gt().reindex(F); y = G.gt2_vote_polarization.to_numpy(float)
ctl = pd.read_csv(sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str}); ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(F)
left, nrep = ctl.left_share.to_numpy(float), ctl.n_replies.to_numpy(float)
rk = lambda v: pd.Series(v).rank().to_numpy()
def resid(t, l, v):
    X = np.c_[np.ones(len(t)), rk(l), rk(np.log(v))]; return rk(t) - X @ np.linalg.lstsq(X, rk(t), rcond=None)[0]
d = pd.concat([pd.read_csv(f) for f in glob.glob(str(OUT / "scores/*.csv"))]); d = d[d.rep != 99]
ref = pd.read_csv(Path("results/postfreeze_summaries/gt_layout/weekly_scores_all.csv"), dtype={"week": str}).set_index("week").reindex(F)["B LLM (P_B) 5%"].to_numpy(float)
rows = [{"family": "unperturbed R=20 (reference)", "level": 0, "rep": 0, "n": 51, "rho_raw": S.rho(ref, y), "rho_resid": S.rho(ref, resid(y, left, nrep))}]
for (fam, lv, rep), g in d.groupby(["family", "level", "rep"]):
    if fam == "window":
        k = lv; blocks = [F[i:i + k] for i in range(0, len(F), k) if i + k <= len(F)]
        s = g.set_index("week").P_B.reindex([b[0] for b in blocks]).to_numpy(float)
        ix = [[F.index(w) for w in b] for b in blocks]; wgt = [nrep[i] for i in ix]
        gy = np.array([np.average(y[i], weights=w) for i, w in zip(ix, wgt)]); gl = np.array([np.average(left[i], weights=w) for i, w in zip(ix, wgt)]); gv = np.array([w.sum() for w in wgt])
    else:
        s = g.set_index("week").P_B.reindex(F).to_numpy(float); gy, gl, gv = y, left, nrep
    m = ~np.isnan(s) & ~np.isnan(gy)
    rows.append({"family": fam, "level": lv, "rep": rep, "n": int(m.sum()), "rho_raw": S.rho(s[m], gy[m]), "rho_resid": S.rho(s[m], resid(gy, gl, gv)[m])})
R = pd.DataFrame(rows); R.to_csv(OUT / "perturb_by_rep.csv", index=False)
T = R[R.family != "unperturbed R=20 (reference)"].groupby(["family", "level"]).agg(n_reps=("rep", "count"), n_units=("n", "mean"), raw_mean=("rho_raw", "mean"), raw_min=("rho_raw", "min"), raw_max=("rho_raw", "max"),
    res_mean=("rho_resid", "mean"), res_min=("rho_resid", "min"), res_max=("rho_resid", "max")).reset_index(); T.to_csv(OUT / "perturb_table.csv", index=False)
print(R.iloc[0].to_dict()); print(T.round(2).to_string(index=False))
groups = {"dropout": ["dropout"], "rewiring": ["rewire", "cluster"], "signs": ["signshuffle", "flipwithin"], "removal": ["tophubs", "topthreads"], "window": ["window"]}
r0 = R.iloc[0]
for nm, fams in groups.items():
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    for a, (c, lab) in zip(ax, (("raw", "vote GT"), ("res", "vote GT, residual"))):
        for fam in fams:
            t = T[T.family == fam]; xs = t.level.astype(str) if fam != "dropout" else t.level
            a.errorbar(range(len(t)) if fam != "dropout" else t.level, t[f"{c}_mean"], yerr=[t[f"{c}_mean"] - t[f"{c}_min"], t[f"{c}_max"] - t[f"{c}_mean"]], marker="o", capsize=3, label=fam)
            if fam != "dropout": a.set_xticks(range(len(t))); a.set_xticklabels([f"{fam}\n{l}" if len(fams) > 1 else str(l) for l in t.level], fontsize=7)
        a.axhline(r0["rho_raw" if c == "raw" else "rho_resid"], color="k", ls="--", lw=1, label="unperturbed (R=20)"); a.axhline(0, color="grey", lw=.5); a.set_title(f"{nm}: rho with {lab}", fontsize=9); a.set_ylabel("Spearman")
    ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(OUT / f"fig_{nm}.png", dpi=130); plt.close(fig)
