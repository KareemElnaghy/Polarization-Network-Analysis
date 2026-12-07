# FINAL RESULTS: everything since Fri 4 Dec 00:27
Generated 7 Dec 2026. Ground truth: frozen package sha256 `e298552ea126...`. **All of it was produced after the pre-registration freeze, so none is confirmatory.**
Status column meaning: **pre-specified (post-freeze)** = settings and tests written in a RULES file before the thing was scored; **exploratory** = added or defined after other results were seen, or underpowered by design. Spearman rho; 95% CIs from moving-block bootstrap over weeks (block 4; monthly block 2).

## 1. GCN 20% weekly (Pipeline C v2)
**Chosen config** (successive halving on held-out side AUC only, no ground truth): hidden 32, 2 layers, dropout 0.3, soft weights, label trick on; round-2 AUC .692.
Source: `W3b_gcn_c_v2/RULES.md, gt_eval_20pct/{chosen.json, auc_round1.csv, round2_cells.json}`. **Pre-specified (post-freeze)**

| variant | held-out AUC, A side [CI] | signed minus variant [CI] | AUC vs silver, users with no A side [CI] |
|---|---|---|---|
| C_signed (primary) | 0.700 [0.672, 0.720] | - | 0.595 [0.579, 0.608] |
| C_mlp, same config (no graph) | 0.561 [0.543, 0.578] | +0.139 [+0.118, +0.155] | 0.523 [0.516, 0.529] |
| C_mlp, own best | 0.562 [0.544, 0.579] | +0.138 [+0.118, +0.154] | 0.524 [0.517, 0.530] |
| C_unsigned | 0.656 [0.625, 0.678] | +0.044 [+0.039, +0.050] | 0.576 [0.561, 0.587] |
| C_shuffled | 0.633 [0.601, 0.655] | +0.067 [+0.061, +0.076] | 0.569 [0.552, 0.581] |
| C_leaky | 0.685 [0.663, 0.701] | +0.015 [+0.004, +0.024] | 0.571 [0.560, 0.580] |
| C_silver | silver target 0.615 [0.599, 0.629] | - | - |
| **Sensitivity: fixed 5% config** (h16, 2 layers, d 0.3, soft, label trick) | 0.698 [0.669, 0.718] | - | 0.594 [0.577, 0.607] |

Source: `gt_eval_20pct/auc_variants_20pct.csv; sensitivity row: final_inputs/auc_extra.csv`. **Pre-specified (post-freeze). The sensitivity row was pre-specified on 4 Dec but only run on 7 Dec, after the GT results were known.**

**Ground-truth evaluation**
| series | weeks | rho vote GT [95% CI] | residual (left share + volume) | first differences | minus A 5% [CI], circular-shift p | reliability |
|---|---|---|---|---|---|---|
| signed S1 (primary) | 51 | +0.59 [+0.29, +0.73] | +0.19 [-0.33, +0.43] | +0.18 [-0.11, +0.46] | +0.09 [-0.05, +0.29], p 0.29 | 0.96 |
| no graph | 51 | +0.57 [+0.27, +0.71] | +0.15 [-0.33, +0.37] | +0.17 [-0.14, +0.44] | +0.07 [-0.06, +0.24], p 0.47 | 0.94 |
| unsigned | 51 | +0.56 [+0.26, +0.70] | +0.11 [-0.39, +0.34] | +0.15 [-0.14, +0.43] | +0.06 [-0.07, +0.23], p 0.53 | 0.95 |
| shuffled signs | 51 | +0.56 [+0.25, +0.70] | +0.11 [-0.38, +0.35] | +0.16 [-0.15, +0.43] | +0.06 [-0.07, +0.23], p 0.49 | 0.95 |
| leaky | 51 | +0.60 [+0.31, +0.74] | +0.21 [-0.30, +0.46] | +0.26 [-0.05, +0.51] | +0.10 [-0.04, +0.32], p 0.35 | 0.95 |
| silver-trained | 51 | +0.51 [+0.23, +0.69] | +0.17 [-0.22, +0.44] | +0.24 [-0.08, +0.51] | +0.01 [-0.18, +0.30], p 0.94 | 0.97 |
| signed, predicted sides | 51 | +0.55 [+0.27, +0.70] | +0.12 [-0.32, +0.38] | +0.19 [-0.07, +0.47] | +0.05 [-0.08, +0.26], p 0.57 | 0.99 |
| signed S1b | 51 | +0.59 [+0.30, +0.74] | +0.19 [-0.30, +0.42] | +0.21 [-0.11, +0.49] | +0.09 [-0.03, +0.28], p 0.31 | 0.97 |
| signed S2 | 51 | +0.47 [+0.11, +0.66] | -0.04 [-0.48, +0.26] | +0.08 [-0.19, +0.36] | -0.03 [-0.19, +0.13], p 0.84 | - |
| signed S3 | 51 | +0.50 [+0.15, +0.70] | -0.22 [-0.48, +0.08] | -0.04 [-0.25, +0.27] | +0.00 [-0.07, +0.11], p 1.00 | 0.97 |
| A 20% (comparison) | 51 | +0.50 [+0.17, +0.70] | -0.22 [-0.51, +0.13] | -0.02 [-0.23, +0.25] | +0.00 [-0.09, +0.14], p 0.96 | - |
| B LLM 20% (comparison) | 51 | +0.32 [-0.04, +0.51] | +0.24 [-0.22, +0.46] | +0.04 [-0.27, +0.28] | -0.18 [-0.51, +0.14], p 0.57 | 0.18 |

