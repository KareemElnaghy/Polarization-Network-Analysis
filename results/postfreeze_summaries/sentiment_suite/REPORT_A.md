# Part A: VADER sentiment baseline (short report)

Exploratory. Package scored against: D:\SNA_gt\final, manifest version 2026-11-28T02:24:07, table sha256 e298552ea126…, validation 314 of 314 checks passed.

All comparisons, event tests and reliability figures use the 51 full weeks (2016-01-04 to 2016-12-19). The data are the 5% sample: 617,567 replies, of which 139,014 have a side label at both ends. This means a median of 2,518 labelled replies per week, so nulls and bands are much wider than for the full-data ground truths.

## What was measured
- **Weekly levels (A1)**, all replies: mean VADER compound and the shares of negative (≤ −0.05), positive (≥ +0.05) and neutral replies. These are the cut-offs of the RQ III arm vader3. File: `weekly_levels_vader.csv` (also per subreddit and per odd/even half).
- **Cross-side gap (A2)**, GT2 method: gap = ((LR − LL) + (RL − RR)) / 2.
  - Computed for the mean compound and for the share negative.
  - Also given: the halves, the absolute version, a 100-permutation label null, excess, z, a 200-draw user bootstrap band and the outside-null flag.
  - `vader_polarization` = −excess of the mean-compound gap (higher = cross-side replies more negative than chance).
  - `vader_neg_polarization` = +excess of the share-negative gap (higher = cross-side replies more often negative).
  - File: `weekly_gap_vader.csv`.

## Results
1. **Cross-side replies are a little more negative than same-side ones.**
   - Mean compound by direction over the year: LL 0.071, LR 0.022, RL 0.014, RR 0.017.
   - The excess is negative in 39 of 51 weeks (mean −0.026; median null sd 0.028).
   - Only 12 weeks are outside the null, 10 of them in the "more negative" direction.
2. **The effect comes from left-leaning users.** Left users replying to right users are more negative than when they reply to left users: half_L excess is negative in 46 of 51 weeks (mean −0.049). The right half is near zero (mean −0.004, negative in 31 weeks).
3. **The levels mostly reflect who is posting.** The weekly mean compound has very high split-half reliability (0.98). It moves with the share of left-leaning users (Spearman 0.72), with GT1 (0.69) and with modularity M1 (0.76). It is essentially the same series as the RQ III negative-edge share for vader3 (−0.99).
4. **The polarization series barely track the ground truths.**

   | VADER series | gt2_vote_polarization | gt2_dict_abs_excess | gt2_dict_excess | gt1_excess |
   |---|---|---|---|---|
   | vader_polarization | 0.08 | 0.14 | 0.16 | 0.03 |
   | vader_neg_polarization | 0.03 | 0.09 | 0.19 | −0.03 |
   | mean-compound abs gap excess | −0.02 | **0.40** (circular-shift p 0.02) | 0.35 (p 0.02) | 0.27 |

   - The only clear link is between the absolute VADER gap and the dictionary ground truth. Both are language-based measures, so this overlap is expected and does not show that VADER measures polarization independently.
   - Against the 5% vote ground truth (gt2_vote_polarization_s05) the polarization series correlate 0.15 to 0.16.
5. **Events.**
   - `vader_polarization` does not react to tier-1 weeks: mean difference −0.34 sd (p 0.33), jump p 0.58.
   - The absolute gap moves *down* in tier-1 weeks (−0.70 sd, p 0.04; jump −0.62 sd, p 0.02), but not after BH correction (q 0.16 to 0.18). The results are the same without the election week.
   - The levels show a small jump in tier-1 weeks (mean compound up, share negative down; jump p 0.03 and 0.008, q ≥ 0.14).
   - Late June: the polarization series drop sharply into the week of 2016-06-27 (jump −2.2 sd, 4th most negative of 49). This is mostly a return from a high 06-20 value (z +1.7).
6. **Reliability on 5% data.**
   - `vader_polarization`: split-half (Spearman-Brown) 0.68 for levels and 0.75 for week-to-week changes.
   - The absolute versions are mostly noise (0.25 levels, 0.14 changes).
   - Smoothing over 2 or 4 weeks does not raise reliability.
   - Persistence baseline for RQ IV: predicting "no change" for `vader_polarization` gives a mean absolute error of 0.049 per week (raw units; 1.53 sd of the weekly changes in z units). Predicting "same change as last week" is worse (2.71). See `reliability.csv`.

## Judgement calls
- VADER is used as RQ III computed it: on the full cleaned text (`body_clean`), not truncated.
- Heavy posters of the week are unlabelled, as in GT2. In this 5% sample no heavy poster appears in a week where they are heavy, so the rule removes nothing.
- References are the series declared in the package manifest (including the _s05/_s20 sample variants), used as delivered with no sign flips. RQ III arms come from `E3_weekly_scores_wide.csv` (read-only).
- Circular-shift p values (51 shifts, minimum p ≈ 0.02) are given next to every Spearman, because weekly series are autocorrelated.

Plots: `levels_vader.png`, `gap_vader.png`, `overlay_vader_vs_gt.png`, `reliability_vader.png`.
