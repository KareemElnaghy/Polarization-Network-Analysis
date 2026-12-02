# Size test (EXPLORATORY, D20): primary contrast delta = rho(P_B[llm_bin], GT) - rho(P_B[vader3], GT)

Generated 2026-12-01 07:11:59. GT csv sha256 e298552ea126 (FROZEN (FROZEN.md); manifest status 'FROZEN (declared by the user 2026-11-29); table unchanged since version 2026-11-28T02:24:07'). 51 full weeks. Draws: random thread subsamples of the 20% sample (05 = 5%-sized, 10 = 10%-sized), R_null 20; '20' = the real 20% run (R_null 20).

| GT | mode | size | draws | mean delta | sd | 5-95% range | share > 0 | real 20% delta | share of draws >= real 20% |
|---|---|---|---|---|---|---|---|---|---|
| gt1_excess | diff | 05% | 30 | +0.047 | 0.204 | [-0.217, +0.349] | 0.53 | +0.019 | 0.50 |
| gt1_excess | diff | 10% | 15 | +0.051 | 0.173 | [-0.180, +0.254] | 0.67 | +0.019 | 0.47 |
| gt1_excess | levels | 05% | 30 | -0.097 | 0.176 | [-0.379, +0.164] | 0.30 | -0.275 | 0.83 |
| gt1_excess | levels | 10% | 15 | -0.168 | 0.129 | [-0.342, +0.018] | 0.07 | -0.275 | 0.73 |
| gt2_vote_polarization | diff | 05% | 30 | -0.046 | 0.194 | [-0.328, +0.305] | 0.37 | +0.170 | 0.17 |
| gt2_vote_polarization | diff | 10% | 15 | -0.000 | 0.221 | [-0.278, +0.308] | 0.47 | +0.170 | 0.27 |
| gt2_vote_polarization | levels | 05% | 30 | +0.089 | 0.143 | [-0.143, +0.296] | 0.70 | +0.416 | 0.00 |
| gt2_vote_polarization | levels | 10% | 15 | +0.161 | 0.168 | [-0.060, +0.411] | 0.80 | +0.416 | 0.07 |

All series: size_test_summary.csv; per draw: size_test_draws.csv.
