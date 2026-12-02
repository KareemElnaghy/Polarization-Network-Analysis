# Modularity check: results (companion to REPORT.md)

REPORT.md holds the pre-set rules and Amendment 1 and was left unchanged after the run. The final ground-truth package (`D:\SNA_gt\final\manifest.json`) recorded REPORT.md's sha256 at 02:24; appending these results to it would make that package's source check fail, so they are in this file. Every figure is sourced in `NUMBERS.md`.

Run: first launch 00:43–01:15 (stopped for Amendment 1), relaunch 01:16–02:23, status **ok**, every stage done. Stage times (relaunch): M1 full 693 s, M2 327 s, M1 samples 342 s, daily windows 2,598 s, analysis 53 s. vLLM generation throughput stayed between 377 and 393 tok/s against 382.5 at the relaunch start; workers were never cut.

## Final statement (pre-set outcome rule)

**No structural series, label-based or label-free, reacts to tier-1 events.**

- **The correction.** The global Benjamini-Hochberg correction covers 182 tests per event set:

  | source | tests per event set |
  |---|---|
  | GT1 and its variants | 18 |
  | cross-side | 33 |
  | cross-side v2 weekly | 48 |
  | cross-side v2 daily | 55 |
  | M1 | 3 weekly + 11 daily |
  | M2 | 3 weekly + 11 daily |

- **The result.**
  - The smallest corrected q is **0.248** with all 12 events and **0.836** without election day.
  - Under the literal 156-test reading (q × 156/182) they are 0.213 and 0.716.
  - Both are far above 0.05, so the rule says stop.
- **Smallest detectable effects** (80% power, 5% two-sided, before correction):

  | series | tier-1 weeks vs other weeks | jump tests | daily event study (median, series SD) |
  |---|---|---|---|
  | M1 | about 0.95 weekly SD | 0.33–0.36 SD | 0.50 |
  | M2 | about 0.96 weekly SD | 0.70–0.90 SD | 0.81 |

  Correcting for 182 tests raises these by about 1.6×.
- **The closest result was M2.** It reads lower in tier-1 weeks: −0.91 SD, p 0.007, with q 0.040 inside the six modularity weekly tests. In the daily windows it falls on the event day and the two days after: −2.7, −2.9 and −2.4 placebo SD, p 0.003–0.015, daily q 0.07–0.11. It is weaker without election day (weekly −0.81 SD, p 0.021).
- Under the pre-set global correction these give q 0.248, so M2 is **not** reported as event-responsive. This is the pre-set result. The M2 pattern is listed below under ideas not run, not tested further.

## What modularity measures, and why it is label-free

Take every user who replied, or was replied to, in r/politics + r/PoliticalDiscussion that week. Link two users if they replied to each other, with the link weighted by the number of replies. A community-detection method (Louvain) splits this network into groups that talk mostly among themselves.

- **Modularity Q** says how cleanly the network splits. It is 0 for no group structure and close to 1 for isolated groups.
- **No labels are used.** No one's left/right label enters M1, so M1 cannot inherit any labelling error or the left/right mix of the labelled users.
- **The null.** Every network splits a little by chance. So Q is compared with the same network rewired at random, with every user keeping their number of replies, and the excess is reported.
- **M2** is the same on the labelled-only subgraph, the unit every other series uses.

## M1 and M2, weekly (51 full weeks)

| | M1 full | M1 20% | M1 5% | M2 full | M2 20% | M2 5% |
|---|---|---|---|---|---|---|
| mean Q (best of 3 / seed-1) | 0.416 / 0.413 | 0.620 | 0.785 | 0.480 / 0.478 | 0.714 | 0.852 |
| mean null Q | 0.170 | 0.301 | 0.409 | 0.219 | 0.382 | 0.484 |
| mean excess | 0.243 | 0.319 | 0.376 | 0.259 | 0.332 | 0.367 |
| SD of weekly excess | 0.026 | 0.027 | 0.025 | 0.018 | 0.022 | 0.025 |
| median null SD | 0.0014 | 0.0009 | 0.0014 | 0.0012 | 0.0013 | 0.0031 |
| smallest z | 78 | 179 | 102 | 137 | 101 | 43 |
| median nodes / edges (largest component) | 25,546 / 138,125 | 11,382 / 27,961 | 4,069 / 6,923 | 8,895 / 33,367 | 3,736 / 6,660 | 1,011 / 1,251 |
| median communities; largest community share | 44; 0.137 | 47; 0.114 | 40; 0.077 | 37; 0.112 | 42; 0.068 | 33; 0.066 |

- Every week, at every sample rate, is far above its null.
- **Null graphs.** M1 full has 20 null graphs in 31 weeks and 5 in 22 (Amendment 1). Everything else has 5.
- **Inputs dropped.** M1 read 13,541,475 venue replies over the 53 weeks. 0 were dropped as `[deleted]`, `[removed]` or AutoModerator, and 0 as self-replies; the earlier cleaning (Job C) had already removed them, along with heavy posters and low-activity users. Accounts with "bot" in their name were not dropped, because the earlier pipeline did not drop them.

## M2 diagnostics: do the communities line up with the sides? No.

