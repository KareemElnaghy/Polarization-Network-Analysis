# W6 REPORT (post-freeze, exploratory; sha e298552ea126; rules in RULES.md)

## One-line answer
Monthly (4x data per window) point values of P_B vs the vote ground truth are higher than weekly (5%: -0.05 -> 0.29; 20%: 0.32 -> 0.67), but with n=12 the intervals include 0 (20%: lower bound about 0.00) and the biweekly step for P_B was not computed, so by the rule fixed in RULES.md: **no clear improvement shown**. P_A also rises (0.50 -> 0.73), so the gain is not specific to B.

## Monthly changes (month-over-month difference, Spearman with the change in the vote ground truth, n=11; unadjusted p)
- P_A 5%: rho 0.145, p 0.67
- P_B 5%: rho -0.1, p 0.77
- P_B 20%: rho 0.227, p 0.502

## Deviations and what was not reached
- Null model: R=3 sign shuffles per window instead of R=20 (time limit), so window P_B is noisier than the weekly reference (R=20). One seed, same annealer (unconverged on larger graphs).
- Not reached: P_B biweekly at 5% and 20% (rows done: 0); P_B split halves (monthly rows: 0), so P_B reliability per window size is NOT measured; the B-based biweekly forecast is empty. P_A is complete for biweekly and monthly.
- Ground truth per window = equal-weight mean of weekly values (engines not rerun); the reply-count-weighted sensitivity was not computed.
- Forecasts: 5 monthly origins, descriptive only; no DM-HLN test. MAE columns print as 0.0 only because of rounding (the vote values are about 1e-5); use the ratio column (above 1 = worse than persistence).
- Biweekly gives 25 windows, not 26 (full weeks only).
- The watchdog paused the job at 11:28; the last 20% month was recomputed at 11:37-11:39.

## Levels vs ground truth (Spearman, block bootstrap 95% CI, circular-shift p)

| kind | gt | score | n | rho | ci_lo | ci_hi | circ_p |
|---|---|---|---|---|---|---|---|
| weekly | vote | P_A_5 | 51 | 0.498 | 0.128 | 0.68 | 0.059 |
| weekly | vote | P_B_5 | 51 | -0.052 | -0.415 | 0.253 | 0.863 |
| weekly | vote | P_B_20 | 51 | 0.315 | -0.038 | 0.514 | 0.137 |
| weekly | gt1 | P_A_5 | 51 | -0.634 | -0.76 | -0.278 | 0.157 |
| weekly | gt1 | P_B_5 | 51 | 0.209 | -0.104 | 0.511 | 0.49 |
| weekly | gt1 | P_B_20 | 51 | -0.309 | -0.568 | -0.037 | 0.353 |
| biweekly | vote | P_A_5 | 25 | 0.535 | 0.099 | 0.742 | 0.08 |
| biweekly | vote | P_B_5 | 0 |  |  |  |  |
| biweekly | vote | P_B_20 | 0 |  |  |  |  |
| biweekly | gt1 | P_A_5 | 25 | -0.687 | -0.816 | -0.284 | 0.12 |
| biweekly | gt1 | P_B_5 | 0 |  |  |  |  |
| biweekly | gt1 | P_B_20 | 0 |  |  |  |  |
| monthly | vote | P_A_5 | 12 | 0.734 | -0.083 | 0.935 | 0.083 |
| monthly | vote | P_B_5 | 12 | 0.287 | -0.466 | 0.749 | 0.667 |
| monthly | vote | P_B_20 | 12 | 0.671 | 0.0 | 0.884 | 0.083 |
| monthly | gt1 | P_A_5 | 12 | -0.734 | -0.978 | -0.083 | 0.25 |
| monthly | gt1 | P_B_5 | 12 | -0.056 | -0.794 | 0.599 | 1.0 |
| monthly | gt1 | P_B_20 | 12 | -0.615 | -0.9 | 0.078 | 0.5 |

## Split-half reliability (threads split by hash parity)

| kind | score | n | split_half_r | spearman_brown |
|---|---|---|---|---|
| biweekly | P_A_5 | 25 | 0.865 | 0.927 |
| monthly | P_A_5 | 12 | 0.902 | 0.949 |

## One-step forecasts vs persistence (descriptive; n origins small)

| kind | model | n_origins | mae_persist | mae_model | ratio | DM_HLN |
|---|---|---|---|---|---|---|
| biweekly | A | 16 | 0.0 | 0.0 | 1.051 | computed in RQ IV code only; n small |
| biweekly | A+B | 16 | 0.0 |  |  | computed in RQ IV code only; n small |
| monthly | A | 5 | 0.0 | 0.0 | 1.088 | not estimable (n<10) |
| monthly | A+B | 5 | 0.0 | 0.0 | 1.301 | not estimable (n<10) |