Source: `gt_layout/final_all20/scores_by_gt.csv`. **Exploratory (20% GCN series are in the exploratory event family)**

**Reliability method: confirmed.** The .93 for signed S1 is the refit-per-half method (side map retrained on each half, 5 folds x 1 model seed per half, 5 split seeds). The reliability column above (e.g. .96) is the older version without refit and is overstated; quote the table below.
| variant | score | split-half reliability (refit) | seeds |
|---|---|---|---|
| signed | S1 | 0.927 | 5 |
| signed | S1b | 0.937 | 5 |
| signed | S3 | 0.968 | 5 |
| nograph | S1 | 0.921 | 5 |
| nograph | S1b | 0.934 | 5 |
| nograph | S3 | 0.965 | 5 |

Source: `gt_eval_20pct/reliability_refit_20pct.csv`. **Pre-specified (post-freeze)**

**Four targets** (T0 raw; T1 residual, rank version; T2 fixed panel of users active in >= 26 weeks; T3 post-stratified to the year-average side mix). T2/T3 also change the replies the score is computed on.
| variant (S1) | T0 raw | T1 residual | T2 fixed panel | T3 post-stratified |
|---|---|---|---|---|
| signed | +0.59 [+0.29, +0.73] | +0.15 [-0.17, +0.45] | +0.20 [-0.10, +0.39] | +0.67 [+0.35, +0.78] |
| no graph | +0.57 [+0.27, +0.71] | +0.14 [-0.19, +0.42] | +0.15 [-0.16, +0.35] | +0.65 [+0.35, +0.77] |
| unsigned | +0.56 [+0.26, +0.70] | +0.11 [-0.20, +0.41] | +0.16 [-0.15, +0.36] | +0.65 [+0.34, +0.76] |
| shuffled signs | +0.56 [+0.25, +0.70] | +0.11 [-0.20, +0.41] | +0.16 [-0.15, +0.36] | +0.65 [+0.34, +0.77] |
| leaky | +0.60 [+0.31, +0.74] | +0.17 [-0.14, +0.45] | +0.19 [-0.12, +0.39] | +0.66 [+0.35, +0.78] |

Source: `final_inputs/var_*/ + final_inputs/targets_all.csv (spec-curve targets)`. **Signed row = pre-specified spec-curve baseline; other variants computed 7 Dec for this report (exploratory)**

**Events**
| series | BH family | test (tier-1 events) | effect | direction | p | BH q |
|---|---|---|---|---|---|---|
| signed S1 (primary) | exploratory BH family (own BH) | 1_mean_diff | +0.007 | up | 0.551 | 0.793 |
| signed S1 (primary) | exploratory BH family (own BH) | 2_jump_t | +0.003 | up | 0.593 | 0.814 |
| signed S1 (primary) | exploratory BH family (own BH) | 3_jump_t+1 | +0.007 | up | 0.306 | 0.669 |
| no graph | exploratory BH family (own BH) | 1_mean_diff | +0.006 | up | 0.467 | 0.754 |
| no graph | exploratory BH family (own BH) | 2_jump_t | +0.003 | up | 0.418 | 0.727 |
| no graph | exploratory BH family (own BH) | 3_jump_t+1 | +0.006 | up | 0.188 | 0.616 |
| A 20% | main BH family | 1_mean_diff | -0.114 | down | 0.540 | 0.974 |
| A 20% | main BH family | 2_jump_t | +0.049 | up | 0.937 | 0.974 |
| A 20% | main BH family | 3_jump_t+1 | +0.203 | up | 0.018 | 0.268 |

