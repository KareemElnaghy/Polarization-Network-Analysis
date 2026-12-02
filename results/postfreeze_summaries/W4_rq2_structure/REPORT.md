# W4 REPORT, layer 1 (post-freeze, exploratory; sha e298552ea126; descriptive, 51 weeks, low power)

Weeks with descriptors: {'5': 51, '20': 51, 'full': 17}. 

## Median descriptors per size

|  | 20 | 5 | full |
|---|---|---|---|
| n_replies | 48612.0 | 11973.0 | 277079.0 |
| nodes | 11576.0 | 4220.0 | 29676.0 |
| edges | 28018.0 | 7034.0 | 166969.0 |
| density | 0.0004 | 0.0008 | 0.0004 |
| mean_degree | 4.9178 | 3.1714 | 11.0407 |
| clustering_global | 0.017 | 0.0257 | 0.022 |
| clustering_avg | 0.0341 | 0.0352 | 0.0394 |
| triangles | 2487.0 | 377.0 | 59721.0 |
| balanced_triangle_share | 0.5197 | 0.5243 | 0.5126 |
| reciprocity | 0.4505 | 0.4483 | 0.4351 |
| degree_assortativity | -0.0113 | -0.0527 | 0.0321 |
| giant_share | 0.987 | 0.9527 | 0.9981 |
| labelled_node_share | 0.1006 | 0.3913 | 0.0632 |
| side_homophily | 0.5455 | 0.5412 | 0.5589 |
| neg_share_within_side | 0.5631 | 0.553 | 0.5574 |
| neg_share_across_sides | 0.6464 | 0.7029 | 0.6525 |
| neg_share_all | 0.5939 | 0.5917 | 0.5744 |
| modularity | 0.5372 | 0.7256 |  |

## Error vs descriptor: 72 tests, 0 pass BH-FDR 0.05, 6 have raw p<0.05

Ten smallest p:

| target | size | descriptor | n | rho | p | mean_low_tertile | mean_high_tertile | q_BH |
|---|---|---|---|---|---|---|---|---|
| err_C_signed | 5 | side_homophily | 51 | -0.3308 | 0.0177 | 0.3126 | 0.1557 | 0.4833 |
| err_P_B | 20 | balanced_triangle_share | 51 | -0.3192 | 0.0224 | 0.4048 | 0.1961 | 0.4833 |
| err_P_B | 20 | nodes | 51 | 0.3033 | 0.0305 | 0.2018 | 0.3172 | 0.4833 |
| err_C_signed | 5 | neg_share_across_sides | 51 | 0.2987 | 0.0333 | 0.1453 | 0.2537 | 0.4833 |
| err_P_B | 20 | clustering_avg | 51 | -0.2982 | 0.0336 | 0.3403 | 0.1707 | 0.4833 |
| err_P_B | 20 | density | 51 | -0.2844 | 0.0431 | 0.2884 | 0.2042 | 0.5171 |
| err_P_B | 20 | edges | 51 | 0.2722 | 0.0533 | 0.2261 | 0.3368 | 0.5485 |
| err_P_B | 20 | n_replies | 51 | 0.2476 | 0.0798 | 0.2168 | 0.3368 | 0.7058 |
| err_P_B | 20 | degree_assortativity | 51 | 0.2412 | 0.0882 | 0.1972 | 0.3391 | 0.7058 |
| err_P_B | 20 | triangles | 51 | 0.2297 | 0.1049 | 0.2503 | 0.3241 | 0.7202 |

Caveats: user sides are A sides from the 5% sample (low coverage, lower still on 20% and full graphs); error is a rank distance to the vote ground truth; modularity skipped for full-size weeks. Layer 3 (synthetic signed block model) not started: no time. Layer 2 is W5 (separate job).