- **Agreement with the labels is essentially zero.** Between communities and left/right labels (labelled nodes, full data): median ARI 0.0027 for M1 and 0.0019 for M2 (maximum 0.007 and 0.005); median NMI 0.005 and 0.0045.
- **Every large community is mixed.** The ten largest communities are 57–70% left, near the overall left share.
- So the network splits into many groups, but along conversation lines, not party lines.

## Event tests (M3)

| series | test | all events: effect (SD), p, q in family | without election |
|---|---|---|---|
| M1 | tier-1 vs other weeks | −0.30, 0.378, 0.63 | −0.21, 0.563 |
| M1 | jump at t | −0.13, 0.629 | −0.14, 0.572 |
| M1 | jump at t+1 | −0.19, 0.458 | −0.15, 0.848 |
| M2 | tier-1 vs other weeks | −0.91, 0.007, 0.040 | −0.81, 0.021 |
| M2 | jump at t | −0.30, 0.094 | −0.10, 0.572 |
| M2 | jump at t+1 | +0.22, 0.572 | +0.34, 0.294 |

- **Daily M1.** The largest response is −1.45 placebo SD at day +1 (p 0.15).
- **Daily M2.** Responses are −2.7, −2.9 and −2.4 placebo SD at days 0, +1 and +2 (p 0.007, 0.003, 0.015). Without election day the smallest p is 0.017.
- **Global q for every row ≥ 0.248.**
- **Week of 2016-06-27.** M1 jump −0.35 SD (13th most negative of 49), shift after −1.55 SD. M2 jump −0.58 (9th), shift +0.45.

## Relationships and noise (M4)

- **Spearman of M1 with:**

  | reference | rho |
  |---|---|
  | GT1 | +0.62 |
  | GT2 vote gap | +0.56 |
  | dictionary abs | +0.57 |
  | controversy abs | +0.03 |
  | assortativity | +0.72 |
  | cross-side share | −0.56 |
  | cross-side residual | +0.30 |
  | **left share** | **+0.83** |
  | M1 reply volume | −0.69 |
  | active authors | −0.69 |

  **M1 is not free of the left/right mix**, even though it uses no labels: weeks with a larger left share of active labelled users have a more modular reply network.
- **M2** relates weakly to GT1 (−0.33) and to the left share (−0.33), and strongly to labelled-reply volume (−0.67).
- **Weekly changes** move in the same direction as GT1 62% of the time for M1 and 54% for M2.
- **Reliability (full vs 20%, not independent):**

  | series | level | 2-wk | 4-wk | change |
  |---|---|---|---|---|
  | M1 | 0.857 | 0.906 | 0.922 | 0.554 |
  | M2 | 0.657 | 0.672 | 0.625 | 0.602 |

  No split-half (halves dropped by Amendment 1).
- **Persistence (z units).**

  | series | change = 0 RMSE | change = last RMSE | 4-wk (0 / last) |
  |---|---|---|---|
  | M1 | 0.50 | 0.82 | 0.17 / 0.18 |
  | M2 | 0.99 | 1.55 | 0.33 / 0.32 |

- **Sample rate.** The excess does **not** shrink at lower rates; it grows (M1: 20% 1.31×, 5% 1.54× of full). Smaller networks have both a higher Q and a higher null Q, and the gap widens.

## Plots (M5)

`weekly_Q.png` (Q with the null band, tier-1 weeks marked), `overlay_z.png` (M1, M2, GT1, vote, z-scored), `event_study.png` (daily response with the placebo band), `scatter_left_share.png`. All are non-empty (pixel SD 0.10–0.14, `plot_checks.csv`).

## Judgement calls

- **Library.** networkx Louvain (no igraph, leidenalg or python-louvain in the venv; nothing was installed), resolution 1.
- **Null.** Rewiring at reply level (strength-preserving stub swaps, 20 rounds pairing all edges ≈ 10 × E proposals). networkx's `double_edge_swap` would have been too slow.
- **Real vs null.** Real Q is the best of 3 seeds; the excess uses the seed-1 run so that real and null get one run each.
- **Amendment 1** (5 null graphs per week, 3 per window, no halves) was approved by the user at 01:15, before any test. Its effect on precision is in REPORT.md.
- **Null-count column name.** The weekly file carries the null-graph count in column `n_null`. The requested name `n_null_graphs` was added to the daily file (both names are there) but was missed in the weekly file's column list. The values are the same: 20 or 5 per row. I left the file unchanged, because the final package had already hashed it.
- **M2 daily windows** reuse the crossside_v2 day tables (`D:\SNA_gt\tmp\crossside_v2\days`, read-only).
- **Literal 156 count.** The pre-set family is 182 tests (14 per new series per event set). The 156 reading is reported as the bound q × 156/182.

## Ideas not run (listed, not tested)

- A pre-registered, single-test confirmation of the M2 event-day dip (days 0 to +2) on another period or venue. In this run it does not survive the pre-set correction.
- Leiden or Infomap community detection (not installed), and modularity at other resolutions.
- A random-reply 20% sample for M1/M2, the thread-coverage test used for the cross-side series. It was not needed, because the excess did not shrink.