Source: `gt_layout/final_all20/events.csv`. **Exploratory for the GCN series (own BH family)**

## 2. Monthly 20% (n = 12 months: suggestive only)
| GCN variant | held-out AUC [CI] | signed minus variant [CI] |
|---|---|---|
| C_signed | 0.745 [0.719, 0.765] | - |
| C_unsigned | 0.705 [0.678, 0.725] | +0.040 [+0.034, +0.045] |
| C_shuffled | 0.686 [0.654, 0.709] | +0.059 [+0.053, +0.066] |
| C_mlp | 0.578 [0.558, 0.597] | +0.167 [+0.150, +0.184] |

Source: `W3b_gcn_c_v2/monthly_20pct/auc_monthly_20pct.csv`. **Exploratory**

| pipeline (monthly, 20%) | rho vote GT [CI] | rho residual [CI] | split-half reliability |
|---|---|---|---|
| A | +0.48 [-0.41, +0.86] | +0.09 [-0.67, +0.76] | 0.989 (5 seeds) |
| B_a3 | +0.46 [-0.51, +0.92] | +0.35 [-0.45, +0.87] | 0.812 (5 seeds) |
| B_llm | +0.75 [+0.05, +0.93] | +0.55 [+0.00, +0.84] | 0.786 (5 seeds) |
| B_rob | +0.08 [-0.48, +0.47] | +0.27 [-0.39, +0.63] | 0.541 (5 seeds) |
| B_rob_hard | +0.18 [-0.52, +0.60] | +0.25 [-0.52, +0.73] | not run |
| B_vader | +0.34 [-0.52, +0.76] | +0.34 [-0.39, +0.86] | 0.569 (5 seeds) |
| B_vader3 | -0.35 [-0.78, +0.46] | -0.14 [-0.71, +0.60] | not run |
| GCN C_mlp | +0.59 [-0.41, +0.89] | +0.29 [-0.63, +0.70] | 0.956 (5 seeds, refit) |
| GCN C_shuffled | +0.57 [-0.41, +0.87] | +0.24 [-0.63, +0.68] | 0.952 (5 seeds, refit) |
| GCN C_signed | +0.57 [-0.41, +0.87] | +0.24 [-0.63, +0.68] | 0.958 (5 seeds, refit) |
| GCN C_unsigned | +0.57 [-0.41, +0.87] | +0.24 [-0.63, +0.68] | 0.952 (5 seeds, refit) |

Source: `monthly20/{monthly20_rho, monthly20_reliability, gcn_halves/...}.csv; D:/SNA_final/speccurve/monthly_gcn_rho.csv`. **Exploratory. Only B-LLM's CI excludes 0 (lower bound about 0; no multiplicity correction). Series and GT both trend over the year.**

## 3. B full + A 20% (28 early-stopped, non-random weeks)
**Join:** all 1,568,509 A 20% reply comments are in B full (100%, 28 weeks); GT comment match 99.996% with identical source and target; B labels (two stores) cover 96.4% of full-week replies. Users: 44.5% of user-weeks have an A1 label, 21.4% a usable A2 side.
Source: `gcn_bfull_a20/{join_by_week, bfull_union_coverage, join_gt_bfull}.csv (figures from the join check report)`. **Descriptive**

| model | weeks | AUC, users WITH an A side [CI] | AUC vs silver, users WITHOUT [CI] | user-weeks with / without |
|---|---|---|---|---|
| B full + A20 signed | 28 | 0.714 [0.660, 0.748] | 0.624 [0.585, 0.658] | 168,494 / 137,620 |
| B full + A20 no-graph C_mlp__h64_l2_d0.3_na | 28 | 0.563 [0.534, 0.585] | 0.533 [0.521, 0.544] | 168,494 / 137,620 |
| 20pct signed on the 28 B-full weeks | 28 | 0.702 [0.664, 0.727] | 0.593 [0.569, 0.610] | 167,988 / 44,649 |

