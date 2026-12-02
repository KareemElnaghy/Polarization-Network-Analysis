# GT1 review and thread-weighted within-thread variant: REPORT

Run 2026-11-27 23:30–23:31. The Governor's disk rule was applied to D:\SNA_gt for this job only (approved by the user; `GT1_GOVERNOR_DIR`; config/prep_jobs.yaml unchanged). The hard stop if C fell below 2.5% free stayed active. Exploratory: no freeze file, and no choice of ground truth. Every figure below is sourced in `NUMBERS.md`.

## Plain-language summary

1. **What GT1 is.** GT1 is a **segregation** measure, not a language measure. It is the Duncan dissimilarity index of how labelled Democrat-leaning and Republican-leaning users spread over the week's threads in r/politics + r/PoliticalDiscussion. Users count once per thread, and the published number is the excess over a shuffled-label null (`gt1_excess`). It does not use the leave-out estimator; that belongs to GT2. Its only leave-out element is that user labels are computed leaving the venue out. See `GT1_EXPLAINED.md`. All four archived copies are identical for GT1 (`archive_copies_check.md`).
2. **The within-thread version.** Because GT1 has no language, Yasmina's "left-right language difference inside each thread" cannot be built literally. What carries over exactly is the **thread weighting**. GT1 is mathematically equal to a per-thread imbalance `s_t = |p_t - P| / (2P(1-P))` (how far a thread's Republican share is from the week's), averaged over threads with weights equal to the thread's number of labelled users. So GT1 already *is* option (b). The variants keep `s_t` and change only the weights: (a) equal, (c) square root of size, (d) size capped at the week's 95th percentile, plus an extra (a2): equal weights over threads with at least 2 labelled users. Thread effects do not cancel, because the thread imbalance *is* the signal.
3. **Correctness.** Variant (b) reproduces the archived GT1 in all 159 week-and-sample cells (53 weeks × full/20%/5%). User and thread counts match in every cell, and the largest difference in excess is 1.7e-16. The event tests on the archived `gt1_excess` reproduce the earlier events check exactly for tier-1 (+0.03 SD, p 0.902 / 0.931; jump p 0.872; t+1 p 0.482).
4. **Do any variants react to events? No.** Every variant shows tier-1 effects between -0.04 and +0.04 SD, with all p ≥ 0.26 and all BH q = 0.98, with or without the election week. The current GT1 does not react either, and no variant changes that.
5. **Does the 2016-06-27 drop persist? Partly.**
   - **The sharp one-week step is a large-thread effect.** In GT1 / (b) the jump at 06-27 is the most negative of 49 weeks (-1.64 SD). Under equal weights it ranks 30th of 49 (-0.03 SD); under a2 20th, under √-size 5th, and under the cap 1st (-0.73 SD). That week the top 1% largest threads' share of GT1's value fell to 0.129, from about 0.20 in the surrounding weeks.
   - **The spring-to-summer fall persists in every variant**, and is larger in relative terms. The before/after shift is -1.67 SD for GT1 and -1.74 to -1.83 SD for the variants. In levels, equal weights go from 0.170 before to 0.070 after; GT1 goes from 0.207 to 0.147. Without size weighting it is a gradual decline from April to August rather than a step (`series_full.png`).
6. **How much do the weights matter?** A moderate amount for week-to-week detail, and little for the broad shape. Spearman with GT1 over 51 weeks:

   | variant | rho |
   |---|---|
   | equal | 0.77 |
   | equal, ≥2 users | 0.83 |
   | √-size | 0.89 |
   | cap 95 | 0.93 |

   Same-sign share of weekly changes: 0.52, 0.52, 0.72 and 0.84. So the equal-weight variants agree with GT1 on direction of change only at coin-flip level. Means are 67–91% of GT1's. All variants are far above their null in every week (median excess about 23 to 62 null SDs).
   - **GT1 is concentrated in big threads.** On average the top 1% of threads by contribution carry 26% of GT1's value and the top 10% carry 60%. Under equal weights these shares are 2% and 24%.
   - **Samples.** The variants are less stable at 5% than GT1 is. Each variant's Spearman with the same variant on full data is in `comparison.csv`. Against the sample GT1 they range from 0.53 (equal) to 0.83 (cap).

## What ran

| step | state |
|---|---|
| 1 | done (GT1_EXPLAINED.md, archive_copies_check.md) |
| 2 | done: full data (14 s), 20% (6 s), 5% (5 s); 53 weeks each, **200 permutations per week**, 0 missing |
| 3 | done: comparison.csv, variant_pairwise_spearman.csv, event_tests.csv, late_june.csv, reproduction_check.csv, series_full.png, series_overlay_z.png |

The first attempt (under the earlier prompt) paused for disk and computed nothing; see the C leftovers below. The vLLM watch never reached its 10-minute baseline, because the run took about 30 s, so workers were never cut.

## Judgement calls

- **Size = labelled users per thread**, because that is what GT1 counts. `n_comments` is reported but not used for weighting.
- **P is recomputed per shuffle.** User-level shuffles change the Republican share of thread-user pairs, because users enter different numbers of threads. GT1 recomputes R and D the same way.
- **Null = GT1's exact null:** same user order, `default_rng(0)`, `rng.permutation(side)`, 200 draws.
- **Cap (d)** is the 95th percentile of thread size within each week.
- **Top shares.** `top1pct_share` / `top10pct_share` rank threads by their contribution w_t·s_t to the observed value. `*_size_share` rank threads by size.
- **Filters are GT1's:** shared venue, main labels, heavy posters removed, at least 50 users per side. CSVs keep all 53 weeks with a `partial` flag. Comparisons are given for 51 and 53 weeks; this report quotes 51. Event tests use the 51 full weeks.
- **Event tests** are copied from `scripts/event_check/analysis.py` (seed 20161108, 10,000 draws, same tier-1 weeks). Each series gets a fresh rng. The no-election variant also runs test 3. BH is computed within this family (6 excess series × 3 tests). Raw `value` series are included as context only.
- **Same-sign share.** `gt1_excess` is positive in every week, so the same-sign share of levels is trivially about 1. I added the same-sign share of week-to-week changes.
- **Comparison reference:** `gt1_excess` from `archive/presentation_context/results/ground_truth/ground_truth_weekly.csv`. The canonical file is missing, and all copies are identical for GT1.
- **Extra variant (a2)** was not requested. It checks whether (a) is driven by one-user threads (singletons). It is not driven by them: (a2) behaves like (a).
- **Launcher:** new (`scripts/gt1_review/launch.py`), because `scripts/gt2_v3/launch.py` runs at IDLE priority.

## Leftovers on C (kept, as instructed)

From the first attempt: `results/gt1_review/{GT1_EXPLAINED.md, archive_copies_check.md, REPORT.md (old draft), WHERE_IS_IT.txt}`, `logs/gt1_review.log`, `logs/gt1_review.stdout.log`, `runs/gt1_review/{heartbeat.json, lock, status.json}`. Together they are a few KB.

## What to decide next (not decided here)

1. Whether the step at 06-27 should be treated as a feature of a few very large threads, since it disappears without size weighting, or as a real behavioural shift. The fixed-panel results in `results/gt1_panel` argued the latter, but they used size-weighted GT1.
2. Whether GT1 should be reported with its size weighting (current), with a capped / √ weighting, or with both as a robustness band.
3. Whether to pursue the language within-thread idea as a GT2 variant (`scripts/gt2_v3_thread/`) instead, since GT1 has no language to difference.
4. Whether to restore a canonical `results/ground_truth/ground_truth_weekly.csv` from the archive.
5. Whether the C leftovers should be cleaned up later.
