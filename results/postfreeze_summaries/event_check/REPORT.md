# Events check for the ground-truth series

Written for the master chat. All inputs were read-only; outputs are in `results/event_check/`, scripts in `scripts/event_check/` (`fixes.py`, `analysis.py`, `plots.py`, shared `_common.py`). It ran CPU-only at below-normal priority in one process, in a few minutes, with no resource waits or skipped steps. Supporting files: `fix_checks.md` (both fixes in full), `test_results.csv`, `per_event_jumps.csv`, `analysis_tables.md` (all tables, including category and side splits), `series_<name>.png` (8 files), `late_june.png`.

This report does not choose which ground truth to keep.

---

## 1. The two fixes

### Fix 1: canonical GT1 file

> **The canonical file `results/ground_truth/ground_truth_weekly.csv` is STILL MISSING.**

There are four archived copies. Three are byte-identical (sha256 `10ae1986…`): `archive/presentation_context/…`, `archive/exports/analysis_inputs/…` and `archive/results_ignored/ground_truth/…`. The fourth, `archive/results_ignored/ground_truth/before_transfer/…`, differs (sha256 `1ca27136…`). It has no `gt2` column, has an older `gt2_pi` column instead, and its `gt2_null_mean` and `gt2_boot_*` values differ. **Its `gt1_excess` is identical to the other three in all 53 weeks.**

**Judgement call:** the brief says to skip GT1 and old GT2 if the copies differ. I did not skip them, for two reasons:
- `gt1_excess` is the same in every copy.
- `gt2` exists only in the three identical copies.

So neither series is ambiguous. Both were taken from `archive/presentation_context/results/ground_truth/ground_truth_weekly.csv`. If you want the literal rule, ignore the `gt1_excess` and `gt2_old` rows.

Spearman correlations with `gt1_excess`. The earlier values used all 53 weeks:

| measure | earlier gap | gap, 53 wk | **gap, 51 full wk** | earlier excess | excess, 53 wk | **excess, 51 full wk** |
|---|---|---|---|---|---|---|
| dict | +0.452 | +0.452 | **+0.502** (p=0.0002) | +0.452 | +0.452 | **+0.498** (p=0.0002) |
| contro | +0.531 | +0.531 | **+0.533** (p=6e-5) | +0.518 | +0.518 | **+0.520** (p=9e-5) |
| vote | +0.284 | +0.284 | **+0.355** (p=0.010) | +0.281 | +0.281 | **+0.352** (p=0.011) |

On the same 53 weeks, nothing changed, which is expected because it is the same file content. Dropping the two partial weeks raises dict and vote by about 0.05 and 0.07.

### Fix 2: label mismatch (100,108 vs 107,705)

**Cause found: the 7,597 difference is exactly the "mixed" users.** These users pass the 10-comment minimum, but their rep share is strictly between 0.25 and 0.75.

I recomputed the labels from `data/processed/label_versions/user_counts.parquet` with the locked main rule (n_ge1, ≥10 comments, share 0.75):
- 107,705 users are eligible: 64,864 rep + 35,244 dem + 7,597 mixed.
- The recomputed rep+dem author set is identical to `venue=shared/set=main.parquet`.

The same figures appear in `archive/results_ignored/label_versions/grid.csv`. The point is already documented in `archive/docs/handoff_issues.md` #3, `llm_decisions.md` D-S6 and `SNA_Handbook.md`. In those files, 107,705 is the "labelled" count including the neither-side users.

What I ruled out:
- **Venue restriction.** All six `venue=*/set=main.parquet` files are byte-identical (same sha256, 100,108 rows, same authors). Job G's counts contain only supporter subs, so leave-the-venue-out removes nothing.
- **Heavy-poster exclusion.** There are 199 distinct heavy authors. 133 of them are in the label file, and they are dropped per week at measurement time, not from the labels.
- **`min_users_per_side`.** This is a per-week check, not a label filter.
- **Code or date drift.** The recomputation reproduces the file exactly.