Source: `final_inputs/auc_extra.csv`. **Exploratory. AUC is weighted by labelled users per week (a plain weekly mean gives slightly lower values, e.g. .693). 'With/without A text' is read as with/without an A side label; the without group can only be scored against silver (partisan-subreddit) sides.**

| series | weeks | rho vote GT [95% CI] | residual (left share + volume) | first differences | minus A 5% [CI], circular-shift p | reliability |
|---|---|---|---|---|---|---|
| signed S1 | 28 | +0.56 [+0.11, +0.75] | +0.06 [-0.38, +0.32] | +0.07 [-0.52, +0.32] | +0.02 [-0.10, +0.21], p 0.82 | - |
| no graph S1 | 28 | +0.50 [+0.01, +0.71] | -0.06 [-0.45, +0.21] | -0.04 [-0.65, +0.28] | -0.04 [-0.20, +0.18], p 0.68 | - |
| signed, predicted sides | 28 | +0.59 [+0.18, +0.78] | +0.17 [-0.24, +0.41] | +0.06 [-0.50, +0.37] | +0.06 [-0.05, +0.28], p 0.64 | - |

**Split-half reliability, side map refit per half:**
| variant | score | reliability (Spearman-Brown) | seeds |
|---|---|---|---|
| signed | S1 | 0.944 | 5 |
| signed | S1b | 0.960 | 5 |
| signed | S3 | 0.956 | 5 |
| nograph | S1 | 0.924 | 5 |
| nograph | S1b | 0.939 | 5 |
| nograph | S3 | 0.952 | 5 |

Source: `gt_layout/final_all20/scores_by_gt.csv; gcn_bfull_a20/reliability_refit_bfull_a20.csv`. **Exploratory. The reliability column in the GT table is not the refit one. The B-full GT script ran once before its rules addendum. No-graph halves use hidden 32; the scored no-graph series uses hidden 64.**

## 4. GCN A3 arm and A3-signed B (20%)
| model | AUC, A side [CI] | AUC vs silver, no A side [CI] |
|---|---|---|
| GCN, A3 edge signs | 0.689 [0.661, 0.709] | 0.588 [0.572, 0.600] |
| GCN, B edge signs (main) | 0.700 [0.672, 0.720] | 0.595 [0.579, 0.608] |

| series | weeks | rho vote GT [95% CI] | residual (left share + volume) | first differences | minus A 5% [CI], circular-shift p | reliability |
|---|---|---|---|---|---|---|
| GCN A3 arm S1 | 51 | +0.50 [+0.12, +0.72] | -0.04 [-0.46, +0.36] | +0.10 [-0.19, +0.38] | +0.00 [-0.25, +0.28], p 0.98 | 0.93 |
| GCN A3 arm S1b | 51 | +0.59 [+0.30, +0.73] | +0.20 [-0.27, +0.42] | +0.27 [-0.02, +0.51] | +0.09 [-0.05, +0.29], p 0.27 | 0.96 |
| GCN A3 arm S3 | 51 | +0.50 [+0.15, +0.70] | -0.23 [-0.49, +0.07] | -0.05 [-0.27, +0.27] | +0.00 [-0.08, +0.12], p 0.94 | 0.98 |
| B with A3 signs 20% | 51 | +0.11 [-0.22, +0.36] | -0.00 [-0.43, +0.31] | -0.08 [-0.33, +0.18] | -0.38 [-0.75, +0.05], p 0.27 | 0.17 |
| B with A3 signs 5% (primary A3 series) | 51 | +0.21 [-0.17, +0.49] | +0.18 [-0.15, +0.50] | +0.22 [-0.07, +0.53] | -0.29 [-0.63, +0.11], p 0.63 | 0.07 |

**Split-half reliability, side map refit per half:**
| variant | score | reliability (Spearman-Brown) | seeds |
|---|---|---|---|
| a3signed | S1 | 0.846 | 5 |
| a3signed | S1b | 0.924 | 5 |
| a3signed | S3 | 0.969 | 5 |

B with A3 signs 20%: split-half reliability .165 (3 seeds; typed from RUNNING_SUMMARY, source `D:/SNA_final/a3signs/`).

