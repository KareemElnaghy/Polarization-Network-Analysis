# Sentiment-B results (2026-12-02 01:12:18)

**post-freeze, exploratory, not part of the frozen results; GT package sha256 e298552ea126553b2fd09fd0e62a0a4d9494a4de0f0156c5699a4f7fad34fc6b.** Preliminary while the chain runs; final after the Fri 05:00 cutoff.

Correlation = Spearman over weeks with gt2_vote_polarization (PRIMARY) / gt1_excess, weekly levels; [first differences]. Deltas: paired moving-block bootstrap 95% CI, two-sided circular-shift p, same weeks for both scores.

| size | score | weeks | rho vote (levels) [diff] | rho thread seg. | reliability (SB, seeds) |
|---|---|---|---|---|---|
| 5pct | P_A (5%) | 51 | +0.50 [+0.08] | -0.63 | - |
| 5pct | P_B[llm_bin] | 51 | -0.08 [-0.17] | +0.16 | 0.13 (5) |
| 5pct | P_B[llm_cont] | 51 | -0.05 [+0.11] | +0.21 | 0.09 (5) |
| 5pct | P_B[vader3] | 51 | +0.02 [+0.22] | +0.13 | -0.16 (1) |
| 20pct | P_A (20%, A20 weeks) | 36 | +0.66 [-0.07] | -0.57 | - |
| 20pct | P_A (5%) | 51 | +0.50 [+0.08] | -0.63 | - |
| 20pct | P_B[llm_bin] | 51 | +0.30 [+0.01] | -0.12 | 0.10 (1) |
| 20pct | P_B[llm_cont] | 51 | +0.32 [+0.04] | -0.31 | 0.18 (5) |
| 20pct | P_B[vader3] | 51 | -0.12 [-0.16] | +0.16 | 0.09 (1) |

## Sentiment arm minus reference (vote GT, levels; same weeks)

| size | arm | vs | weeks | rho arm | rho ref | delta [95% CI] | p |
|---|---|---|---|---|---|---|---|
| 5pct | vader3 | P_B[llm_cont] | 51 | +0.02 | -0.05 | +0.07 [-0.40, +0.61] | 0.67 |
| 5pct | vader3 | P_B[llm_bin] | 51 | +0.02 | -0.08 | +0.10 [-0.26, +0.51] | 0.45 |
| 5pct | vader3 | P_A (5%) | 51 | +0.02 | +0.50 | -0.48 [-0.85, +0.05] | 0.25 |
| 20pct | vader3 | P_B[llm_cont] | 51 | -0.12 | +0.32 | -0.43 [-0.66, -0.08] | 0.02 |
| 20pct | vader3 | P_B[llm_bin] | 51 | -0.12 | +0.30 | -0.42 [-0.70, -0.02] | 0.02 |
| 20pct | vader3 | P_A (5%) | 51 | -0.12 | +0.50 | -0.62 [-0.95, -0.14] | 0.08 |
| 20pct | vader3 | P_A (20%, A20 weeks) | 36 | -0.14 | +0.66 | -0.79 [-1.08, -0.15] | 0.03 |

A at 20%: /home/group01/analysis_v3/rq124_5pct/results/compare_5v20/A20_final_7a01687f1c16.csv. Eval took 376 s. Files: correlations.csv, partial_controls.csv, deltas.csv, reliability.csv, size_effect_full_weeks.csv, full_weeks_correlations.csv, rq4.csv, coverage.csv, weekly_scores_*.csv.
