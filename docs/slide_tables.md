# Tables for the final slides (pulled Sunday 29 Nov, about 16:53)

P_w = paper score (better search). P_B = our shuffled-signs score. Vote = vote polarization; Seg = thread segregation.
Correlations are Spearman over 51 weeks, weekly levels. Full-week numbers are raw score values, not correlations.

## 1. RQ II: amount of data (raw weekly score, LLM continuous signs)

| Week | Score | 5% | 20% | 50% | 75% | 100% |
|---|---|---|---|---|---|---|
| 02-01 | P_w | 0.628 | 0.629 | 0.631 | 0.631 | 0.635 |
| 02-01 | P_B | 0.024 | -0.008 | 0.006 | 0.022 | 0.090 |
| 02-08 | P_w | 0.608 | 0.621 | 0.631 | 0.630 | 0.633 |
| 02-08 | P_B | 0.015 | -0.006 | 0.009 | 0.031 | 0.047 |
| 11-07 | P_w | 0.629 | 0.632 | 0.636 | 0.642 | 0.643 |
| 11-07 | P_B | -0.001 | -0.008 | 0.019 | 0.089 | 0.110 |
| 02-29 | both | pending | pending | ~19:15 | ~19:15 | ~19:15 |

P_B on full weeks uses the old search: do not read its rise as a data effect. "75%" for P_B is the nearest checkpoint (73-81%).

| Reliability (split-half) | 5% | 20% | 50/75/100% |
|---|---|---|---|
| P_w | 0.16 | 0.39 | none (needs many full weeks) |
| P_B | 0.09 | 0.18 | none |

## 2. RQ III: sign arms, correlation with each ground truth

| Arm | P_w 5% Vote / Seg | P_w 20% Vote / Seg | P_B 5% Vote / Seg | P_B 20% Vote / Seg |
|---|---|---|---|---|
| LLM continuous | -0.02 / +0.24 | +0.40 / -0.46 | -0.05 / +0.21 | +0.32 / -0.31 |
| LLM binary | -0.02 / -0.06 | -0.20 / +0.09 | -0.08 / +0.16 | +0.30 / -0.12 |
| Sentiment (3-class) | +0.20 / -0.35 | -0.39 / +0.40 | +0.02 / +0.13 | -0.12 / +0.16 |
| Sentiment (continuous) | not computed | not computed | +0.13 / -0.11 | +0.03 / -0.12 |
| Unsigned (a different measure, P_U) | not defined | not defined | -0.07 / +0.28 | +0.06 / +0.22 |

**LLM binary minus sentiment (the tested contrast), difference and one-sided p**

| | Vote | Seg |
|---|---|---|
| P_w 5% | -0.22 (p 0.90) | +0.29 (p 0.06) |
| P_w 20% | +0.19 (p 0.26) | -0.31 (p 0.88) |
| P_B 5% | -0.10 (p 0.78) | +0.02 (p 0.39) |
| P_B 20% | **+0.42 (p 0.02)** | -0.28 (p 0.94) |

Note: with P_w at 20% on the vote series **both** arms correlate negatively (-0.20 and -0.39); the +0.19 only means the LLM arm is less negative.

**Other contrasts** (P_B only): LLM continuous minus binary, Vote +0.03 (p 0.39) at 5%, +0.02 (p 0.45) at 20%; Seg +0.05 (p 0.28), -0.19 (p 0.94).
Sentiment minus unsigned, Vote +0.09 (p 0.35), -0.18 (p 0.84). LLM minus unsigned and LLM continuous minus sentiment were not tested.

**Noise (share of signs flipped; LLM binary, P_B only; correlation Vote / Seg)**

| Flipped | 0% | 5% | 10% | 20% | 30% | 50% |
|---|---|---|---|---|---|---|
| 5% data | -0.08 / +0.16 | +0.09 / +0.24 | -0.05 / -0.06 | +0.02 / -0.01 | -0.06 / -0.17 | +0.10 / +0.12 |
| 20% data | +0.30 / -0.12 | -0.01 / -0.18 | -0.04 / +0.01 | +0.08 / -0.15 | -0.12 / +0.05 | -0.01 / +0.00 |

**Reliability of the arms (P_B, one seed)**: 5%: binary 0.30, continuous -0.26, sentiment -0.16; 20%: binary 0.10, continuous 0.39, sentiment 0.09.
(Five-seed values for LLM continuous are the ones in table 1.) P_w reliability was computed for LLM continuous only.

## 3. RQ III: sign arms on the full weeks (complete 17:11; raw values; same thread draw for both scores)

Each cell: LLM continuous / LLM binary / sentiment.