| series | BH family | test (tier-1 events) | effect | direction | p | BH q |
|---|---|---|---|---|---|---|
| GCN A3 arm S1 | exploratory BH family (own BH) | 1_mean_diff | +0.000 | up | 0.958 | 0.977 |
| GCN A3 arm S1 | exploratory BH family (own BH) | 2_jump_t | -0.002 | down | 0.314 | 0.672 |
| GCN A3 arm S1 | exploratory BH family (own BH) | 3_jump_t+1 | -0.002 | down | 0.173 | 0.585 |
| GCN A3 arm S1b | exploratory BH family (own BH) | 1_mean_diff | +0.012 | up | 0.358 | 0.677 |
| GCN A3 arm S1b | exploratory BH family (own BH) | 2_jump_t | +0.008 | up | 0.042 | 0.297 |
| GCN A3 arm S1b | exploratory BH family (own BH) | 3_jump_t+1 | +0.012 | up | 0.041 | 0.297 |
| GCN A3 arm S3 | exploratory BH family (own BH) | 1_mean_diff | -0.007 | down | 0.944 | 0.971 |
| GCN A3 arm S3 | exploratory BH family (own BH) | 2_jump_t | +0.053 | up | 0.231 | 0.634 |
| GCN A3 arm S3 | exploratory BH family (own BH) | 3_jump_t+1 | +0.128 | up | 0.003 | 0.067 |
| B with A3 signs 20% | exploratory BH family (own BH) | 1_mean_diff | +0.002 | up | 0.683 | 0.878 |
| B with A3 signs 20% | exploratory BH family (own BH) | 2_jump_t | +0.000 | up | 0.972 | 0.982 |
| B with A3 signs 20% | exploratory BH family (own BH) | 3_jump_t+1 | -0.004 | down | 0.236 | 0.634 |
| B with A3 signs 5% (primary A3 series) | main BH family | 1_mean_diff | +0.001 | up | 0.925 | 0.974 |
| B with A3 signs 5% (primary A3 series) | main BH family | 2_jump_t | -0.001 | down | 0.698 | 0.974 |
| B with A3 signs 5% (primary A3 series) | main BH family | 3_jump_t+1 | -0.009 | down | 0.029 | 0.328 |

Source: `final_inputs/auc_extra.csv; gt_layout/final_all20/{scores_by_gt, events}.csv; gcn_a3arm/reliability_refit_a3arm_20pct.csv`. **Exploratory, except B A3 signs 5%, which was pre-declared as a main-event-family member. A3 shares model error with the A labels. The reliability column in the GT table (GCN rows) is without refit and overstated; use the refit table.**

## 5. RQ III at 20%: which reply signs (Pipeline B)
| signs | weeks | rho vote GT | residual | first differences | reliability | LLM binary minus this [CI] |
|---|---|---|---|---|---|---|
| LLM binary signs | 51 | +0.30 [+0.01, +0.49] | +0.27 [-0.14, +0.49] | +0.01 [-0.26, +0.26] | 0.1 | - |
| LLM soft (P_B) | 51 | +0.32 [-0.04, +0.51] | +0.24 [-0.22, +0.46] | +0.04 [-0.27, +0.28] | 0.18 | -0.02 [-0.22, +0.24] |
| A3 signs (soft) | 51 | +0.11 [-0.22, +0.36] | -0.00 [-0.43, +0.31] | -0.08 [-0.33, +0.18] | 0.17 | +0.18 [-0.05, +0.42] |
| VADER signs | 51 | -0.12 [-0.41, +0.19] | -0.00 [-0.31, +0.24] | -0.16 [-0.43, +0.13] | 0.09 | +0.42 [+0.02, +0.70] |
| VADER soft | 51 | -0.02 [-0.31, +0.17] | -0.03 [-0.43, +0.17] | -0.19 [-0.52, +0.07] | 0.37 | +0.32 [+0.05, +0.62] |
| RoBERTa hard | 51 | +0.05 [-0.25, +0.26] | -0.03 [-0.26, +0.19] | -0.18 [-0.42, +0.13] | - | +0.25 [-0.03, +0.56] |
| RoBERTa soft | 51 | -0.29 [-0.51, -0.04] | -0.13 [-0.40, +0.18] | -0.19 [-0.40, +0.09] | -0.47 | +0.59 [+0.26, +0.81] |
| toxicity hard | 51 | -0.42 [-0.63, -0.15] | -0.05 [-0.35, +0.23] | -0.17 [-0.42, +0.13] | -0.02 | +0.71 [+0.35, +0.95] |
| toxicity soft | 51 | -0.32 [-0.57, -0.08] | +0.05 [-0.25, +0.25] | -0.15 [-0.38, +0.12] | 0.09 | +0.62 [+0.30, +0.86] |

