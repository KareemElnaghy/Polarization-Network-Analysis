# Specification curve over aggregation choices. POST-FREEZE, EXPLORATORY. RULES (written Wed 2 Dec ~21:55, before any specification was scored)

Requested by Yasmina, 2 Dec. GT package e298552ea126 (read-only). **The list below is fixed now. Nothing is added or dropped after seeing a result;
every specification that runs is reported, not a selection.** If compute does not allow a specification to run, it is listed as "not run" with the
reason; the run order below is fixed in advance so that this cannot depend on results. Every B-based number is exploratory (reliability far below 0.5).

## Targets (4 per score)
| id | target | construction |
|---|---|---|
| T0 | raw primary: gt2_vote_polarization | package column |
| T1 | residual | rank(vote GT) residualised on rank(left share) and rank(log reply volume), OLS over the 51 weeks (as in the fairness audit) |
| T2 | fixed panel | users active in at least 50% of weeks (reply source or target in the GT venue table, at least 26 of 51 weeks, all replies, heavy posters not excluded for panel membership). GT is recomputed from the replies where BOTH ends are panel users; every pipeline score is computed on the same restricted replies |
| T3 | post-stratified | GT recomputed with the author-side mix fixed at the year-average share of replies sent by Dem and by Rep labelled authors (weights pi_Dem, pi_Rep in the gap instead of 1/2, 1/2); every score computed from reply weights that give labelled-author replies the same year-average mix (weight = pi_s / week share of side s; replies from unlabelled authors dropped) |

GT recomputation (T2, T3): from `D:\SNA_gt\tmp\gt2_v4\compact\full\<week>.parquet` (source, target, s_side, t_side, vote), same formula as the package
(gap = weighted mean over author side of [cross-side mean vote - within-side mean vote]; polarization = -(gap - mean of 100 label shuffles among users, seed 0)).
Check before use: with no restriction and 1/2, 1/2 the recomputed series must correlate above 0.95 with the package column; reported either way.
Weeks with fewer than 30 labelled authors per side (T3) get no value; Spearman uses the weeks that have both. The count is reported.
**Panel fallback (added 2 Dec 22:00, decided by reply counts only, never by results):** if with the at-least-26-of-51-weeks panel any week has fewer than 200 replies among panel users (GT venue table), use users active in at least 13 weeks instead. If that still leaves any week under 200, T2 is dropped for every pipeline and the reply counts are reported as the reason. The counts are computed on the GT venue table (all replies), before any pipeline score is looked at.
**Also (added 22:05, counts only):** the same 200-reply floor applies to each pipeline's own restricted reply set (its 5% or 20% sample, both ends in the panel). The panel level (26, then 13 weeks) is the first level at which
the GT table AND every pipeline's restricted reply set have at least 200 replies in every week it scores; a pipeline whose sample fails at both levels has T2 dropped for that pipeline only, with the counts reported.

## Pipelines
A 5%, A 20% (weeks with A20 final), B 5% (llm_cont family), B 20%, C v2 5% (chosen config, S1; C 20% only if it exists). C_silver excluded (primary GT only, circular).

## Choices (the full list; each row is one factor, levels in order, first level = the current choice)
| factor | levels | applies to |
|---|---|---|
| F1 weighting of labels by confidence | unweighted; weighted by model confidence (A: product of the `conf` values of the calls behind an edge, rescaled to mean 1 per week; B: soft weight times (1 - p_neutral) is the current choice, so level 2 is "no neutral factor", p_neutral set to 0) | A, B, C (through B weights) |
| F2 edge weight | soft; hard (A: edge score rounded to its Table-1 class mean sign; B and C: sign of the soft weight, zero stays zero) | A (not defined: A has no sign, level hard = score of the modal class), B, C |
| F3 users | every user equal (A: weights 1/(replies sent by the user that week) on edge scores; B/C: pair weight = mean of the pair's reply weights); activity-weighted (A: plain edge mean; B/C: pair weight = sum) | A, B, C |
| F4 low-activity users | no shrinkage; empirical-Bayes shrinkage (A: user mean edge score shrunk to the week mean with factor n/(n+k); B/C: pair weight multiplied by n/(n+k); k = 2, fixed now) | A, B, C |
| F5 thread trimming | none; remove replies in the 1% largest threads of the week (thread size = distinct users, as in GT_ROLES.md) | A, B, C |
| F6 week aggregation (A only) | mean of per-thread means (current); plain mean over all edges | A |

Reading of the factors per pipeline: **A**: F1 x F3 x F4 x F5 x F6 with F2 dropped (A has no soft/hard weight) = 2x2x2x2x2 = 32. **B**: F1 x F2 x F3 x F4 x F5 = 2^5 = 32, but
F1 level 2 is meaningless under hard weights (no neutral factor exists), so hard x F1-level-2 is the same as hard x level 1: 24 distinct specifications.
**C**: same graph factors as B, 24 distinct. Each specification is crossed with the four targets (T2 and T3 also change the pipeline's inputs as stated above).
Total per pipeline and size: 32 x 4 (A), 24 x 4 (B, C).
The shrinkage constant k = 2 and the 1% trimming level are fixed now; no other values are tried.

## Fixed implementation (so that nothing is tuned)
- B and C graphs: undirected user pairs, self-loops dropped, giant component, zero-weight pairs kept, as in `rq3.core.topology` / `pair_weights`.
- B score: the pre-registered P_B (1 - F_obs / mean F_null), solver and settings as in the sentiment-B runs. **Sign shuffles (added 2 Dec 22:00 on Yasmina's instruction, before any specification was scored):
  the baseline B specification keeps R = 20 shuffles (and its p-value, if one is reported); every other B specification uses R = 5 shuffles and 3 restarts and is reported with effect sizes only, no p-values
  (5 shuffles cannot reach p below about 0.17 and would bias the curve against B).** The baseline is also run once with R = 5, so the R effect on the score itself is visible. One null seed. B 20%: specifications run in the order
  F2 soft before hard, then F3, F4, F5, F1 (lexicographic), cut at the Sat 18:00 hard stop (the earlier Fri 04:50 cut was lifted by Yasmina on 4 Dec, before any specification was scored); the rest are listed as not run.
- C score: S1 (frustration of the completed side map) from the stored side maps of the chosen config; side maps are NOT refit under the specifications.
- A score: P_A with Table 1 as in `chowdhury.py`, A2 else A1 side.
- Spearman on levels with moving-block bootstrap 95% CI (block 4, 5,000 draws), as elsewhere.

## Outputs
Per pipeline (A 5%, A 20%, B 5%, B 20%, C 5%): one figure with the specifications sorted by rho (CI band) and, under it, a panel marking which choice levels are on;
a table with the share of specifications whose CI excludes 0, the median rho, the range, and the same numbers per target; the full table of every specification (csv).
Separate numbers for the four targets. No headline is taken from the best specification. "Post-freeze" tag on all numbers.

## Order of work
1. Target construction (T2, T3) and the check against the package. 2. A (cheap, formula only). 3. C (cheap). 4. B 5% (about 20 CPU-hours at R = 5). 5. B 20% as time allows.
CPU only before Fri 05:00; machine load rules apply (the B labelling guard: pause if B calls/s falls under 14.2).

**Amendment 4 Dec ~00:15 (before any specification was scored, by Yasmina):** after the Fri 04:57 cutoff the CPU limits that protected labelling no longer apply; health limits stay (load <= 75%, RAM >= 20% free, temperatures, disk). CPU work continues to Sat 18:00 on both machines. The fixed run order is unchanged.
