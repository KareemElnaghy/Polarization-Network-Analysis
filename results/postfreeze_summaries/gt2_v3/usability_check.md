# Ground truth #2 v3: usability check

Read-only summary of `results/gt2_v3/weekly.csv` (full, 53 weeks) and `results/gt2_v3/s20/weekly.csv` (20% sample). All 53 weeks are included, the two partial weeks (first and last) too. z = excess / null_sd per week. Relative size = mean weekly gap / mean weekly label-free venue value (`m_overall`). Signal-to-noise = sd of the weekly gap across weeks / mean weekly null_sd (above 1 means the gap moves more from week to week than label-shuffling noise alone would explain). Lag-1 autocorrelation = correlation of the weekly gap with the previous week's gap.

## Per measure

| data | measure | mean z | median z | weeks abs(z)>2 | weeks abs(z)>4 | mean gap | mean overall | relative size | bootstrap excludes 0 | sd(gap) / mean null_sd | lag-1 autocorr |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full | dict | +2.57 | +2.21 | 32/53 | 16/53 | 0.001 | 0.027 | +5.1% | 30/53 | 2.39 | +0.60 |
| full | contro | +0.14 | -0.28 | 26/53 | 11/53 | 1.166e-04 | 0.079 | +0.1% | 24/53 | 2.60 | +0.47 |
| full | vote | -5.62 | -5.25 | 46/53 | 35/53 | -6.610e-05 | 2.380e-04 | -27.8% | 46/53 | 2.22 | +0.49 |
| s20 | dict | +1.01 | +1.01 | 15/53 | 1/53 | 0.001 | 0.027 | +4.7% | 15/53 | 1.56 | +0.31 |
| s20 | contro | -0.09 | -0.48 | 11/53 | 2/53 | -0.003 | 0.079 | -3.4% | 12/53 | 1.87 | +0.16 |
| s20 | vote | -2.42 | -2.58 | 31/53 | 10/53 | -6.475e-05 | 2.397e-04 | -27.0% | 36/53 | 1.14 | -0.10 |

## Spearman across weeks: full vs 20% sample weekly gap

| measure | rho | p | n |
|---|---|---|---|
| dict | +0.727 | 7.3e-10 | 53 |
| contro | +0.612 | 1.1e-06 | 53 |
| vote | +0.452 | 0.00069 | 53 |

## Mean replies per direction type per week

| data | L->L | L->R | R->L | R->R | weeks with any type < 200 |
|---|---|---|---|---|---|
| full | 27,806 | 12,485 | 11,776 | 4,570 | 0/53 |
| s20 | 5,498 | 2,510 | 2,378 | 945 | 1/53 |

## Per-measure notes

- **polarization-dictionary rate** (full): gap sd across weeks 0.001 vs mean null sd 5.503e-04.
- **controversy flag** (full): gap sd across weeks 0.009 vs mean null sd 0.003.
- **visibility-corrected vote score** (full): gap sd across weeks 3.154e-05 vs mean null sd 1.421e-05.
