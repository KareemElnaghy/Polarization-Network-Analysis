# Pipeline A specification curve (post-freeze, exploratory)

32 specifications x 4 targets per size. Every specification is reported; no headline is taken from the best one. Baseline = all first levels (reproduces the existing P_A series). Rules: RULES.md, RULES_A_impl.md.

| size | target | n_specs | share_CI_excludes_0 | share_CI_above_0 | median_rho | min_rho | max_rho | baseline_rho (reference only) |
|---|---|---|---|---|---|---|---|---|
| 5pct | all | 128 | 0.500 | 0.500 | 0.334 | -0.015 | 0.666 | nan |
| 5pct | T0 | 32 | 1.000 | 1.000 | 0.523 | 0.483 | 0.544 | 0.498 |
| 5pct | T1 | 32 | 0.000 | 0.000 | 0.021 | -0.015 | 0.044 | -0.006 |
| 5pct | T2 | 32 | 0.000 | 0.000 | 0.143 | 0.066 | 0.185 | 0.076 |
| 5pct | T3 | 32 | 1.000 | 1.000 | 0.600 | 0.570 | 0.666 | 0.595 |
| 20pct | all | 128 | 0.523 | 0.523 | 0.342 | -0.015 | 0.696 | nan |
| 20pct | T0 | 32 | 1.000 | 1.000 | 0.534 | 0.493 | 0.588 | 0.501 |
| 20pct | T1 | 32 | 0.000 | 0.000 | 0.027 | -0.015 | 0.096 | -0.011 |
| 20pct | T2 | 32 | 0.094 | 0.094 | 0.071 | -0.004 | 0.191 | 0.087 |
| 20pct | T3 | 32 | 1.000 | 1.000 | 0.605 | 0.577 | 0.696 | 0.599 |

