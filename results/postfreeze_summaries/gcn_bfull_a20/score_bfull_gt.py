"""GT correlation of the GCN 'B full + A 20%' series (28 B-full weeks). POST-FREEZE, EXPLORATORY. No tuning; every cell reported.
Same statistics as gt_layout/final_all20/code/score_layout_final.py (S.rho, S.block_boot block 4, 5000 draws, seed 0; PC.pspear/PC.boot residual on left share + log volume),
GTs: vote polarization (primary), dictionary abs, GT1 canonical, GT1 trim1. Series are restricted to the 28 weeks (non-contiguous: block bootstrap runs over the 28 ordered weeks, caveat).
Also the paired 20% C2 signed S1 (same 28 weeks, from final_all20/weekly_scores_all.csv) and the delta (B-full minus 20%) with the layout's delta CI and circular p.
usage: analysis_v3 venv python -I score_bfull_gt.py"""
import os, sys
for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[v] = "1"
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(r"C:/Users/admin/Desktop/SNA/Polarization-Network-Analysis"); sys.path.insert(0, str(ROOT / "results/sentiment_B_e298552ea126/code"))
import eval_sb as E
S, S2, PC, sb = E.S, E.S2, E.PC, E.sb
OUT = Path(r"D:/SNA_final/gcn_bfull_a20"); NB, BLOCK = 5000, 4
X = pd.read_csv(OUT / "extra_gcn_bfull_a20.csv", dtype={"week": str}).set_index("week"); W = list(X.index)
F = sb.weeks_full(); assert set(W) <= set(F)
G = E.gt().reindex(W); trim = pd.read_csv(r"D:/SNA_final/gt_layout/gt1_trim.csv", dtype={"week": str}).set_index("week"); G["gt1_trim1"] = trim.gt1_trimmed.reindex(W)
ctl = pd.read_csv(sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str}); ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(W)
Z = np.c_[ctl.left_share.to_numpy(float), np.log(ctl.n_replies.to_numpy(float))]
A = pd.read_csv(ROOT / "results/postfreeze_summaries/gt_layout/final_all20/weekly_scores_all.csv", dtype={"week": str}).set_index("week")
c2 = ["C2 signed S1 20%"]; print("paired 20% column(s):", c2)
SC = {k: X[k] for k in X.columns}
SC["20% C2 signed S1 (same 28 weeks)"] = A[c2[0]].reindex(W)
GTS = [("gt2_vote_polarization", "PRIMARY vote"), ("gt2_dict_abs_excess", "dict abs"), ("gt1_excess", "GT1 canonical"), ("gt1_trim1", "GT1 trim1")]
ci = lambda x, y: S.block_boot(lambda u, v: S.rho(u, v), [x, y], NB, BLOCK, 0)
rows = []
for nm, s in SC.items():
    x = s.to_numpy(float)
    for g, gl in GTS:
        y = G[g].to_numpy(float); r, lo, hi = ci(x, y); p = PC.pspear(x, y, Z); plo, phi = PC.boot(x, y, Z)
        row = dict(series=nm, gt=g, weeks=int(np.isfinite(x).sum()), rho=r, ci_lo=lo, ci_hi=hi, residual_rho=p, res_lo=plo, res_hi=phi)
        if nm == "C2 signed S1 B-full+A20":
            ref = SC["20% C2 signed S1 (same 28 weeks)"].to_numpy(float)
            d = S.block_boot(lambda a, b, z: S.rho(a, z) - S.rho(b, z), [x, ref, y], NB, BLOCK, 0)
            row |= dict(delta_vs_20pct=d[0], delta_lo=d[1], delta_hi=d[2], p_circ=S2.circ_p_delta_two_sided(x, ref, y)[0])
        rows.append(row)
R = pd.DataFrame(rows).assign(tag="post-freeze, exploratory; 28 non-contiguous B-full weeks"); R.to_csv(OUT / "gt_corr_bfull_a20.csv", index=False)
pd.DataFrame({"week": W}).to_csv(OUT / "weeks_bfull_28.csv", index=False)
print(R.round(3).to_string(index=False)); print("weeks:", ",".join(W))
