# Cross-side reply share: a structural ground-truth candidate (exploratory, not frozen)

Run 2026-11-28 00:06–00:07 (`scripts/crossside/run.py`, log `D:\SNA_gt\logs\crossside.log`). Stage times: C0 4 s, C1/C2 41 s (265 cells = 53 weeks × full / 20% / 5% / odd half / even half, none missing), C3/C4 3 s. At most 3 workers at below-normal priority. The Governor's disk rule was applied to D for this job only, as approved; config/prep_jobs.yaml was not changed. No check failed and nothing paused. The vLLM check never ran, because its first reading comes 10 minutes into a run, so workers were never cut. Every figure below is sourced in `NUMBERS.md`.

## What each series measures (plain language)

The unit is the same as GT2 v3/v4. It is every reply in r/politics + r/PoliticalDiscussion where both the person replying and the person replied to carry a side label (left = Democrat-leaning, right = Republican-leaning). About 3.0 million replies over 53 weeks.

- **Reply-level cross share** `reply_share = E / (E + I)`: of all labelled replies that week, the share that go to the *other* side. Here E = LR + RL replies (cross-side) and I = LL + RR (same-side). `reply_index = (E − I)/(E + I)` is the same information rescaled (index = 2 × share − 1), so every test gives identical results for the two. It is also computed per subreddit.
- **Per-thread cross share**: for each thread, the share of its labelled replies that cross sides. Threads are then averaged with four weightings:
  - `thread_eq`: each thread counts once.
  - `thread_prop`: weight proportional to the thread's labelled replies. This equals `reply_share` exactly.
  - `thread_sqrt`: square root of that.
  - `thread_cap`: replies capped at the week's 95th percentile (about 92).
  - Extra: `thread_eq_min2` (equal weights, threads with at least 2 labelled replies).
- **Mixed-thread share** `mixed_share`: of the threads with at least 2 labelled replies, the share where both sides take part. Extra: `mixed_cross`, the share with at least one cross-side reply.
- **The null matters.** How many replies *would* cross sides by chance depends on the left/right balance and on who is active. Each week the labels are shuffled among users 100 times, keeping the number of left and right users. **excess = real − null mean.**
  - **Negative excess = fewer cross-side replies (or less mixed threads) than chance = more separation.**
  - The band is a user bootstrap: repliers resampled, 200 draws.

## Headline

1. **Clearly fewer cross-side replies than chance.** Over the 51 full weeks the real cross share averages 0.437 against a null of 0.462 (excess −0.025). It falls below the null band in 31 weeks and above it in 12. Separation is far stronger in **r/PoliticalDiscussion** (0.372 vs 0.463, excess −0.090, below the band in 43 of 51 weeks) than in r/politics (−0.018). Threads are less mixed than chance (mixed share 0.787 vs 0.846, below the band in 44 weeks).
2. **No series reacts to tier-1 events.**
   - All BH q values are 0.12 or above.
   - The strongest single results: the r/PoliticalDiscussion share is lower in tier-1 weeks (−0.77 SD, p 0.02, q 0.14), and the reply share jumps down at the event week (−0.20 SD, p 0.014, q 0.12). Neither survives the correction.
   - There is **no drop at 2016-06-27** (jump about 0 SD, rank 23 of 49). After 06-27 the level is higher (more cross-side replying, +1.45 SD), the mirror image of GT1's fall.
3. **It mirrors GT1 over the year, but not week to week.** Spearman with GT1 is −0.72; negative is the expected sign, since more segregation means fewer cross-side replies. But weekly changes move in the same direction as GT1 only 50% of the time (Spearman of changes 0.02). With the GT2 vote gap: −0.51. With dictionary: −0.38. With contro_abs: −0.02.
4. **It is very reliable, but much of it is who is active that week.**
   - The weekly level has split-half Spearman-Brown 0.996. Weekly *changes* reach 0.97, far above any GT2 series. Full vs 20%: 0.93.
   - But the weekly excess has Spearman **−0.85 with the share of left users among active labelled users**. The raw share has −0.95. It also correlates −0.54 with reply volume.
   - Controlling for volume (replies, active authors) brings the GT1 correlation from −0.72 to −0.49 and the vote correlation from −0.51 to −0.46.
5. **The level depends on the sampling rate.** The mean excess is −0.025 on the full data, −0.006 at 20% and −0.002 at 5%. In the samples the thread-level equal-weight series turn positive (5%: +0.019). The weekly ordering survives (full vs 20% Spearman 0.93), but the *size* of the separation does not.

## C0. Controversy abs_gap readout (details in `controversy_abs_readout.md`)