Pre-registered RQ III contrast, LLM binary minus VADER signs at 20%: +0.42 [+0.02, +0.70], circular-shift p 0.020; first differences +0.17 [-0.10, +0.45].

Source: `gt_layout/final_all20/{scores_by_gt, rq3}.csv; last column computed for this report from weekly_scores_all.csv`. **The LLM-vs-VADER contrast is the pre-registered test form (computed post-freeze); all other rows exploratory. No B series reaches reliability .5.**

## 6. Specification curves
| pipeline | target | specs x targets | median rho | CI excludes 0 | range |
|---|---|---|---|---|---|
| A 5pct | all | 128 | +0.33 | 50% | -0.02 to +0.67 |
| A 5pct | T0 | 32 | +0.52 | 100% | +0.48 to +0.54 |
| A 5pct | T1 | 32 | +0.02 | 0% | -0.02 to +0.04 |
| A 5pct | T2 | 32 | +0.14 | 0% | +0.07 to +0.19 |
| A 5pct | T3 | 32 | +0.60 | 100% | +0.57 to +0.67 |
| A 20pct | all | 128 | +0.34 | 52% | -0.02 to +0.70 |
| A 20pct | T0 | 32 | +0.53 | 100% | +0.49 to +0.59 |
| A 20pct | T1 | 32 | +0.03 | 0% | -0.02 to +0.10 |
| A 20pct | T2 | 32 | +0.07 | 9% | -0.00 to +0.19 |
| A 20pct | T3 | 32 | +0.60 | 100% | +0.58 to +0.70 |
| C 5pct | all targets | 96 | +0.39 | 69% | -0.04 to +0.56 |
| C 5pct | T0 raw vote GT | 24 | +0.48 | 100% | +0.44 to +0.51 |
| C 5pct | T1 residual | 24 | -0.01 | 0% | -0.04 to +0.04 |
| C 5pct | T2 fixed panel | 24 | +0.36 | 83% | +0.25 to +0.38 |
| C 5pct | T3 post-stratified | 24 | +0.50 | 92% | +0.39 to +0.56 |
| C 20pct | all targets | 96 | +0.42 | 50% | +0.06 to +0.68 |
| C 20pct | T0 raw vote GT | 24 | +0.59 | 100% | +0.56 to +0.61 |
| C 20pct | T1 residual | 24 | +0.12 | 0% | +0.06 to +0.15 |
| C 20pct | T2 fixed panel | 24 | +0.22 | 0% | +0.19 to +0.27 |
| C 20pct | T3 post-stratified | 24 | +0.66 | 100% | +0.63 to +0.68 |
| B 5pct | all targets | 96 | +0.10 | 5% | -0.30 to +0.38 |
| B 5pct | T0 raw vote GT | 24 | -0.02 | 4% | -0.30 to +0.32 |
| B 5pct | T1 residual | 24 | +0.05 | 4% | -0.10 to +0.28 |
| B 5pct | T2 fixed panel | 24 | +0.26 | 8% | +0.14 to +0.38 |
| B 5pct | T3 post-stratified | 24 | +0.06 | 4% | -0.26 to +0.32 |
| B 20pct | all targets | 96 | +0.06 | 10% | -0.43 to +0.45 |
| B 20pct | T0 raw vote GT | 24 | +0.17 | 17% | -0.11 to +0.45 |
| B 20pct | T1 residual | 24 | +0.07 | 8% | -0.17 to +0.32 |
| B 20pct | T2 fixed panel | 24 | +0.03 | 0% | -0.16 to +0.24 |
| B 20pct | T3 post-stratified | 24 | -0.07 | 17% | -0.43 to +0.28 |

Figures (under `results/postfreeze_summaries/`): speccurve_A/speccurve_A_{5pct,20pct}.png; speccurve_C/{5pct,20pct}/speccurve_C_*.png; speccurve_B5/speccurve_B_5pct.png; speccurve_B20/speccurve_B_20pct.png.

