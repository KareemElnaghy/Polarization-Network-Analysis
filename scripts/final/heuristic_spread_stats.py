"""Statistics for scripts/final/heuristic_spread.py (EXPLORATORY diagnostic; D-E6a deviation-labelled; SPEC_ANALYSES A8.6).
Per week: spread of the best-of-10 F_obs over seeds, expressed (a) relative to F_obs and (b) in P_B units, P_B = 1 - F_obs / F_null_mean with the logged
F_null_mean of the ladder run held fixed (so only the F_obs seed varies). Compared with the between-week sd of P_B (the signal) and the null's own spread.
Then the weekly series is rebuilt for each seed and correlated with GT, to see whether the H1 numbers move: rho range over seeds, and the seed-to-seed
agreement of the weekly series. Seed 0 is the logged run (parity: must equal F_obs in runs/final_ladder/d1/B).
usage: python scripts/final/heuristic_spread_stats.py [--dir results/llm/final/ladder/heuristic_spread]"""
import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, ".")
from src.algorithms.eval import metrics as M

LABEL = "deviation: encoder failed G-ENC check 1 (D-E6a)"
ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="results/llm/final/ladder/heuristic_spread")
a = ap.parse_args()
d = Path(a.dir)
S = pd.read_csv(d / "spread_by_week.csv")
L = pd.concat(pd.read_csv(f) for f in glob.glob("runs/final_ladder/d1/B/*.csv")).set_index("week")
GT = pd.read_csv("results/ground_truth/ground_truth_weekly.csv").set_index("week_start")
GT.index = GT.index.astype(str)
weeks = sorted(L.index)
F = S.pivot(index="week", columns="seed", values="F_obs").reindex(weeks)
res = {"label": LABEL, "n_weeks": int(F.notna().all(axis=1).sum()), "seeds": [int(s) for s in F.columns]}

# parity: seed 0 reproduces the logged F_obs
par = (F[0] - L.F_obs.reindex(weeks)).abs() / L.F_obs.reindex(weeks)
res["parity_seed0_max_rel_diff"] = float(par.max())

Fm, Fs = F.mean(axis=1), F.std(axis=1, ddof=1)
rel_sd = Fs / Fm
rng_rel = (F.max(axis=1) - F.min(axis=1)) / Fm
Fn = L.F_null_mean.reindex(weeks)
pb_sd = Fs / Fn  # sd of P_B induced by the F_obs seed alone
res["F_obs_relative_sd"] = {"mean": float(rel_sd.mean()), "median": float(rel_sd.median()), "max": float(rel_sd.max()), "min": float(rel_sd.min())}
res["F_obs_relative_range_max_minus_min"] = {"mean": float(rng_rel.mean()), "max": float(rng_rel.max())}
res["P_B_sd_from_seed"] = {"mean": float(pb_sd.mean()), "median": float(pb_sd.median()), "max": float(pb_sd.max())}
res["P_B_between_week_sd_seed0"] = float((1 - F[0] / Fn).std(ddof=1))
res["null_relative_sd_logged"] = float((L.F_null_sd / L.F_null_mean).reindex(weeks).mean())
res["P_B_mean_seed_to_seed_range_of_weekly_mean"] = [float((1 - F[s] / Fn).mean()) for s in F.columns][:3]

# does the logged (seed 0) F_obs sit above what other seeds find? (a sign the heuristic is not converged)
best = F.min(axis=1)
res["seed0_minus_best_of_all_seeds_relative"] = {"mean": float(((F[0] - best) / F[0]).mean()), "max": float(((F[0] - best) / F[0]).max())}
res["mean_best_seed_gain_vs_mean_seed"] = float(((Fm - best) / Fm).mean())

# weekly series per seed and its correlation with GT
rows, series = [], {}
for s in F.columns:
    pb = (1 - F[s] / Fn)
    series[s] = pb
    r = {"seed": int(s), "mean_P_B": float(pb.mean())}
    for t in ("gt1_excess", "gt2"):
        m = pb.notna() & GT[t].reindex(weeks).notna()
        r[f"rho_{t}"] = float(M.rho(pb[m], GT[t].reindex(weeks)[m]))
    rows.append(r)
R = pd.DataFrame(rows)
R.to_csv(d / "rho_by_seed.csv", index=False)
res["rho_by_seed"] = {t: {"seed0": float(R.loc[R.seed == 0, f"rho_{t}"].iloc[0]), "min": float(R[f"rho_{t}"].min()), "max": float(R[f"rho_{t}"].max()),
                          "sd": float(R[f"rho_{t}"].std(ddof=1))} for t in ("gt1_excess", "gt2")}
Sm = pd.DataFrame(series)
cc = Sm.corr(method="spearman").to_numpy()
iu = np.triu_indices_from(cc, 1)
res["seed_to_seed_weekly_series_spearman"] = {"mean": float(cc[iu].mean()), "min": float(cc[iu].min())}
# split-half style: seed-averaged series vs a single seed
res["weekly_series_sd_over_seeds_vs_between_week"] = {"mean_within_week_sd": float(Sm.std(axis=1, ddof=1).mean()), "between_week_sd": float(Sm[0].std(ddof=1))}
(d / "spread_summary.json").write_text(json.dumps(res, indent=1))
pd.DataFrame({"F_mean": Fm, "F_sd": Fs, "rel_sd": rel_sd, "P_B_sd": pb_sd, "n_nodes_giant": L.n_nodes_giant.reindex(weeks)}).to_csv(d / "spread_by_week_summary.csv")
print(json.dumps(res, indent=1))
print(R.round(3).to_string(index=False))