- **(a)** The controversy abs_gap excess averages 0.0071 (raw 0.0110, null 0.0039). It is above the null band in 33 of 51 weeks and never below. The signed gap cancels to 0.0002, because the halves pull opposite ways (left authors −0.0063, right +0.0067; opposite signs in 35 of 51 weeks). abs_gap is essentially unrelated to the other measures: Spearman 0.12 with the dictionary gap, −0.03 with the vote gap, 0.17 with its own signed version.
- **(b) Reliability** (split-half, Spearman-Brown on Spearman). Weekly level:

  | series | split-half SB |
  |---|---|
  | vote gap | 0.954 (most reliable) |
  | vote abs | 0.949 |
  | contro gap | 0.850 |
  | dict gap | 0.813 |
  | dict abs | 0.681 |
  | contro abs | 0.654 (least reliable) |

  - Changes: vote 0.865 / abs 0.876, contro gap 0.734, contro abs 0.617, dict 0.578, dict abs 0.522.
  - Full vs 20% levels: 0.52 to 0.69 for every measure, with dict gap highest (0.689).
  - Smoothing: with 4-week smoothing, levels reach 0.97 (vote), 0.93 (contro gap), 0.95 (dict gap), 0.88 (dict abs) and 0.73 (contro abs).
  - **The abs versions are no more reliable than the signed ones**: worse for dict and contro, equal for vote. The vote series is the most reliable by about 0.1 over contro and dict on levels, and by 0.13 to 0.29 on changes.
- **(c) Events for the abs series.** The earlier events check never tested these, so they were run here. As a check, the signed reference series reproduce the earlier effect sizes exactly.
  - **dict_abs reacts the week *after* tier-1 events** (t+1 jump +0.62 SD, p < 0.001, BH q 0.001; without the election week +0.71, q 0.002).
  - contro_abs t+1: +0.53 SD, p 0.02, q 0.09.
  - **vote_abs jumps down at the event week** (−0.46 SD, p 0.002, q 0.012). This matches the known signed-vote jump (+0.60 SD, q 0.001); vote_abs is about −vote_gap.
  - dict_abs at 06-27: jump −1.84 SD, the 2nd most negative of 49.

## C1. Reply level (full / 20% / 5%)

| series (51 full weeks) | mean real | mean null | mean excess | weeks below / above band | 20% excess | 5% excess |
|---|---|---|---|---|---|---|
| reply_share | 0.437 | 0.462 | −0.025 | 31 / 12 | −0.006 | −0.002 |
| reply_share r/politics | 0.445 | 0.462 | −0.018 | 25 / 14 | +0.002 | +0.003 |
| reply_share r/PoliticalDiscussion | 0.372 | 0.463 | −0.090 | 43 / 4 | −0.063 | −0.050 |

- The null mean moves a lot by week (0.379 to 0.501) with the left/right balance. That is why the excess, not the raw share, is the quantity to read.
- The typical null SD is 0.006, small next to the week-to-week spread of the excess (SD 0.050).

## C2. Thread level

| series | mean excess | weeks below / above band | top 1% of threads' share of value | top 10% |
|---|---|---|---|---|
| thread_eq | −0.018 | 21 / 7 | 0.010 | 0.097 |
| thread_prop (= reply_share) | −0.025 | 31 / 12 | 0.293 | 0.717 |
| thread_sqrt | −0.019 | 27 / 10 | 0.078 | 0.349 |
| thread_cap | −0.023 | 29 / 11 | 0.067 | 0.542 |
| thread_eq_min2 | −0.011 | 19 / 10 | | |
| mixed_share | −0.059 | 44 / 0 | | |
| mixed_cross | −0.053 | 43 / 0 | | |

- Shares are medians over full weeks, by thread size.
- The separation is not just a few megathreads. Equal weighting keeps about 73% of the excess and the same sign.
- But the reply-weighted value is concentrated: the largest 1% of threads carry 29% of it, and the largest 10% carry 72%.

## C3. Behaviour

| series | reacts to tier-1 events? | reliable? (level / change SB; full vs 20%) | agrees with GT1? (rho; weekly-change direction) | agrees with GT2? (vote / dict / contro_abs rho) |
|---|---|---|---|---|
| reply_share | no (min q 0.12) | 0.996 / 0.969; 0.93 | −0.72; 50% | −0.51 / −0.38 / −0.02 |
| reply_share PD | weak, not after BH (−0.77 SD, q 0.14) | 0.981 / 0.944; 0.70 | 0.01; 58% | 0.25 / −0.12 / 0.14 |
| thread_eq | no | 0.975 / 0.868; 0.74 | −0.52; 54% | −0.12 / −0.30 / −0.06 |
| thread_sqrt | no | 0.993 / 0.939; 0.90 | −0.64; 44% | −0.32 / −0.35 / −0.05 |
| thread_cap | no (jump t p 0.025, q 0.14) | 0.995 / 0.948; 0.92 | −0.68; 46% | −0.41 / −0.41 / −0.06 |
| mixed_share | no | 0.960 / 0.765; 0.69 | −0.63; 58% | −0.16 / −0.35 / −0.06 |

