# Cross-side share v2: composition controls and an event search at weekly and daily resolution (exploratory, not frozen)

Run 2026-11-28 00:27–00:31 (`scripts/crossside_v2/run.py`, log `D:\SNA_gt\logs\crossside_v2.log`). Stage times:

- D1/D2 weekly: 318 cells (53 weeks × full, 20%, 5%, odd half, even half, random-20%-of-replies) in 73 s.
- D3: day tables 10 s; 364 three-day windows 35 s.
- D4/D5: 89 s.

Nothing is missing. At most 3 workers at below-normal priority; the Governor disk rule was applied to D for this job only, as approved, and config/prep_jobs.yaml was not changed. No check failed. The job took under 10 minutes, so vLLM was read once at the start and once at the end: 373.5 tok/s at the start (mean of the last 35 throughput lines before the run) and 383.5 tok/s at the end (20 lines logged during the run). There was no slowdown and workers were never cut. Every figure below is sourced in `NUMBERS.md`.

## The answers the brief asked for

**(a) Does any structural series react to tier-1 events? No, at either weekly or daily resolution.**

Corrected together, the structural tests are:

| source | series | tests per event set |
|---|---|---|
| GT1 and its 5 thread-weighted variants (weekly) | 6 | 18 |
| the earlier cross-side series (weekly) | 11 | 33 |
| the new v2 series (weekly) | 16 | 48 |
| the daily event study (5 series × 11 lags) | 5 | 55 |
| **total** | **38** | **154** |

That is 308 tests across the two event sets (all 12 events, and without election day). Several series are near-duplicates (for example the E-I index is a rescaled cross share), so the correction is conservative.

- The smallest BH q across all of them is **0.319** with all events and **0.879** without election day.
- The smallest raw p is 0.0065: the weekly jump in "mostly cross-side" bridgers at event weeks, −0.18 SD.
- In the daily event study the smallest p is 0.050 (bridging share, 7 days after, −1.9 placebo SD), with q 0.80.
- No daily series has any lag with q below 0.58 after the global correction.

**(b) Plain statement.**

In this data, the structure of who replies to whom, and who shares threads with whom, does not respond to the 12 tier-1 campaign events in any way these tests can detect. This holds at weekly resolution and in 3-day windows around each event date.

- **Weekly.** Event weeks differ from other weeks by −0.65 to +0.28 SD across the new series.
- **Daily.** The average response in the days after an event stays inside the band of weekday-matched placebo dates for every series (largest −1.9 placebo SD, uncorrected p 0.05).
- **How small an effect these tests could catch** (80% power, two-sided 5%, before correction):

  | test | detectable effect |
  |---|---|
  | weekly tier-1 vs other weeks | about 0.95 weekly SD |
  | weekly jump at the event week | about 0.21–0.72 SD (median 0.39) |
  | weekly jump the week after | about 0.23–0.76 SD (median 0.50) |
  | daily event study | about 0.39–0.74 SD of the daily series (median 0.53) |

- **After correction for the 154 tests,** these thresholds rise by a factor of about 1.6: roughly 1.5 SD for the weekly mean difference and 0.84 SD at the daily median.
- So a structural response smaller than about half a standard deviation could exist and be missed. A larger one would very likely have been seen, and none was.

**(c) Which cross-side version is free of the left/right mix, and does it still track GT1's slow trend?**

- **Only the regression residual is.** This is the earlier cross-share excess after regressing on the left share, labelled replies and active authors.
  - The regression explains **R² = 0.85** of the weekly cross-share excess.
  - The residual has Spearman −0.03 with the left share (zero by construction).
  - **It no longer tracks GT1** (−0.19, against −0.72 before).
- **Newman's assortativity does not remove the mix**, even though it adjusts for group sizes: Spearman with the left share is +0.89.
- **The activity-matched null does not remove it either** (+0.90).
- So almost all of the earlier cross-share signal, including its agreement with GT1, moves with who is active each week.

