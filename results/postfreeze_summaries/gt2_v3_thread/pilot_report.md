# Pilot: within-thread GT2 v3

Weeks: 2016-04-25 (venue edge count nearest the median, 240,627), 2016-09-26, 2016-11-07.

`plain` = the ordinary (not demeaned) gap computed by this code on the same unit: it must equal the main run's gap. `within` = thread-demeaned gap; the shuffled-label null mean should be near 0 (relative to the null sd).

| week | measure | main gap | plain gap (check) | within gap | null mean | null sd | null mean / null sd | z | threads | replies | min type n | sec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016-04-25 | dict | 0.001781 | 0.001781 (OK) | 0.001202 | -8.95e-06 | 0.000441 | 0.02 | +2.74 | 1,906 | 72,920 | 5,780 | 3.6 |
| 2016-04-25 | contro | 0.01573 | 0.01573 (OK) | 0.009992 | -0.000285 | 0.00286 | 0.10 | +3.59 | 1,914 | 73,531 | 5,835 | 3.6 |
| 2016-04-25 | vote | -9.012e-05 | -9.012e-05 (OK) | -7.974e-05 | -3.1e-07 | 9.96e-06 | 0.03 | -7.97 | 1,914 | 73,531 | 5,835 | 3.6 |
| 2016-09-26 | dict | 3.463e-05 | 3.463e-05 (OK) | 0.0004279 | 1.47e-05 | 0.000488 | 0.03 | +0.85 | 1,810 | 54,936 | 4,897 | 2.9 |
| 2016-09-26 | contro | -0.006733 | -0.006733 (OK) | 0.0002768 | -7.81e-05 | 0.00246 | 0.03 | +0.14 | 1,820 | 55,365 | 4,952 | 2.9 |
| 2016-09-26 | vote | -9.784e-05 | -9.784e-05 (OK) | -7.846e-05 | 6.76e-07 | 1.26e-05 | 0.05 | -6.28 | 1,820 | 55,365 | 4,952 | 2.9 |
| 2016-11-07 | dict | 0.001106 | 0.001106 (OK) | 0.0006271 | -3.19e-05 | 0.000374 | 0.09 | +1.76 | 2,461 | 82,173 | 9,099 | 4.6 |
| 2016-11-07 | contro | 0.007487 | 0.007487 (OK) | 0.003818 | 8.62e-05 | 0.00141 | 0.06 | +2.65 | 2,473 | 82,804 | 9,184 | 4.6 |
| 2016-11-07 | vote | -4.425e-05 | -4.425e-05 (OK) | -2.868e-05 | -1.84e-07 | 5.58e-06 | 0.03 | -5.10 | 2,473 | 82,804 | 9,184 | 4.6 |

- plain gap equals the main run in every pilot week and measure: **True**
- shuffled-label null mean within 0.5 null sd of 0 everywhere: **True** (max 0.10)