- **(c) Weekly noise.** The persistence baseline "change = 0" has RMSE 0.57 z for reply_share (GT2 vote: 1.02). "Change = last change" is worse (0.89). With 4-week smoothing the two baselines are about equal (0.23 vs 0.21).
- **(d) Volume.** reply_share excess vs labelled replies: −0.54. Vs active authors: +0.32. Vs labelled users: −0.37. Vs left-user share: −0.85. Partial correlations controlling for replies and active authors are in `relationships.csv` (column `partial_spearman_given_volume`).

## Judgement calls

- **Input.** I reused the GT2 v4 compact tables (`D:\SNA_gt\tmp\gt2_v4\compact`, built with v3's unit code). The 20% sample is v4's own s20 table. The 5% sample is the full table filtered to the comment ids in `data/processed/edges_sampled/rate=0.05`, the same construction v4 used for 20%. The odd/even halves use crc32(comment_id) parity, as in v4 S7b.
- **Thread** = link_id within the week. Participants of a thread = authors and targets of its labelled replies.
- **Null and band.** Same machinery as v4's `engine`: labels permuted among all users of the week, group sizes kept, 100 draws; repliers resampled with replacement, 200 draws, replies weighted by draw count. Seeds are crc32("crossside:<week>"), identical across samples. outside_null = |excess| > 2 null SD.
- **Thread weightings** use threads with at least 1 labelled reply, so `thread_prop` equals `reply_share` exactly (a built-in check that passed). The cap is recomputed in each bootstrap draw. `thread_eq_min2` and `mixed_cross` are extras.
- **Concentration** ranks threads by size (labelled replies), as in GT2 v4 S4. `share_top*` is the share of Σ w·p, and `weight_top*` is the share of the weights.
- **Events** are copied from `scripts/event_check/analysis.py` (via `scripts/gt1_review/analyze.py`): seed 20161108, 10,000 draws, a fresh rng per series, and tests 1–3 for both all weeks and no-election. BH is applied within each family (crossside, and C0) and each variant. The C0 abs series come from `weekly_v4.csv`.
- **Reliability** follows v4 `stage_s7b`: z of the excess within each sample, centred rolling means, Spearman-Brown on the odd/even split, and persistence on the full series. The v4 rows are copied into `reliability_all.csv` (column `source`). Split-half is by reply, so the same users appear in both halves. Composition is therefore shared by construction, which partly explains the very high values.
- **GT1 reference** is `D:\SNA_gt\gt1_review\variant_b_size.csv` (excess), which is identical to the archived `gt1_excess`.
- **Partial correlation** is Spearman on ranks: both series' ranks are residualised by OLS on the ranks of the two volume controls (labelled replies and active authors), and then correlated. Left-user share is reported but not used as a control, because the brief asked for volume.

## Surprises

- **The cross share is driven largely by the left/right mix of active users.** Raw share vs left-user share: Spearman −0.95. The excess still has −0.85 after the shuffled-label null. The null keeps each week's group sizes, so this is not simple arithmetic. It says that in left-heavy weeks the *real* share falls further below chance than the null predicts. This may mean that left-heavy weeks are weeks of more same-side talk, or that the null (user-level shuffle) does not capture activity differences between sides. Not determined.
- **The excess depends on the sampling rate** (−0.025 full, −0.006 at 20%, −0.002 at 5%), while GT2 v4's measures were compared on the same 20% rows. Reasons are not determined. A candidate: the full-data deficit comes partly from sorting *across* threads, which a thread sample with its own smaller null keeps only in part.
- **PoliticalDiscussion is the separated venue.** Its cross share is 9 points below chance, against 2 points in r/politics, although GT2 v4 S6 found the left dominates PD's conversation even more.
- **The 2016-06-27 shift exists here only as a level change** (+1.45 SD after), with no jump that week. Only dict_abs has a sharp jump at 06-27 (2nd most negative).

## What to decide next (not decided here)

1. Whether a structural series (cross-side share) belongs among the ground truths, given that it is very reliable but tracks the weekly left/right mix (−0.85) and GT1's slow trend more than events.
2. Whether to control for the left-user share (or a composition-aware null, e.g. shuffling within activity strata) before using the series. The current partial correlations control only for volume.
3. Which version to carry forward, if any:
   - reply-level (most reliable, top-1% threads carry 29%);
   - capped or √ thread weighting (similar reliability, less concentrated);
   - PD-only (the clearest separation, but noisier);
   - mixed-thread share (least reliable on changes).
4. How to treat the sample-rate dependence of the level, if a 5% or 20% pipeline is to be scored against it.
5. Whether to follow up the C0 abs findings. dict_abs reacts at t+1 to tier-1 events; vote_abs reacts at the event week (the known vote jump). But the abs versions are not more reliable than the signed ones.