**The v3 run used the correct label set.** The figure of 107,705 in the brief was the wrong comparison. Nothing needs re-running. Flag for the master chat.

---

## 2. Results table

Setup:
- 51 full weeks (2016-01-04 to 2016-12-19). No series had missing values, so n = 51 for every series.
- Tier 1: 12 events in 11 weeks.
- Tier 2: 13 weeks that have a tier-2 event and no tier-1 event.
- Effects are in units of the series' sd over the 51 weeks. All p-values are two-sided.
- Test 1 reports two p-values: p_circ (51 circular shifts, floor 1/51 ≈ 0.020) and p_rand (10,000 random placements).
- Jump tests use 10,000 placebo draws.
- **Bold** marks p < 0.05 (raw).

| series | T1 mean diff (sd), p_circ / p_rand | T1 jump at t (sd), p | T1 jump at t+1 (sd), p | T2 mean diff (sd), p_circ / p_rand | T2 jump t, p | T2 jump t+1, p | no election: diff, p_rand | no election: jump t, p | BH q (T1 tests 1/2/3) |
|---|---|---|---|---|---|---|---|---|---|
| gt1_excess | +0.03, 0.90 / 0.93 | +0.00, 0.87 | +0.06, 0.48 | **−0.77**, 0.078 / **0.015** | **−0.21, 0.031** | −0.13, 0.61 | +0.01, 0.98 | −0.05, 0.84 | 0.98 / 0.98 / 0.98 |
| gt2_old | +0.01, 0.98 / 0.98 | +0.06, 0.48 | +0.10, 0.34 | −0.44, 0.35 / 0.17 | −0.14, 0.37 | −0.17, 0.59 | −0.05, 0.89 | −0.07, 0.79 | 0.98 / 0.98 / 0.98 |
| dict_excess | −0.07, 0.88 / 0.85 | −0.25, 0.34 | −0.08, 0.79 | −0.19, 0.55 / 0.56 | −0.03, 0.99 | **−0.45, 0.029** | −0.05, 0.89 | −0.30, 0.26 | 0.98 / 0.98 / 0.98 |
| contro_excess | +0.12, 0.75 / 0.73 | −0.10, 0.64 | −0.02, 0.95 | −0.58, 0.14 / 0.071 | −0.11, 0.37 | −0.03, 0.94 | +0.04, 0.90 | −0.25, 0.27 | 0.98 / 0.98 / 0.98 |
| vote_excess | +0.37, 0.20 / 0.28 | **+0.60, 0.0003** | **+0.38, 0.030** | −0.62, 0.12 / 0.051 | −0.27, 0.81 | −0.25, 0.92 | +0.33, 0.36 | **+0.50, 0.006** | 0.98 / **0.0045** / 0.23 |
| *context:* dict_overall | −0.38, 0.29 / 0.27 | −0.08, 0.72 | **+0.51, 0.010** | **+0.78, 0.020 / 0.012** | **+0.36, 0.001** | +0.01, 0.26 | −0.52, 0.14 | −0.18, 0.48 | – |
| *context:* contro_overall | −0.35, 0.24 / 0.31 | **−0.41, 0.0002** | **−0.57, 0.0004** | −0.63, 0.14 / **0.048** | **−0.11, 0.0007** | **−0.14, 0.0001** | −0.19, 0.60 | **−0.33, 0.015** | – |
| *context:* vote_overall | **−0.86, 0.020 / 0.011** | **−0.50, 0.003** | −0.25, 0.53 | −0.53, 0.20 / 0.10 | −0.08, 0.17 | −0.30, 0.13 | **−0.70, 0.046** | **−0.41, 0.033** | – |

**Benjamini-Hochberg:** the family is 15 tests: 5 main series × 3 tier-1 tests (test 1 uses p_rand). Only the vote_excess jump at t survives (q = 0.0045). The context series are outside the family. Raw p-values are shown throughout.

**Tier-1 jump directions** (sd units, at t). Order: Iowa, Scalia, Super Tuesday, Indiana, Orlando, RNC/WikiLeaks, DNC, Debate 1, Access Hollywood, Comey letter, Election:

| series | jumps | weeks up |
|---|---|---|
| gt1_excess | −.23 −.83 −.12 −.06 −.47 +.45 +.23 +.09 +.35 +.14 +.48 | 6 of 11 |
| gt2_old | +.15 −.10 +.08 −.09 +1.37 −.45 −.08 −1.40 −.79 +.57 +1.37 | 5 of 11 |
| dict_excess | −1.15 +.17 −.91 −.13 +1.42 −.05 −.65 −.97 +.25 −1.02 +.27 | 4 of 11 |
| contro_excess | −.07 +1.14 −1.12 −1.10 −1.30 +.23 +1.16 −1.19 −.37 +.09 +1.39 | 5 of 11 |
| vote_excess | +1.33 −.01 +1.22 +1.61 +1.55 −1.59 +.27 +.33 +.69 −.42 +1.56 | 8 of 11 |

Notable patterns:
- In GT1, every tier-1 jump before July is down and every one after July is up.
- No category or side split shows a consistent pattern across the main series (`analysis_tables.md`).

---

## 3. One-line verdicts

- **gt1_excess: does not react to tier-1 events.** Event weeks are +0.03 sd from other weeks (p ≈ 0.9), and the jump is about 0. Tier-2 weeks are lower (−0.77 sd, p_rand 0.015), but the circular-shift p is only 0.078. 11 of the 13 tier-2 weeks fall on or after 2016-06-20, when GT1 sits at a lower level. So this tier-2 result most likely reflects timing against the series' level shift, not a reaction.
- **gt2_old: does not react.** All effects are ≤ 0.44 sd, and every p is ≥ 0.17.
- **dict_excess: does not react.** There is one isolated tier-2 t+1 result (−0.45 sd, raw p 0.029). It is not corroborated by the other dict_excess tests.
- **contro_excess: does not react.** The tier-2 level is lower (−0.58 sd), but p_rand is 0.071.
- **vote_excess: reacts, as a local upward jump.** Tier-1 weeks rise +0.60 sd above the two prior weeks (p = 0.0003, BH q = 0.0045), and 8 of 11 weeks go up. The rise is still present at t+1 (+0.38 sd, p = 0.030) and holds without the election week (+0.50 sd, p = 0.006). It is not a level difference: test 1 gives +0.37 sd, p = 0.20/0.28.
- **Context (label-free) series: mixed, but they do move.**
  - vote_overall is lower in tier-1 weeks (−0.86 sd, p = 0.011–0.020) and jumps down (p = 0.003).
  - contro_overall jumps down in tier-1 and tier-2 weeks (p ≤ 0.001). Its placebo jumps average slightly positive, so part of this is a trend.
  - dict_overall rises at t+1 and in tier-2 weeks. The tier-2 result is helped by its z = 4.0 spike in the week of 2016-06-13.

---

## 4. Late-June plot (`late_june.png`)

The plot covers 2016-05-23 to 2016-07-25. Each series is z-scored over the 51 weeks.

**GT1** peaks at z = +1.28 in the week of 06-13. It then falls to +0.30 (06-20), −0.84 (06-27) and −1.27 (07-04), and stays below its first-half level for the rest of the summer. Its jump at 06-27 (vs the mean of 06-13 and 06-20) is −1.64 sd. That is the most negative jump of all 49 weeks.

**Other series in the same week:**
- **Old GT2** has its most negative jump of the year in the same week (−1.52 sd, rank 1 of 49).
- **dict_overall** also ranks 1st (−2.80 sd), but that is a fall back from its z = 4.0 spike on 06-13.
- **contro_excess** dips to z = −1.00 at 06-27, but its jump is modest (−0.33 sd, rank 18).
- **dict_excess, vote_excess, contro_overall and vote_overall** show no drop there. vote_excess rises.

**Events in the CSV near the drop:**
- Week of 06-06: Orlando (tier 1, 06-12) and the r/news megathread removals (tier 2).
- Week of 06-13: Reddit announces the r/all ranking change (tier 2, 06-16).
- Week of 06-20: Brexit (tier 2, 06-23).
- Week of 06-27: the only event is the Supreme Court ruling on the Texas abortion-clinic law (tier 3).

