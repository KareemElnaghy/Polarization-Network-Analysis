"""Stage-2 summary (Windows): rho of perturbed B 20% (P_B) and C 5% (S1) with the primary vote GT and its residual, per family/level; effect sizes vs the unperturbed baseline.
usage: D:\analysis_v3\.venv\Scripts\python.exe s2_summary.py   (scores pulled to D:\SNA_final\perturb_stage2\scores_B20 / scores_C5 first). POST-FREEZE, EXPLORATORY."""
import sys, glob
from pathlib import Path
REPO = Path(r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis"); sys.path.insert(0, str(REPO / "results/sentiment_B_e298552ea126/code"))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import eval_sb as E
S, sb = E.S, E.sb
OUT = Path(r"D:\SNA_final\perturb_stage2"); PUB = REPO / "results/postfreeze_summaries/perturb_stage2"; F = list(sb.weeks_full())
G = E.gt().reindex(F); y = G.gt2_vote_polarization.to_numpy(float)
ctl = pd.read_csv(sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str}); ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(F)
left, nrep = ctl.left_share.to_numpy(float), ctl.n_replies.to_numpy(float)
rk = lambda v: pd.Series(v).rank().to_numpy()
def resid(t, l, v):
    X = np.c_[np.ones(len(t)), rk(l), rk(np.log(v))]; return rk(t) - X @ np.linalg.lstsq(X, rk(t), rcond=None)[0]
