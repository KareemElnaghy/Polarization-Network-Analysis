"""Monthly 20% P_A (post-freeze, exploratory). chowdhury.weekly unchanged on the A 20% edge table (exported by export_a_edges_20.py, snapshot pipelineA_20pct_partial_20261203_173503) with week := month.
Also: weekly identity check (weekly P_A 20% vs weekly vote GT, expected rho ~ +0.50 as in the sentiment SUMMARY), monthly point, split halves (threads, rq3 split rng, 5 seeds)."""
import json, os, sys
for k in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ[k] = "1"
sys.path.insert(0, r"D:\analysis_v3\repo"); sys.path.insert(0, r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis")
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from rq3 import core as Cr
from src.algorithms.pipeline_a import chowdhury as C
OUT = r"D:\SNA_final\timescale\monthly20"
MON = json.load(open(r"D:\SNA_final\timescale\monthly_windows.json"))
e = pd.read_parquet(r"C:\Users\admin\sna_final_scratch\A_edges_20pct.parquet"); e["week"] = e.week.astype(str)
wk = C.weekly(e).set_index("week")
gt = pd.read_csv(r"D:\analysis_v3\rq124_5pct\gt_cache\e298552ea126\gt_table.csv"); gt = gt[~gt.partial.astype(str).str.lower().eq("true")].set_index("week")
j = pd.concat([wk.P_A, gt.gt2_vote_polarization], axis=1, join="inner").dropna()
ident = dict(n_weeks=len(j), rho_weekly_P_A20_vs_vote_GT=float(spearmanr(j.iloc[:, 0], j.iloc[:, 1])[0]), expected="about +0.50 (sentiment SUMMARY P_A 20%, A20 weeks)")
print("identity", ident); json.dump(ident, open(OUT + r"\PA_identity_check.json", "w"))
m = {w: k for k, ws in MON.items() for w in ws}; e = e[e.week.isin(m)].copy(); e["month"] = e.week.map(m)
rows = []
for k, ws in MON.items():
    d = e[e.month == k]; have = sorted(d.week.unique())
    r = C.weekly(d.assign(week=k)).iloc[0]
    rows.append(dict(arm="A", month=k, stage="point", seed=None, half=-1, P=r.P_A, n_scored=int(r.n_scored), n_conv=int(r.n_conversations), n_weeks=len(have)))
    th = np.sort(d.link_id.unique())
    for seed in range(5):
        h1 = set(np.random.default_rng(Cr.stable_seed("split", k, seed)).permutation(th)[: len(th) // 2])
        for half, dd in ((0, d[d.link_id.isin(h1)]), (1, d[~d.link_id.isin(h1)])):
            r = C.weekly(dd.assign(week=k)).iloc[0]
            rows.append(dict(arm="A", month=k, stage="split", seed=seed, half=half, P=r.P_A, n_scored=int(r.n_scored), n_conv=int(r.n_conversations), n_weeks=len(have)))
pd.DataFrame(rows).to_csv(OUT + r"\A_monthly20_scores.csv", index=False); print(pd.DataFrame(rows).query("stage=='point'").round(4).to_string())
