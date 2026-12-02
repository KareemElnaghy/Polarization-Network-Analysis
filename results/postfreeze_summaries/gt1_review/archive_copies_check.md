# Archived copies of ground_truth_weekly.csv

The canonical `results/ground_truth/ground_truth_weekly.csv` does not exist (the folder `results/ground_truth/` is missing).

| copy | sha256 | rows (incl. header) | columns |
|---|---|---|---|
| archive/presentation_context/results/ground_truth/ground_truth_weekly.csv | 10ae19864514552e40d1caae5d2a2a6e92f999ab8831172cce376ad3944133f2 | 54 | 64 |
| archive/exports/analysis_inputs/ground_truth_weekly.csv | 10ae19864514552e40d1caae5d2a2a6e92f999ab8831172cce376ad3944133f2 | 54 | 64 |
| archive/results_ignored/ground_truth/ground_truth_weekly.csv | 10ae19864514552e40d1caae5d2a2a6e92f999ab8831172cce376ad3944133f2 | 54 | 64 |
| archive/results_ignored/ground_truth/before_transfer/ground_truth_weekly.csv | 1ca271364b90c895be98a046305f01bb54fac969fa545c076e1260f3b1bb71ec | 54 | 20 |

## Differences

- The first three are **byte-identical** (same sha256).
- `before_transfer` is the summary from before the GT2 transfer design. Same 53 weeks (2015-12-28 to 2016-12-26), same order.
  - **GT1 columns identical:** `gt1_excess`, `gt1_excess_0.01`, `gt1_excess_0.05`, `gt1_excess_0.2`, `n_dem`, `n_rep` match exactly (max abs difference 0).
  - Its `gt2_pi` (+ `_0.01/_0.05/_0.2`) is the old volume-weighted leave-out GT2; it equals `gt2_pi_volume_weighted` in the later copies exactly. The later copies add the transfer-design GT2 (`gt2`, `gt2_excess`, `gt2_alt_auc*`, ...) that `before_transfer` lacks.
- Conclusion: for GT1 it does not matter which copy is used. This review uses `archive/presentation_context/results/ground_truth/ground_truth_weekly.csv`, the same copy the events check used (`results/event_check/fix_info.json: gt1_used`).
- Cross-check: the archived per-week work file `archive/runs/gt1_dissimilarity/work/2016-06-27.json` (shared / main / full) has excess 0.14656736426610076, equal to `gt1_excess` in all four copies.