## What each new series measures

- **Assortativity r (Newman, two groups).** Built from the week's 2×2 table of labelled replies by author side × target side, as shares. r compares the share of same-side replies with what the *reply volumes* of each side would give by chance. r > 0: replies stay within side more than that; r < 0: they cross more. The excess against shuffled labels is also reported. **Positive excess = more separation.**
- **Activity-matched null.** Labels are shuffled only among users with similar activity (strata: users with no replies written, then quintiles of replies written). Heavy repliers are swapped with heavy repliers.
- **Bridging users.** Among labelled authors with at least 2 labelled replies that week:
  - `bridge_any`: the share with at least one cross-side reply.
  - `bridge_major`: the share whose replies are mostly (> 50%) cross-side.
  - The same per side (`_L`, `_R`).
  - **Negative excess = fewer bridgers than chance.**
- **share_cross / ei_index / mixed_share**: as in `D:\SNA_gt\crossside\`, recomputed here (identical values).
- **gt1_like.** GT1's own code (`src/ground_truth/dissimilarity.py`, unchanged, variant b) run on the participants (authors and targets) of the labelled replies in each thread. Positive excess = more segregated.

## D1. Composition-free versions

| series (51 full weeks) | mean real | mean null | mean excess | weeks below / above null band | Spearman with left share | with labelled replies | with active authors |
|---|---|---|---|---|---|---|---|
| assort, standard null | −0.051 | −0.001 | −0.050 | 33 / 13 | +0.89 | +0.48 | −0.43 |
| assort, activity null | −0.051 | 0.000 | −0.051 | 32 / 13 | +0.90 | +0.48 | −0.44 |
| share_cross, standard null | 0.437 | 0.462 | −0.025 | 30 / 12 | −0.85 | −0.54 | +0.32 |
| share_cross, activity null | 0.437 | 0.422 | **+0.016** | 11 / 28 | −0.86 | −0.53 | +0.36 |
| share_cross residual (regression) | | | | | −0.03 | −0.16 | −0.02 |

- **The headline of v1 reverses once activity is respected.** Against the standard null, cross-side replies are rarer than chance (−0.025). Against the activity-matched null they are *more common* than chance (+0.016, above the band in 28 weeks).
- Assortativity says the same: measured against each side's reply volume, replies cross sides slightly *more* than chance (r ≈ −0.05).
- So the earlier "fewer cross-side replies than chance" came from the left writing most replies (67%), not from users avoiding the other side.
- **(e) Regression.** cross-share excess = 0.397 − 0.569 × left share − 7.2e-7 × labelled replies − 6.1e-7 × active authors. R² 0.85, 51 weeks. Residuals are in `regression_control.csv`.

## D2. Bridging users

| series | mean excess (standard null) | weeks below / above | mean excess (activity null) |
|---|---|---|---|
| bridge_any | −0.053 | 46 / 0 | −0.028 |
| bridge_any_L | −0.089 | 50 / 0 | −0.047 |
| bridge_any_R | +0.023 | 5 / 27 | +0.006 |
| bridge_major | +0.009 | 16 / 20 | +0.041 |
| bridge_major_L | −0.049 | 37 / 1 | +0.032 |
| bridge_major_R | +0.128 | 2 / 40 | +0.049 |

- Left users reply across sides less often than chance (69% of eligible left authors vs 78% in the null; all authors 77% vs 83%).
- Right users bridge *more* than chance: 94% of active right authors reply to the left at least once, and 73% are mostly cross-side.
- So the cross-side traffic is mainly right users replying into a left-dominated conversation.
- bridge_any still moves with the left share (−0.74) and with GT1 (−0.77).

## D3. Daily event study (3-day windows)

- **Windows.** 364 centred windows, 2016-01-02 to 2016-12-30. A median window holds 24,000 labelled replies. Each window has 100 label permutations (not the reduced 50).
- **Response.** For each event and day d from −3 to +7: the excess in the window centred on event + d, minus the mean over days −10 to −5. The 12 events are then averaged.
- **Placebo.** 2,000 sets of 12 dates, each matched to its event's weekday, drawn from 270 non-event days (more than 3 days from every tier-1 event, with the full lag range in data). The test is repeated without election day (11 events).
- **GT1 on 3-day windows.** The weekly GT1-like series agrees with `gt1_excess` at Spearman 0.964, above the pre-set 0.8 gate, so it was included.

| series | lag with largest response (all events) | effect (placebo SD) | p | q (series × lags) | detectable effect, median (series SD) |
|---|---|---|---|---|---|
| assort | +7 | +1.28 | 0.20 | 0.80 | 0.47 |
| ei_index | +7 | −1.53 | 0.13 | 0.80 | 0.53 |
| mixed_share | −2 | +1.66 | 0.10 | 0.80 | 0.60 |
| bridge_any | +7 | −1.94 | 0.050 | 0.80 | 0.47 |
| gt1_like | +2 | +1.51 | 0.13 | 0.80 | 0.49 |

Without election day the largest effects are similar or smaller (minimum p 0.069, q 0.99). The average responses stay within ±0.37 daily SD (`event_study.png`).

## D4. Weekly checks

- **Events (weekly).** The smallest weekly p is 0.0065 (bridge_major jump at t, −0.18 SD); the smallest q within the v2 family is 0.18. Raw p < 0.05 for:
  - share_cross / ei jump at t (−0.21 SD, p 0.011);
  - bridge_any jump at t (p 0.028);
  - bridge_any_R jump at t (p 0.027);
  - the residual series at t+1 (+0.45 SD, p 0.022).

  None survives correction.
- **2016-06-27.** Only gt1_like has a sharp drop that week (−1.57 SD, the most negative of 49, as GT1 does). The cross-side, assortativity and bridging series show level shifts after that date (|shift| 1.1–1.7 SD) without a jump that week. The residual series shows no shift (−0.06 SD).
- **Relationships (Spearman with GT1).**
  - assort +0.71; share_cross −0.72; bridge_any −0.77; mixed_share −0.62; residual −0.19; gt1_like +0.96.
  - Weekly changes move in the same direction as GT1 only 34–60% of the time, except gt1_like (92%).
  - With the GT2 vote gap: assort +0.58, share_cross −0.51, residual +0.14.
  - With GT2 dict_abs and contro_abs: |rho| ≤ 0.53 and ≤ 0.15.
- **Reliability** (split-half Spearman-Brown; full vs 20%):

  | series | level | change | full vs 20% (level / change) |
  |---|---|---|---|
  | assort | 0.998 | 0.962 | 0.95 / 0.82 |
  | bridge_any | 0.979 | 0.822 | 0.93 / 0.71 |
  | gt1_like | 0.993 | 0.978 | 0.92 / 0.65 |
  | mixed_share | 0.964 | 0.788 | 0.70 / 0.38 |

  - Persistence: change = 0 RMSE 0.54–0.58 z versus change = last 0.72–0.96.
  - With 4-week smoothing the two baselines converge (about 0.18–0.24).
  - Caveat: the halves share the same users, so composition is common to both by construction.
- **Sample rate** (`sample_rate_check.md`).
  - **Assortativity does not shrink**: the 20% sample keeps 101%, random replies 100%, 5% keeps 83%.
  - Bridging and gt1_like hold steady too.
  - **share_cross shrinks** (20% sample 22%, random replies 54%, 5% 8%). Because random replies shrink too, the pre-set rule attributes this to sample size, not only thread coverage.
  - **mixed_share shrinks only with thread sampling** (random replies 97%, thread sample 73%, 5% 44%), so it is attributed to thread coverage.

## Judgement calls

- **Unit and input** are the GT2 v4 compact tables, as before. Days come from `created_utc` (UTC) in `data/processed/edges_clean`. The first labelled day is 2016-01-01 and the last 2016-12-31.
- **Assortativity matrix** is directed: rows = author side, columns = target side. a = author-side shares, b = target-side shares. Reply counts are the weights; the bootstrap reweights replies by author draw counts.
- **Activity strata** are by replies *written* that week, because users who only receive replies form their own stratum (0). Quintiles are by rank among the rest. This is applied to all series, but reported mainly for assortativity and share_cross.
- **Bridging eligibility** (at least 2 labelled replies written) is label-free, so it is fixed under permutation. Bootstrap user weights are applied to eligible authors.
- **Regression control** is OLS on the 51 full weeks. Inputs: left share (left users / labelled users in the unit), labelled replies, active authors (GT2 v4 `active_politics + active_PoliticalDiscussion`). The residual series is tested like the others.
- **Event study.**
  - The baseline is days −10 to −5. These windows end at day −4, so they do not overlap the lag −3 window (days −4 to −2) more than one day.
  - Event dates are start dates; the conventions use their first day. The RNC (07-18), WikiLeaks (07-22) and DNC (07-25) responses overlap.
  - Placebo days for an event are drawn independently and with replacement across events.
  - BH is applied over series × lags within each event set, and again globally.
- **Global correction** covers GT1 and its thread-weighted variants (`D:\SNA_gt\gt1_review\event_tests.csv`, excess series only), the earlier cross-side family (`D:\SNA_gt\crossside\event_tests.csv`, family crossside), the new weekly tests, and the daily event study.
  - It is done separately for all events and without election.
  - GT2 language/vote series are not structural and are left out.
- **Weekly test functions** are copied from `scripts/event_check/analysis.py`. I added the SD of the draws and the 80%-power minimum detectable effect (2.80 × draw SD, in series SD). The corrected value uses the Bonferroni critical value for 154 tests (factor 1.58), a conservative stand-in for BH power.
- **GT1 on 3-day windows** uses `dissimilarity_index` unchanged, but on reply participants (GT1 itself uses all commenters from `thread_user`, which has no timestamps). The pre-set 0.8 weekly agreement gate decided its inclusion.
- **Random-replies sample** `s20r` is crc32("r20:" + comment_id) mod 5 = 0, independent of the odd/even split. I ran it whether or not shrinkage appeared.

## Surprises

- **The direction of the cross-side result depends on the null.**
  - With the user-count null: fewer cross-side replies than chance.
  - With the activity null, or measured against reply volumes (assortativity): more cross-side replies than chance.
  - The earlier cross-side series mostly measured how much of the conversation the left produced.
- **Assortativity adjusts for group sizes by design, yet it moves with the left share (+0.89).** In left-heavy weeks, replies are less disassortative. Its tie to GT1 (+0.71) survives, but so does its tie to composition.
- **Right users are the bridgers.** Nearly all active right authors reply to the left, and most of their replies are cross-side. Left users reply across less often than chance.

## Decisions to take next (not taken here)

1. Whether the null for any structural ground truth should respect activity (the activity-matched null), given that it reverses the sign of the cross-share excess.
2. Whether to keep a structural ground truth at all for event-related research questions. None of 38 structural series reacts at weekly or daily resolution, with detectable effects of about 0.5 SD (uncorrected) and about 0.8–1.5 SD after correction.
3. If a structural series is kept for slow-trend questions, which one:
   - assortativity (most reliable, sample-rate stable, still tied to the left share);
   - the regression residual (free of the mix, but it loses the GT1 trend and most of its variance);
   - GT1 itself (gt1_like confirms that GT1's code on reply participants reproduces it, 0.96).
4. Whether the left share itself, a plain composition series, should be reported as a separate descriptive series instead of being treated as noise.
5. Whether to test smaller windows or other event lists (tier 2). This would be a new pre-registered test, not a continuation of this one.
