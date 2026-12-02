# Size test, first batch: 10 random 5%-sized subsamples of the 20% data (EXPLORATORY, D20)

Generated 2026-11-29 04:46:53. Primary contrast delta = rho(P_B[llm_bin], GT) - rho(P_B[vader3], GT), Spearman over 51 full weeks. Each draw = a random quarter of the 20% threads (so 5%-sized), frozen point scoring (R_null 20). GT package csv sha256 e298552ea126 (FROZEN (FROZEN.md); manifest 'FROZEN (declared by the user 2026-11-29); table unchanged since version 2026-11-28T02:24:07'). Levels are primary (D18); diff = first differences.


Percentile = share of the 10 draws with a delta at or below that value. With 10 draws the 10th-90th percentile is rough (about the 2nd-lowest to 2nd-highest draw), so the full min-max range is shown too.

| GT | mode | median | 10th-90th pct | min-max | share > 0 | REAL 5% run: delta (percentile) | REAL 20% run: delta (percentile) |
|---|---|---|---|---|---|---|---|
| gt2_vote_polarization | levels | +0.119 | [+0.022, +0.233] | [-0.037, +0.244] | 0.90 | -0.100 (0%) | +0.416 (100%) |
| gt2_vote_polarization | diff | -0.073 | [-0.250, +0.238] | [-0.251, +0.279] | 0.40 | -0.390 (0%) | +0.170 (80%) |
| gt1_excess | levels | -0.193 | [-0.390, +0.018] | [-0.478, +0.173] | 0.20 | +0.022 (90%) | -0.275 (40%) |
| gt1_excess | diff | -0.014 | [-0.219, +0.150] | [-0.323, +0.275] | 0.40 | -0.259 (10%) | +0.019 (70%) |

How to read: if the draws centre near the REAL 5% value and the REAL 20% value sits in the upper tail, 5%-sized samples cannot
show the contrast that 20% shows (size matters). If the draws are wide and often reach the REAL 20% value, the 20% result
is within draw-to-draw variation. Caveat: the draws share threads with each other and with the 20% run (subsamples of one sample),
so they measure the sampling spread at 5% size around this 20% sample, not around the population.

Per draw: first_batch_draws.csv. The run stops here (user 2026-11-29: 10 draws, then move on); the remaining draws (5% d10+ and the
10%-sized ones) can be resumed later with run_sub2.sh (completed tasks are kept).
