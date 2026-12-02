"""W6 analysis (post-freeze, exploratory). Reads P_A_windows.csv, P_B_windows.csv + weekly reference; writes tables + REPORT.md. Rules: RULES.md."""
import sys, json
from pathlib import Path
sys.path.insert(0, r"D:\analysis_v3\repo")
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from src.algorithms.eval import metrics as M
OUT = Path(r"D:\SNA_final\timescale")
GT = pd.read_csv(r"D:\analysis_v3\rq124_5pct\gt_cache\e298552ea126\gt_table.csv"); GT["partial"] = GT.partial.astype(str).str.lower().eq("true")
GT = GT[~GT.partial].sort_values("week").reset_index(drop=True)
weeks = list(GT.week)
sys.path.insert(0, r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis\scripts\final_overnight")
from w6_timescale import windows
_, wins = windows()
pa = pd.read_csv(OUT / "P_A_windows.csv"); pb = pd.read_csv(OUT / "P_B_windows.csv")
pb["size"] = pb["size"].astype(str); pa["size"] = pa["size"].astype(str)
# weekly reference (existing weekly runs)
w5 = pd.read_csv(r"D:\analysis_v3\rq3_5pct\results\E3_weekly_scores_wide.csv").set_index("week")["P_B[llm_cont]"]
w20 = pd.read_csv(r"D:\analysis_v3\rq3_20pct\results\E3_weekly_scores_wide.csv").set_index("week")["P_B[llm_cont]"]
wa = pd.read_csv(r"D:\analysis_v3\rq124_5pct\results\final\per_week_A_B_GT.csv").set_index("week")["P_A"]
nrep = pd.read_parquet(r"D:\analysis_v3\rq3_5pct\edges\replies.parquet", columns=["week"]).week.astype(str).value_counts()
series = {"vote": "gt2_vote_polarization", "gt1": "gt1_excess"}
def gt_win(col, d, weighted=False):
    out = {}
    for k, ws in d.items():
        g = GT.set_index("week").loc[ws, col]
        out[k] = np.average(g, weights=[nrep.get(w, 1) for w in ws]) if weighted else g.mean()
    return pd.Series(out)
rows = []; rep = ["# W6 REPORT (post-freeze, exploratory; sha e298552ea126; rules in RULES.md)\n"]
BLOCK = {"weekly": 4, "biweekly": 2, "monthly": 2}
def md(df, index=True):
    d = df.reset_index() if index else df
    c = [str(x) if str(x) != "index" else "" for x in d.columns]
    return chr(10).join(["| " + " | ".join(c) + " |", "|" + "---|" * len(c)] + ["| " + " | ".join("" if v != v else str(v) for v in r) + " |" for r in d.itertuples(index=False)])


def stat(x, y, block, label):
    ok = x.notna() & y.notna(); x, y = x[ok].reset_index(drop=True), y[ok].reset_index(drop=True)
    n = len(x)
    if n < 6: return dict(n=n, rho=np.nan)
    rho = spearmanr(x, y).correlation
    try:
        _, lo, hi, _ = M.block_boot(M.rho, [x.values, y.values], boot=5000, block=block, seed=0)
    except Exception: lo = hi = np.nan
    try: p = M.circ_p(x, y)
    except Exception: p = np.nan
    return dict(n=n, rho=rho, ci_lo=lo, ci_hi=hi, circ_p=p)
for kind in ("weekly", "biweekly", "monthly"):
    d = {w: [w] for w in weeks} if kind == "weekly" else wins[kind]
    for gname, col in series.items():
        g = gt_win(col, d)
        for score in ("P_A_5", "P_B_5", "P_B_20"):
            if kind == "weekly": s = {"P_A_5": wa, "P_B_5": w5, "P_B_20": w20}[score]
            elif score == "P_A_5": s = pa[(pa.kind == kind) & (pa.half == -1)].set_index("win").P_A
            else: s = pb[(pb.kind == kind) & (pb["size"] == score.split("_")[2]) & (pb.half == -1)].set_index("win").P_B
            s = s.reindex(list(d)) if kind != "weekly" else s.reindex(weeks)
            r = stat(s.reset_index(drop=True), g.reindex(list(d)).reset_index(drop=True) if kind != "weekly" else g.reset_index(drop=True), BLOCK[kind], score)
            rows.append(dict(kind=kind, gt=gname, score=score, **r))
res = pd.DataFrame(rows); res.to_csv(OUT / "levels_vs_GT.csv", index=False)
# split-half reliability for biweekly / monthly
rel = []
for kind in ("biweekly", "monthly"):
    for score, df, col, size in (("P_A_5", pa, "P_A", "5"), ("P_B_5", pb, "P_B", "5")):
        h = df[(df.kind == kind) & (df["size"] == size)]
        h0 = h[h.half == 0].set_index("win")[col]; h1 = h[h.half == 1].set_index("win")[col]
        j = pd.concat([h0, h1], axis=1, join="inner").dropna()
        if len(j) >= 6:
            r = spearmanr(j.iloc[:, 0], j.iloc[:, 1]).correlation; rel.append(dict(kind=kind, score=score, n=len(j), split_half_r=r, spearman_brown=2 * r / (1 + r)))
pd.DataFrame(rel).to_csv(OUT / "reliability.csv", index=False)
# forecasts: persistence vs GT_t + beta dA_t (+ beta2 dB_t), rolling origin
fc = []
for kind in ("biweekly", "monthly"):
    d = wins[kind]; ks = list(d); g = gt_win("gt2_vote_polarization", d).reindex(ks).values
    A = pa[(pa.kind == kind) & (pa.half == -1)].set_index("win").P_A.reindex(ks).values
    B = pb[(pb.kind == kind) & (pb["size"] == "20") & (pb.half == -1)].set_index("win").P_B.reindex(ks).values
    minn = 8 if kind == "biweekly" else 6
    errs = {"persist": [], "A": [], "A+B": []}
    for t in range(minn, len(g) - 1):
        dg = np.diff(g[: t + 1]); dA = np.diff(A[: t + 1]); dB = np.diff(B[: t + 1])
        # predict dg_{t+1} from the previous change (dg_t) via beta on dA_t, dB_t, fitted on past pairs (t' < t)
        y = dg[1:]; xa = dA[:-1]; xb = dB[:-1]
        def fit(X):
            try: return np.linalg.lstsq(np.c_[np.ones(len(y)), X], y, rcond=None)[0]
            except Exception: return None
        actual = g[t + 1] - g[t]
        errs["persist"].append(abs(actual))
        bA = fit(xa[:, None]); errs["A"].append(abs(actual - (bA[0] + bA[1] * dA[-1])) if bA is not None else np.nan)
        bAB = fit(np.c_[xa, xb]); errs["A+B"].append(abs(actual - (bAB[0] + bAB[1] * dA[-1] + bAB[2] * dB[-1])) if bAB is not None else np.nan)
    n = len(errs["persist"])
    for m in ("A", "A+B"):
        fc.append(dict(kind=kind, model=m, n_origins=n, mae_persist=np.nanmean(errs["persist"]) if n else np.nan, mae_model=np.nanmean(errs[m]) if n else np.nan,
                       ratio=np.nanmean(errs[m]) / np.nanmean(errs["persist"]) if n else np.nan, DM_HLN="not estimable (n<10)" if n < 10 else "computed in RQ IV code only; n small"))
pd.DataFrame(fc).to_csv(OUT / "forecast.csv", index=False)
rep.append("## Levels vs ground truth (Spearman, block bootstrap 95% CI, circular-shift p)\n\n" + md(res.round(3), False) + "\n")
rep.append("\n## Split-half reliability (threads split by hash parity)\n\n" + (md(pd.DataFrame(rel).round(3), False) if rel else "not estimable") + "\n")
rep.append("\n## One-step forecasts vs persistence (descriptive; n origins small)\n\n" + md(pd.DataFrame(fc).round(3), False) + "\n")
(OUT / "REPORT.md").write_text("".join(rep), encoding="utf-8"); print("".join(rep)[:3000])