wsa = pd.read_csv(REPO / "results/postfreeze_summaries/gt_layout/weekly_scores_all.csv", dtype={"week": str}).set_index("week").reindex(F)
gc = pd.read_csv(REPO / "results/postfreeze_summaries/W3b_gcn_c_v2/gt_eval/weekly_scores_5pct.csv", dtype={"week": str}) if (REPO / "results/postfreeze_summaries/W3b_gcn_c_v2/gt_eval/weekly_scores_5pct.csv").exists() else None
REF = {"B20": ("B 20% (P_B, R=5 / 3 restarts)", "P_B", wsa["B LLM (P_B) 20%"].to_numpy(float), "scores_B20")}
cs = Path(r"D:\SNA_final\gcn_c_v2")
cand = list(Path(r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis").glob("results/postfreeze_summaries/W3b_gcn_c_v2/**/weekly_scores_5pct.csv")) + list(Path(r"D:\SNA_final").glob("gcn_c_v2/**/weekly_scores_5pct.csv"))
if cand:
    w5 = pd.read_csv(cand[0], dtype={"week": str}); w5 = w5[w5.variant == "signed"].set_index("week").reindex(F)
    REF["C5"] = ("C 5% (GCN retrained, S1)", "S1", w5.S1.to_numpy(float), "scores_C5")
w20 = pd.read_csv(r"D:\SNA_final\gcn_c_v2\eval20\weekly_scores_20pct.csv", dtype={"week": str}); w20 = w20[w20.variant == "signed"].set_index("week").reindex(F)
REF["C20"] = ("C 20% (GCN retrained, S1)", "S1", w20.S1.to_numpy(float), "scores_C20")
REF["Cs5"] = ("C stored-map 5% (S1, fixed map)", "S1", w5.S1.to_numpy(float), "scores_Cs5")
REF["Cs20"] = ("C stored-map 20% (S1, fixed map)", "S1", w20.S1.to_numpy(float), "scores_Cs20")
def identity(key):
    title, col, ref, sd = REF[key]; fs = glob.glob(str(OUT / sd / "none_0__r0__*.csv"))
    if not fs: return
    d = pd.concat([pd.read_csv(f) for f in fs]).set_index("week")[col].reindex(F).to_numpy(float)
    print("identity", key, "n", int(np.isfinite(d).sum()), "max |none - stored|", np.nanmax(np.abs(d - ref)))
def run(key):
    title, col, ref, sd = REF[key]
    fs = glob.glob(str(OUT / sd / "*.csv"))
    if not fs: return None, None
    d = pd.concat([pd.read_csv(f) for f in fs])
    rows = [{"family": "unperturbed R=20 (reference)" if key == "B20" else "unperturbed stored series", "level": 0, "rep": 0, "n": int(np.isfinite(ref).sum()), "rho_raw": S.rho(ref, y), "rho_resid": S.rho(ref, resid(y, left, nrep)), "rho_with_base": 1.0}]
    for (fam, lv, rep), g in d.groupby(["family", "level", "rep"]):
        if fam == "window":
            k = lv; blocks = [F[i:i + k] for i in range(0, len(F), k) if i + k <= len(F)]
            s = g.set_index("week")[col].reindex([b[0] for b in blocks]).to_numpy(float)
            ix = [[F.index(w) for w in b] for b in blocks]; wgt = [nrep[i] for i in ix]
            gy = np.array([np.average(y[i], weights=w) for i, w in zip(ix, wgt)]); gl = np.array([np.average(left[i], weights=w) for i, w in zip(ix, wgt)]); gv = np.array([w.sum() for w in wgt])
            rb = np.array([np.nanmean(ref[i]) for i in ix])
        else:
            s = g.set_index("week")[col].reindex(F).to_numpy(float); gy, gl, gv = y, left, nrep; rb = ref
        m = ~np.isnan(s) & ~np.isnan(gy); mb = ~np.isnan(s) & ~np.isnan(rb)
        rows.append({"family": fam, "level": lv, "rep": rep, "n": int(m.sum()), "rho_raw": S.rho(s[m], gy[m]), "rho_resid": S.rho(s[m], resid(gy, gl, gv)[m]), "rho_with_base": S.rho(s[mb], rb[mb]) if mb.sum() > 5 else np.nan})
    R = pd.DataFrame(rows); R.to_csv(OUT / f"perturb_by_rep_{key}.csv", index=False)
    T = R[~R.family.str.startswith("unperturbed")].groupby(["family", "level"]).agg(n_reps=("rep", "count"), n_units=("n", "mean"), raw_mean=("rho_raw", "mean"), raw_min=("rho_raw", "min"), raw_max=("rho_raw", "max"),
        res_mean=("rho_resid", "mean"), res_min=("rho_resid", "min"), res_max=("rho_resid", "max"), base_corr_mean=("rho_with_base", "mean")).reset_index()
    none = T[T.family == "none"]
    if len(none):
        n0 = none.iloc[0]; T["d_raw_vs_none"] = T.raw_mean - n0.raw_mean; T["d_res_vs_none"] = T.res_mean - n0.res_mean
        T["raw_outside_none_range"] = ((T.raw_mean < n0.raw_min) | (T.raw_mean > n0.raw_max)) if n0.n_reps > 1 else np.nan
    T["d_raw_vs_ref"] = T.raw_mean - R.iloc[0].rho_raw
    T.to_csv(OUT / f"perturb_table_{key}.csv", index=False)
    r0 = R.iloc[0]
    groups = {"dropout": ["dropout"], "rewiring": ["rewire", "cluster"], "signs": ["signshuffle", "flipwithin"], "removal": ["tophubs", "topthreads"], "window": ["window"]}
    for nm, fams in groups.items():
        if not any((T.family == f).any() for f in fams): continue
        fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
        for a, (c, lab) in zip(ax, (("raw", "vote GT"), ("res", "vote GT, residual"))):
            for fam in fams:
                t = T[T.family == fam]
                if not len(t): continue
                a.errorbar(range(len(t)) if fam != "dropout" else t.level, t[f"{c}_mean"], yerr=[t[f"{c}_mean"] - t[f"{c}_min"], t[f"{c}_max"] - t[f"{c}_mean"]], marker="o", capsize=3, label=fam)
                if fam != "dropout": a.set_xticks(range(len(t))); a.set_xticklabels([f"{fam}\n{l}" if len(fams) > 1 else str(l) for l in t.level], fontsize=7)
            a.axhline(r0["rho_raw" if c == "raw" else "rho_resid"], color="k", ls="--", lw=1, label="unperturbed"); a.axhline(0, color="grey", lw=.5); a.set_title(f"{title}: {nm}, rho with {lab}", fontsize=8); a.set_ylabel("Spearman")
        ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(OUT / f"fig_{key}_{nm}.png", dpi=130); plt.close(fig)
    return R, T
for key in REF:
    if key != 'B20': identity(key)
    R, T = run(key)
    if R is not None: print(key); print(R.iloc[0].to_dict()); print(T.round(2).to_string(index=False))