Source: `speccurve_*/ summaries; rules D:/SNA_final/speccurve/RULES*.md`. **Pre-specified (post-freeze): every spec ran and is reported; do not quote the best one. A's F1 omits stance confidence (not stored).**

## 7. Perturbations and synthetic check
| item | one-line result | figures (under results/postfreeze_summaries/) |
|---|---|---|
| B 5% (stage 1) | Unreadable: baseline rho -.05, reliability .09; all settings -.14 to +.13 | perturb/stage1/ |
| B 20% | Baseline .23 at R=5 (R=20: .32, reliability .18); dropout .07 to .11 (10-50%), sign shuffle -.15, rewiring -.04 | perturb_stage2/fig_B20_*.png |
| C 5% | Baseline .49; holds to 70% dropout; falls at 90% (.16), rewiring (.12), sign shuffle (.03) | perturb_stage2/fig_C5_*.png |
| C 20% | Baseline .59; 90% dropout .56; rewiring .16, sign shuffle .18 (3 draws) | perturb_stage2/fig_C20_*.png |
| Synthetic signed SBM | No cell met rho >= .9; at B's sign accuracy P_B barely moves at 5%; C's ordering comes from noisy labels, not the graph | sbm/fig_sbm_recovery.png |

Source: `perturb_stage2/perturb_table_*.csv, REPORT.md; perturb/; sbm/summary_rho.csv (lines typed from those reports)`. **Pre-specified (post-freeze); effect sizes only, no p-values. C window settings not run.**

| score | density | sign accuracy 1.00 | .73 (B) | .70 (A3) | .50 |
|---|---|---|---|---|---|
| C_mlp S1 (no graph) | 20% | 0.75 | 0.61 | 0.53 | -0.16 |
| C_mlp S1 (no graph) | 5% | 0.73 | 0.54 | 0.59 | 0.20 |
| C_signed S1 | 20% | 0.77 | 0.63 | 0.49 | -0.23 |
| C_signed S1 | 5% | 0.73 | 0.49 | 0.55 | 0.23 |
| P_B | 20% | 0.94 | 0.67 | 0.34 | -0.09 |
| P_B | 5% | 0.92 | 0.29 | -0.01 | -0.07 |

Cells = Spearman rho between planted polarization and the score.

## 8. LLM self-consistency (2,000 pairs)
| label | same prompt, temp 0, 3 repeats (Fleiss kappa) | temp 0.7, new seeds (Fleiss kappa) | new seed + paraphrased prompt (agreement / kappa vs stored) |
|---|---|---|---|
| A side (final stance) | .876 [.859, .894] | .405 | .841 / .511 |
| A3 agreement | .993 | .527 | .875 / .638 |
| B agreement | .980 [.973, .986] | .538 | .927 / .869 |

Source: `selfcons/summary.md (typed from it)`. **Exploratory. The paraphrase arm is one repeat with our own paraphrases, no CI. Reproducibility is not validity.**

## 9. Freeze status
- **The Sat 5 Dec ~20:00 final freeze was NOT done.** No freeze package, tag or manifest was made; work was extended by Yasmina's approval on 6 Dec and results were produced until 7 Dec.
- **Ground-truth package:** frozen (declared by the user, marker 29 Nov 02:48), `D:/SNA_gt/final/ground_truth_final_weekly.csv`, sha256 `e298552ea126553b2fd09fd0e62a0a4d9494a4de0f0156c5699a4f7fad34fc6b`.
- Pre-registration tags in the repo: `eval-spec-v1` (31 Oct), `prereg-final-v1` (11 Nov).
- State of the post-freeze results: branch `postfreeze-final`.

## Also produced (not tabled here)
- Final layout also scores every series on the secondary dictionary GT and both GT1 columns, plus RQ IV forecasts: `results/postfreeze_summaries/gt_layout/final_all20/{LAYOUT.md, rq4.csv}`.
- Labelling completed at the 4 Dec cutoff: B full 28 weeks, A 20% 53 weeks, A full 1 week (`results/postfreeze_exploratory/completed_at_cutoff.csv`).

## Not run
- Human-label recomputation: sheets not returned (`D:/SNA_final/human_val/recompute.py` is ready). The 100-item reference set is a model-drafted reference.
- C window (2/4 week) perturbations: pooled-week A labels cannot be rebuilt from the weekly caches.