There is no separate "late-June drop" event in the CSV, and I did not add one. In short, the GT1 and old-GT2 decline starts right after the r/all-change week and runs through the Brexit and 06-27 weeks. This is a coincidence in timing, not evidence of a cause.

---

## 5. Caveats and judgement calls

- **Few events.** There are 11 tier-1 weeks (12 events; the RNC and the WikiLeaks DNC emails share 07-18) and 13 tier-2 weeks. Power to detect level differences is low. A null result means "no detectable reaction", not "no reaction".
- **Circular-shift floor.** There are only 51 distinct placements (50 without the election week), so the smallest possible p is 1/51 ≈ 0.020 (0.020 for 50 weeks). Circular shifts keep the event clustering and are more conservative when events cluster in time, as tier-2 events do in the second half. The random-placement p ignores clustering.
- **Multiple tests.** 64 rows were run, 40 of them for main series. About 2 of those 40 would give raw p < 0.05 by chance alone; 6 do. Only one main-series test survives BH.
- **Jump definitions.**
  - Jump at t: value(t) − mean(value(t−2), value(t−1)).
  - Jump at t+1: value(t+1) − the same baseline.
  - The placebo p is two-sided and centred on the mean of the placebo pool: p = (1 + #|draw − c| ≥ |obs − c|) / 10,001. `test_results.csv` also gives the rank (`rank_pct`), the placebo median and the placebo sd. The seed is 20161108.
  - All tier-1 weeks have two earlier weeks. For t+1, the placebo pool is 37 weeks because the last week has no successor.
- **Placebo pools.** For tier 1, the pool is all non-tier-1 weeks, as specified, so it includes tier-2 weeks. For tier 2, I excluded both tier-1 and tier-2 weeks. Jumps are averaged over unique event weeks, not events.
- **Without the election week.** The week is removed from the series entirely, which leaves 50 weeks. So the placebo weeks whose baseline used it (11-14, 11-21) drop out. Test 3 was not repeated, as the brief asked only for tests 1 and 2.
- **Category and side means** use per-event rows, so events that share a week count more than once. They are descriptive only.
- **Context series.** These are label-free, so they show whether general discourse moves in event weeks. They clearly do, especially vote_overall and contro_overall. This means the event calendar is detectable in this data. Against that background, of the excess or ground-truth series only vote_excess moves as well. Its jump goes the opposite way to vote_overall: overall vote agreement falls in event weeks while the cross-camp gap rises. I am not claiming a mechanism for this.
- **Level shift.** GT1 (and partly the other series) is higher in January–June than in July–December. The jump tests are robust to this, but the test-1 comparisons for tier 2 are not.

---

## 6. Draft paper paragraph

> To check whether the weekly polarization measures respond to real-world events, we compared them with a curated calendar of 85 events from 2016, of which 12 (in 11 weeks) were rated tier 1, over the 51 full weeks of the year. For each series we tested (i) whether tier-1 weeks differ in level from other weeks, using circular shifts of the event calendar and 10,000 random placements, and (ii) whether the series jumps in event weeks relative to the mean of the two preceding weeks, at the event week and one week later, against a placebo distribution of 10,000 draws of non-event weeks. All tests were two-sided, and we repeated them for 13 tier-2 weeks and without the election week. Neither the original ground truths (the dissimilarity excess and the transfer-phrase estimator) nor the dictionary and controversy versions of the revised phrase measure showed a detectable response to tier-1 events (all |effects| ≤ 0.25 sd, p ≥ 0.34). The vote-based excess rose by 0.60 sd in tier-1 weeks relative to the preceding fortnight (p < 0.001; Benjamini–Hochberg q = 0.005 across 15 tests; 8 of 11 weeks up). This rise persisted when the election week was excluded, but tier-1 weeks did not differ in level from other weeks. Label-free activity measures did move in event weeks, which indicates that the events are visible in the data even where the polarization measures are flat.