| Week | Score | 50% | 75% | 100% |
|---|---|---|---|---|
| 02-01 | P_w | 0.631 / 0.648 / 0.650 | 0.631 / 0.645 / 0.647 | 0.635 / 0.643 / 0.643 |
| 02-01 | P_B | 0.010 / -0.004 / 0.004 | 0.020 / 0.001 / 0.001 | 0.090 / 0.023 / 0.002 |
| 02-08 | P_w | 0.631 / 0.646 / 0.647 | 0.630 / 0.642 / 0.642 | 0.633 / 0.641 / 0.638 |
| 02-08 | P_B | 0.003 / -0.003 / -0.001 | 0.024 / 0.003 / -0.000 | 0.047 / 0.000 / 0.011 |
| 11-07 | P_w | 0.636 / 0.646 / 0.636 | 0.642 / 0.645 / 0.627 | 0.643 / 0.641 / 0.618 |
| 11-07 | P_B | 0.023 / -0.003 / -0.008 | 0.086 / 0.004 / -0.005 | 0.110 / 0.031 / -0.004 |

Continuous and binary are different weightings: compare binary with sentiment. Unsigned and continuous sentiment were not run on full weeks.
P_B continuous here is one thread draw (table 1's 50% averages three). Source: `rq3_full_by_share.csv`.

**Best data per week: LLM binary minus sentiment, vote series** (3 full weeks at the stated share, other 48 at 20%; one-sided p)

| | 20% only | full weeks at 50% | at 75% | at 100% |
|---|---|---|---|---|
| P_B, levels | +0.42 (p 0.02) | +0.54 (p 0.02) | +0.50 (p 0.02) | +0.43 (p 0.02) |
| P_B, week-to-week changes | +0.17 (0.18) | +0.30 (0.06) | +0.26 (0.08) | +0.08 (0.36) |
| P_w, levels | +0.19 (0.26) | +0.20 (0.22) | +0.20 (0.22) | +0.20 (0.22) |
| P_w, week-to-week changes | negative, p >= 0.84 | same | same | same |

Thread segregation: negative for both scores at every share (-0.26 to -0.31, p 0.84-0.90).
**Reading:** more data in the three full weeks does not change the conclusion. The one favourable result (P_B, vote series) is already there at 20% alone, so it does not come from the full data.

## 4. Does the +0.42 hold for LLM binary vs sentiment?
**It is the LLM binary vs sentiment contrast** (binary +0.30, sentiment -0.12, difference +0.42, p 0.02; our score, 20%, vote series).
It does **not** hold: with the paper score (+0.19, p 0.26), on thread segregation (-0.28), in week-to-week changes (+0.17, p 0.18), or at 5% (-0.10).
Adding 5% random sign flips removes the binary arm's correlation (+0.30 to -0.01). Treat it as one exploratory exception.

## 5. RQ II on thread segregation (secondary, post hoc)

**2- and 4-week windows, correlation with segregation** (A is 5% data; point values)

| | A | P_w 5% | P_w 20% | P_w full-data series | P_B 5% | P_B 20% | P_B full-data series |
|---|---|---|---|---|---|---|---|
| 2-week (25) | -0.70 | +0.33 | -0.75 | -0.77 | -0.11 | -0.62 | -0.58 |
| 4-week (12) | -0.57 | +0.02 | -0.67 | -0.69 | -0.04 | -0.69 | -0.78 |

**Thinning: B minus A (correlation difference) at each share of threads kept; A thinned at 5%**

| Data, score | all | 50% | 25% | 10% | effect (all minus 10%) [95% CI] | one-sided p |
|---|---|---|---|---|---|---|
| 5%, P_w | +0.88 | +0.62 | +0.73 | +0.62 | +0.26 [0.02, 0.52] | 0.017 |
| 5%, P_B | +0.84 | +0.66 | +0.68 | +0.60 | +0.25 [-0.05, 0.53] | 0.052 |
| 20%, P_w | +0.18 | +0.29 | +0.49 | +0.34 | -0.17 [-0.40, 0.08] | 0.91 |
| 20%, P_B | +0.32 | +0.35 | +0.57 | +0.51 | -0.18 [-0.50, 0.07] | 0.92 |
| full-data series, P_w | +0.17 | +0.29 | +0.51 | +0.36 | -0.19 [-0.44, 0.09] | 0.91 |
| full-data series, P_B | +0.34 | +0.36 | +0.57 | +0.51 | -0.17 [-0.53, 0.14] | 0.89 |

A positive effect is the predicted direction. It appears only at 5% and reverses at 20% and on the full-data series.
**Say with it:** A correlates strongly negatively with segregation, so "B minus A" is positive almost by construction; this is not support for the network. At 20% and above, both network scores are negative like A.

## Pending
| Item | ETA |
|---|---|
| 02-29 at 50/75/100% (labelling finishes about 18:30) | after 19:15 |
| Our score with the better search: 20% / 5% / full weeks (comparison rows) | ~18:00 / ~18:30 / ~20:00 |
