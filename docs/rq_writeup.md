# Research questions: what we measure, what we found, why (for the slides)

State: Sunday 2026-11-29, about 17:18. [PENDING hh:mm] = not in yet. "Paper score" = Guo et al.'s cycle-normalised score P_w (better search). "Ours" = the shuffled-signs score P_B.

## Update 18:36 Sun: our score with the better search at 20% (read before any "paper score is better" claim)
| Vote ground truth, 20%, levels | correlation | week-to-week changes | thread segregation | left share held fixed |
|---|---|---|---|---|
| Ours, old search | 0.32 | 0.04 | -0.31 | 0.24 |
| Ours, better search | 0.42 [0.06, 0.59] | -0.20 | -0.50 | 0.07 [-0.35, 0.32] |
| Paper score, old search | 0.18 | -0.00 | -0.23 | 0.18 |
| Paper score, better search | 0.40 | -0.26 | -0.46 | 0.08 |
- The higher 20% correlation came from the **better search**, not from the paper's formula, and it is mostly the left/right mix (ours improved follows it -0.60, paper improved -0.55). The mix check on our improved score was run after seeing the plain value (post hoc).
- **Do not claim the paper score is better than ours** at tracking the ground truth. With the same search ours does at least as well.
- Still valid: with the **same old search**, reliability is 0.35 (paper) vs 0.18 (ours). Reliability of our improved-search score is not known yet (running).
- Conclusions unchanged with our improved score: RQ I B - A = -0.08 [-0.31, 0.14] p 0.63 (changes -0.28, p 0.22); RQ II disagreement test p 0.78; RQ IV no gain (p 0.97).

## Week-queue results, Tue 1 Dec ~04:40 (exploratory, post hoc; 4080 `~/analysis_v3/rq124_5pct/weekqueue/results/`)
- **Reliability with the better search (split-half, 5 seeds):** ours 0.11 (5%), **0.42 (20%)**; paper score 0.16, 0.39. So with the same search **the paper formula is NOT more reliable** than ours at 20%. The earlier 0.35 vs 0.18 held only for the old search. All below 0.5.
- RQ II thinning, ours better search: 5% effect -0.02 [-0.38, 0.30]; 20% +0.32 [-0.02, 0.51] (interval includes 0; predicted direction).
- RQ6 backups, vote ground truth: A weighted to camp-consistent replies 0.47 vs A 0.50 (difference -0.02 [-0.09, 0.04]), reliability 0.87; average of A and network score 0.32 vs 0.50 (-0.18 [-0.46, 0.11]), reliability 0.62. Neither improves on A. On thread segregation the average is "closer" than A only because A is strongly negative there.
- RQ III arm reliability with the paper score is from 1 seed only: too noisy to quote.

## Sample-size test complete, Tue 1 Dec 07:11 (exploratory; our score, old search; `D:/analysis_v3/rq3_sub/SIZE_TEST.md`)
- LLM binary minus sentiment, vote ground truth, levels: 30 samples of 5% size, mean +0.09 (5-95% -0.14 to +0.30, 70% above 0); 15 samples of 10% size, mean +0.16 (-0.06 to +0.41, 80% above 0); the full 20% run +0.42, reached by 0% of the small and 7% of the half-size samples.
- Reading: the average advantage grows with sample size, but the 20% value stays near the top of what smaller samples give. Week-to-week changes: about 0 at both sizes. Thread segregation: negative at both.

## The pipelines (for the method slides)
**A (text scoring, Chowdhury et al. 2026).** The model labels each comment's side (Democrat, Republican, none) and emotional tone, and each reply's agreement. Fixed rules turn these into a 0-10 score per exchange; the weekly score is the average over conversations. Our stance rules.

**B (signed network, Guo et al. 2026).**
1. The model gives each reply probabilities of agree, neutral, disagree; the edge weight is (p_agree - p_disagree) x (1 - p_neutral).
2. Weekly user graph, largest connected part; a user pair's weight is the mean of its replies.
3. Split users into two camps so the total weight of replies that break the pattern ("frustration", F) is as small as possible, found by a randomised search (annealing, hotter start, 80,000 rounds, best of 3).
4. **Paper score (headline):** P_w = 1 - F / C, where C = total edge weight minus the weight of a maximum spanning forest (the most a graph with those loops could be frustrated).
5. **Ours (pre-registered, shown beside it):** P_B = 1 - F / mean F of 20 copies with the weights shuffled.
Differences from Guo: weekly not monthly windows, Reddit US politics, a general model (not fine-tuned), our search.

**C (does network information help text scoring? RQ6).** A's rules and labels, with the network deciding what counts:
- Label-weighted: each exchange weighted by B's probability of disagreement (checks: hard disagree/not; the reverse weight as a control).
- **Camps version (uses the graph):** A computed only on replies that cross the two camps from B's step 3.
Both are exploratory and were added after the main results. Variants planned for this week: A weighted to replies consistent with the camps; average of A and B.

## The two main ground truths
Both use no LLM. Both come from user sides inferred from posting in partisan supporter subreddits (users labelled if at least 75% of 10+ such comments fall on one side), computed on all the data, and expressed as "real minus the same calculation with sides shuffled" (0 = chance). Frozen 29 Nov.

| | **Vote polarization** (`gt2_vote_polarization`) | **Thread segregation** (`gt1_excess`) |
|---|---|---|
| Question it answers | Are replies to the other side voted lower than replies to one's own side? | Do the two sides gather in different threads? |
| Built from | reply scores (per active author that week) by whether the two users are on opposite sides | Duncan dissimilarity of how Democrats and Republicans spread over the week's threads |
| Higher means | stronger cross-side penalty | sides more separated |
| Kind | reaction to what is said | structure of who shows up where |
| Reliability (split-half) | 0.95 (full vs 20% sample: 0.52) | 0.99 (0.92) |
| Major events | responds: the penalty **drops** in event weeks | no reaction |
| Left/right mix | follows it (-0.61) | follows it (+0.62) in the opposite direction |

### Vote polarization: exact computation (from `scripts/gt2_v4/v4lib.py`, `gt2_v3/gt2lib.py`, `D:/SNA_gt/gt2_v4/REPORT.md`)
1. Venue = r/politics + r/PoliticalDiscussion, replies where both users have a side (main labels); that week's very heavy posters left unlabelled.
2. Each reply's vote value = its score / number of distinct active authors that week **in its subreddit**. This is the only per-subreddit step.
3. Replies from both subreddits are then **pooled**; no separate gap per subreddit. A **plain mean** (every reply counts once) is taken for each direction: Dem-to-Dem, Dem-to-Rep, Rep-to-Dem, Rep-to-Rep.
4. gap = ((Dem-to-Rep - Dem-to-Dem) + (Rep-to-Dem - Rep-to-Rep)) / 2. The two author sides count **equally**, however many replies each wrote.
5. Excess = gap - mean gap over 100 shuffles of the side labels among users. `gt2_vote_polarization` = -excess.

If asked "plain mean or per subreddit": plain mean over all replies of both subreddits; subreddit enters only in the divisor of each reply's score.

**Results (51 full weeks):**
| Quantity | Value |
|---|---|
| Weeks where cross-side replies score lower than same-side (raw gap < 0) | 50 of 51 |
| Weeks beyond chance (z < -2) / opposite direction (z > 2) | 45 / 0 |
| Mean raw gap; mean of the shuffled-label null | -6.7e-05; -0.03e-05 |
| By author side: Democrats / Republicans (mean excess) | -9.1e-05 / -4.3e-05 |
| Same thread only | keeps 80% of the gap |
| Same user, week by week | keeps 61% |
| Split-half reliability; 5% vs full | 0.95; the 20% version agrees with full at 0.52 |

Reading: replies across the partisan line are voted lower in almost every week, the penalty is larger for Democratic authors' replies, and it is not mainly about which threads or which users the replies sit in.

### Direction at major events (corrected 15:42)
- The vote series is stored as a raw gap (`gt2_vote_excess`: negative = cross-side replies scored lower) and as `gt2_vote_polarization` = minus that (higher = more polarized). Pipelines are scored against the second.
- The event check reported "+0.60 SD jump" on the **raw gap**. In polarization terms this is a **drop**: the cross-side penalty weakens in major-event weeks. An earlier summary wrote it as polarization rising; that was wrong.
- Data check (51 weeks, standardised): event weeks -0.29, other weeks +0.08. The RQ IV event analysis found the same direction independently.
- Slides: "the ground truth responds to major events: the cross-side penalty weakens". Do not use `D:/SNA_gt/gt2_v4/gap_vote.png` (raw sign); use `gt_vote_events.png`.
- The data and the frozen package are unchanged; only the description and the chart were wrong.

## Values to show per question, for both ground truths
Correlation = Spearman over 51 weeks.

| RQ | What to show | Vote polarization | Thread segregation |
|---|---|---|---|
| RQ6 | A / A across camps | 0.50 / 0.48 (diff -0.02, p 0.55) | -0.63 / -0.59 (diff +0.05, p 0.16) |
| I, 5% | A / B paper; B - A | 0.50 / -0.02; -0.52, p 0.12 | -0.63 / +0.24; +0.88, p 0.08 |
| I, 20% | A (5%) / B paper; B - A | 0.50 / 0.40; -0.10, p 0.61 | -0.63 / -0.46; +0.18, p 0.51 |
| II, score construction, 5% | ours / paper same search / paper better search | -0.05 / -0.05 / -0.02 | +0.21 / +0.18 / +0.24 |
| II, score construction, 20% | same | 0.32 / 0.18 / 0.40 | -0.31 / -0.23 / -0.46 |
| II, pre-set conditions | supported? | no | secondary, post hoc: a few small p values that must not be read as support (see RQ II) |
| III, 5% paper | LLM minus sentiment | -0.22, p 0.90 | +0.29, p 0.06 |
| III, 20% paper | same | +0.19, p 0.26 | -0.31, p 0.88 |
| III, ours 5% / 20% (caveat) | same | -0.10 (p 0.78) / +0.42 (p 0.02) | +0.02 (p 0.39) / -0.28 (p 0.94) |
| IV, 5% paper | error vs no change: A / B / A+B | 1.01 / 1.11 / 1.06; adding B p 0.90 | 1.10 / 1.02 / 1.05; adding B p 0.22 |
| IV, 20% paper | same | 1.01 / 1.14 / 1.05; p 0.90 | 1.10 / 1.15 / 1.18; p 0.97 |
| V | effect of Democratic share change; major event week | -0.39 (p 0.003); -0.27 (p 0.10) | -0.39 (p 0.006); -0.07 (p 0.67) |
| V | newcomers; cross-side repliers | -0.03; -0.06 (none) | +0.07; +0.01 (none) |

p-values: RQ I, III, RQ6 circular-shift; IV Diebold-Mariano (one-sided); V Newey-West (the vote-series left-share effect is 0.08 after correcting for four drivers).

## How to read the numbers
- **"Correlation"** = Spearman rank correlation, over weeks, between a score and a ground truth (-1 to 1). Almost every single number like 0.50 or -0.02 in the RQ tables is this, against the **vote polarization** ground truth unless another is named.
- **"Reliability"** = split-half: two random halves of each week's threads, do they rank the weeks the same? Bar 0.5.
- **Raw score values** appear only in the full-week tables (paper score about 0.61-0.64, ours about -0.01 to 0.11) and A's 0-10 weekly score (about 5-7).
- **Forecast error** (RQ IV) = error relative to a "no change" guess (1.00). **beta** (RQ V) = standardised effect.

## All ground truths (correlation, weekly levels, 51 weeks)
| Ground truth | A 5% | B paper 5% | B paper 20% | B ours 20% |
|---|---|---|---|---|
| vote polarization (PRIMARY) | +0.50 | -0.02 | +0.40 | +0.32 |
| thread segregation (PRIMARY, structure) | -0.63 | +0.24 | -0.46 | -0.31 |
| gt2_dict_abs_excess | -0.48 | -0.01 | -0.34 | -0.16 |
| gt2_dict_excess | -0.52 | -0.01 | -0.34 | -0.18 |
| gt2_dict_within_thread_excess | -0.40 | -0.10 | -0.31 | -0.27 |
| gt2_vote_abs_excess | +0.47 | -0.04 | +0.41 | +0.30 |
| gt1_equal_weight_excess | -0.85 | +0.12 | -0.52 | -0.30 |
| gt1_sqrt_weight_excess | -0.79 | +0.17 | -0.47 | -0.30 |
| gt2_contro_abs_excess | -0.04 | -0.04 | -0.07 | -0.13 |
| modularity_m1_excess | -0.83 | +0.12 | -0.57 | -0.23 |
| modularity_m2_excess | +0.42 | -0.19 | +0.18 | +0.18 |
| crossside_assortativity_excess | -0.88 | +0.11 | -0.48 | -0.29 |
| crossside_regression_residual | -0.04 | +0.08 | -0.23 | -0.11 |

Which checks cover which ground truths: RQ I and RQ6 all of them; RQ III and RQ IV (paper score) the two primaries (ours, pre-registered: RQ III all); RQ V the two primaries and A; RQ II vote polarization (thread segregation added as secondary, post hoc).
On thread segregation B "beats" A only because A is strongly negative there (B is also negative at 20%). A is positive on the vote series and modularity M2, and negative on most structural and dictionary series.

## What influences what, and why
Established = measured; Likely = explanation consistent with the data, not tested directly.

| Observation | Why | Status |
|---|---|---|
| A follows the left/right mix (-0.89) | stance labels and user sides measure related things; the model also calls most sided comments Democratic | link established, reason likely |
| Vote ground truth follows the mix (-0.61) | built from the same side labels | established link, partly built in |
| A's correlation with the vote series drops 0.50 to -0.18 with the mix held fixed | both follow the mix | established |
| A is negative on structural ground truths | those rise with the Democratic share while A falls | established |
| B (paper, 20%) follows graph size (0.47) and the mix (-0.54) | denser weeks leave less possible frustration; heavy weeks differ in who posts | link established, reason likely |
| B's paper score rises with the share of threads | its level depends on graph density | established on 3 weeks |
| B is unreliable | each week's graph is sparse: few loops, so little for frustration to measure | likely |
| Our score is shakier than the paper's | it is a small difference between two large numbers, so search error and null noise swamp it | established (reliability), reason likely |
| The old search stops early | too cool a start and too few rounds | established |
| Camps version of A barely differs from A | 65% of replies already cross the camps | established |
| Better signs do not help (RQ III) | the weekly score is too noisy for label quality to show | likely |
| Nothing forecasts next week | weekly changes are close to unpredictable | likely |
| A at 20% slightly below A at 5% (0.14) | a few event weeks (06-06, 07-18) | established, cause unknown |

## What is still being labelled or computed, and what to expect
| Pipeline | Now | Coming | What to expect |
|---|---|---|---|
| A at 5% | complete (53/53) | nothing | final |
| A at 20% (RTX 4080) | 10 of 53 weeks (the event weeks first; 5% vs 20% check updated 15:30) | the rest over about 4 days (Thu 3 Dec or later) | then RQ I, II, IV with both at 20%; A 5% and 20% have been close so far, so large changes are not expected |
| A on full weeks | none | only after A at 20% | election week alone about 1.5 days; all weeks about 27 days |
| B at 5% and 20% | complete (53/53) | nothing | final |
| B full weeks (RTX 3090) | 02-01, 02-08, 11-07 done; 02-29 labelling | 02-29 about 18:15 today, then the other weeks, about 3-7 h each, about 8-9 days in all | paper score slightly higher than at 20%; correlations need many more weeks |
| Network scoring (CPU) | all agreed tests done | our score with the better search: 20% ~18:00, 5% ~18:30, full weeks ~20:00 | comparison rows only; no change of answer expected, not yet known |

## Status (17:15)
All six questions are FINAL for the primary ground truth. RQ II: every pre-set test (disagreement, thinning, windows, thirds) is filled for 5%, 20% and the full-data series, both scores.
Still computing, comparison rows only: our score with the better search (20% ~18:00, 5% ~18:30, full weeks ~20:00); the 4th full week (02-29).

## RQ I. Does the signed network (B) beat direct text scoring (A)?
**Measure:** weekly rank correlation with the vote ground truth (51 weeks), difference B - A, split-half reliability; 5% and 20%; the same 9 event weeks for A at 20%; full weeks at 50/75/100%.

| | 5% | 20% |
|---|---|---|
| Reliability A / B | 0.87 / 0.16 | A: 0.97 on 9 weeks / 0.39 |
| Correlation A / B | 0.50 / -0.02 | 0.50 (A from 5%) / 0.40 |
| B - A [95% CI], p | -0.52 [-0.87, -0.07], 0.12 | -0.10 [-0.38, 0.17], 0.61 |

Same 9 event weeks, 5% to 20%: A 0.53 to 0.62; B paper 0.45 to 0.65; B ours 0.27 to 0.73.
**Full weeks (network only; there is no full-data A):**

| Week | Paper score: 5% / 20% / 50% / 75% / 100% | Ours: 5% / 20% / 50% / 75% / 100% |
|---|---|---|
| 02-01 | 0.628 / 0.629 / 0.631 / 0.631 / 0.635 | 0.024 / -0.008 / 0.006 / 0.022 / 0.090 |
| 02-08 | 0.608 / 0.621 / 0.631 / 0.630 / 0.633 | 0.015 / -0.006 / 0.009 / 0.031 / 0.047 |
| 11-07 | 0.629 / 0.632 / 0.636 / 0.642 / 0.643 | -0.001 / -0.008 / 0.019 / 0.089 / 0.110 |

The paper score rises slightly with the share of threads in all three weeks (so its level depends on sample size; this matters for the best-data-per-week series). It moves little with more data; ours rises a lot (it was computed with the old search, so do not read its rise as a data effect).
Best data per week over all 51 weeks (full network where done, else 20%; A 20% where done, else 5%): paper score 0.34 vs A 0.51, difference -0.17 [-0.44, 0.08] (week-to-week changes -0.32 [-0.61, -0.02]); ours 0.17, difference -0.34.

**Result:** the network does not beat text scoring; the gap narrows with more data.
**Why:** the network needs dense graphs; text scoring averages thousands of judgements.
**Say:** scores "track" the ground truth (not "measure polarization"). A is used at 5%: equivalent to 20% within the pre-set margin (10 event weeks; 20% is 0.14 lower, margin 0.28; same verdict in the last three runs).
**Footnote:** pre-registered score gives the same answer (-0.55, p 0.27). Full 100% data for A would take about 27 days of GPU time; B about 10 days.

## RQ II. When does the network structure add value?
**Measure:** pre-set conditions; how the score is built; amount of data; what each score depends on.

| Part | Result |
|---|---|
| Disagreement within sides (vote series, one-sided p; paper / ours) | not supported: 5% 0.59 / 0.21; 20% 0.48 / 0.73; full-data series 0.56 / 0.94 |
| Thinning the data (vote series) | not supported anywhere (p < .05 never reached): 5% paper p 0.66, ours p 0.75; 20% paper p 0.065 (in the predicted direction: B - A goes -0.10, -0.20, -0.34, -0.39 as threads are removed), ours p 0.14; A is thinned at 5% in every row; full-data series: not supported (paper p 0.066, B - A -0.16, -0.27, -0.46, -0.46 as threads are removed; ours p 0.54) |
| 2/4-week windows (correlation with vote series; A is 5%) | 2-week: A 0.55; paper 5% -0.03, 20% 0.60, full-data series 0.55; ours 5% 0.12, 20% 0.59, series 0.32. 4-week: A 0.85; paper 5% 0.52, 20% 0.77, series 0.73; ours 5% 0.34, 20% 0.70, series 0.65. Neither network score clearly beats A at any size (point values, no intervals) |
| Ground-truth level (thirds) | 5%: network worse than A in the most polarized third; 20% and mixed: no clear difference |
| Score construction (20% reliability) | ours 0.18; paper, same search 0.35; paper, better search 0.39 |
| Data amount | reliability rises 5% to 20%, below 0.5; full weeks are shown week by week |
| Graph-size dependence at 20% | paper 0.47; ours 0.17 |

Simple baseline: the weekly share of negative replies is reliable (our labels 0.51 / 0.68 at 5% / 20%) but correlates the wrong way with the vote ground truth (-0.21 / -0.17); the sentiment tool's share gives +0.34 / +0.39.

**Thread segregation (secondary, post hoc):** a few small p values (disagreement test: full-data paper 0.028, 20% ours 0.049; thinning: 5% paper 0.017). **They are not support for the network:** A correlates strongly negatively with this series (-0.63 weekly, -0.71 two-week), so its error is large by construction and any weakly related score looks "closer" than A; they are also many tests. Show them only with this sentence.

**Result:** how the score is built changes its reliability, not the conclusion.

## RQ III. Do better edge signs give a better network score?
**Measure:** same graphs, only signs change (LLM vs sentiment tool, noise); paper score, ours as caveat; 5%, 20%, full weeks.
Sign accuracy on model-drafted reference labels: LLM 0.69, sentiment 0.48.

| LLM minus sentiment, vote ground truth | Paper score | Ours |
|---|---|---|
| 5% | -0.22 (p 0.90) | -0.10 (p 0.78) |
| 20% | +0.19 (p 0.26) | +0.42 (p 0.02) |

Full weeks at 50 / 75 / 100% (both scores; values in `docs/slide_tables.md` table 3). Best data per week, LLM binary minus sentiment, vote series, with full weeks at 50 / 75 / 100%: paper +0.20 at every share (p 0.22); ours +0.54 / +0.50 / +0.43 (p 0.02), already +0.42 at 20% alone, negative on thread segregation. More data in the full weeks does not change the conclusion.

**Result:** better signs are more accurate but do not give a better weekly score.
**Why:** the score is too noisy for label quality to show.
**Caveat:** ours at 20% is the one positive; it does not hold with the paper score.

## RQ IV. Does the network improve forecasts, or predict events?
**Measure:** one-week-ahead forecast of the change in ground truth; both pipelines against "no change" (error 1.00). Plus major events.

| Error vs "no change" | 5% | 20% network |
|---|---|---|
| A (text, 5%) | 1.01 | 1.01 |
| B (paper) | 1.11 | 1.14 |
| A + B | 1.06 | 1.05 |

**Events:** neither pipeline predicts next week's major event (7 events in 29 forecasts) or reacts in the event week; the ground truth itself does react.
Best data per week: adding the network still does not help (paper score p 0.92).

**Result:** A forecasts better than B, B adds nothing, nothing beats "no change". Monthly view (ours): no link strong enough.
**Why:** weekly changes are close to unpredictable; Guo et al. report little month-ahead forecasting too.

## RQ V. What moves with changes in polarization? (exploratory)
**Measure:** week-to-week changes against left/right user mix, major events, newcomers, cross-side repliers. Drivers on all data; A at 5%; network 5% and 20%.
- Democratic share up, vote measure down (beta -0.39; Holm 0.08). Events slightly lower (0.12). Newcomers and cross-side repliers: no link. Nothing leads by a week.
- Left share: A follows it strongly (-0.89), paper network score moderately (-0.55 at 20%). Mix held fixed, correlation with ground truth: A 0.50 to -0.18; network 0.40 to 0.08.
- Paper score as target (5% and 20%): moves with none of the four drivers (smallest Holm p 0.28), same as ours; nothing leads by a week.
- Left share in levels: A -0.89; paper score 0.00 at 5%, -0.54 at 20%; ours +0.15 / -0.21; vote ground truth -0.61.

**Result:** who is participating moves with polarization more than anything else measured.
**Caveat:** part of that link is built in (ground truth and share use the same side labels).

## RQ6. Does adding network information to text scoring help? (present early)
**Measure:** A restricted to replies crossing the network's two camps, against plain A. Comparison row: A weighted by B's agreement labels.

| 5%, vote ground truth | Correlation | Reliability |
|---|---|---|
| A | 0.50 | 0.87 |
| A weighted by agreement labels | 0.48 | 0.84 |
| **A across network camps** | **0.48** | 0.81 |

Difference from A: -0.02 [-0.10, 0.06], p 0.55; nearly the same weekly series (0.96). Left share and volume held fixed: -0.17, A -0.16.
20% (9 event weeks): label-weighted 0.62, camps version 0.58, A 0.62.
**Result:** network information does not improve text scoring, whether from edge labels or from the camps.
**Why:** 65% of replies already cross the camps, so restricting to them barely changes the series; and A scores replies within camps slightly higher than across (6.29 vs 5.93), so cross-camp replies are not the more polarized ones.

# What goes on the slides

| Slide | Content | Ready |
|---|---|---|
| RQ6 | A vs network-informed A | yes |
| RQ I | 5% / 20% table, same-9-weeks line, message | yes |
| Cost | full data: A about 27 GPU-days, B about 10 | yes |
| RQ II | conditions table, construction table | yes |
| RQ III | accuracy, LLM minus sentiment table | yes |
| RQ IV | error table, events line | yes |
| RQ V | drivers, mix table, paper score | yes |

# Still computing (updated 17:15)
| Job | ETA |
|---|---|
| Our score, better search: 20% / 5% / full weeks | ~18:00 / ~18:30 / ~20:00 |
| 4th full week (02-29) scoring | after labelling (~18:30) |

# Need to do over the week
- Reliability of our score with the better search; RQ6 backup versions; thinning test for our better-search score.
- A 20% on all weeks (about 4 more days), then RQ I/II/IV with both at 20%.
- More full B weeks (running: 02-29, then the rest).
- See also `docs/next_week.md`.

# Slide skeleton: pipelines, methodology, results, analysis

## Data and ground truth (one slide, used by every RQ)
- Reddit Politosphere 2016, r/politics + r/PoliticalDiscussion, weekly windows, 51 full weeks (53 with the partial ends).
- Whole threads sampled per week: 5% (617,568 reply edges) and 20% (2,736,711). Full weeks: every reply (3 done: 02-01, 02-08, 11-07).
- User sides from posting in supporter subreddits (100,108 users). LLM-free.
- Main ground truth: cross-side vote reception (replies to the other side voted lower than to one's own, beyond shuffled sides). Second: thread segregation. Both are "excess over chance". Frozen 29 Nov.
- Evaluation: Spearman over weeks; circular-shift p; block-bootstrap CI; week-to-week changes as check; split-half reliability (bar 0.5).

## Pipeline A slide
- Model Qwen3.5-9B (fp8, RTX 4080).
- Call A1 (every comment): side (Democrat / Republican / don't know) and affect (yes / no / don't know). Call A2: a short reasoning second look at comments given a side. Call A3 (every reply): agreement yes / no / don't know.
- Chowdhury Table 1 rules: side alignment + affect + agreement -> exchange score 0 (constructive) to 10 (polarizing echo chamber). Unknowns are not scored.
- Weekly P_A = mean over conversations of the mean exchange score.

## Pipeline B slide
- Same model (16-bit, RTX 3090): per reply, probabilities of agree / neutral / disagree -> signed weight -> weekly user graph -> two-camp split -> frustration -> score. Formulas in "The pipelines" above.

## Pipeline C slide (RQ6)
- A's rules and labels; B decides what counts (label weighting, or only replies crossing the two camps). See above.

## RQ II extra: our modified score and what it controls for
P_B = 1 - F / mean F of shuffled copies. Each copy keeps the SAME users, the same who-replied-to-whom links and the same set of edge weights; only which link gets which weight is shuffled. So P_B asks: is the real graph less frustrated than the same graph with signs placed at random?
- Controls for: graph size, density and structure, and the overall share and strength of agreement vs disagreement in that week.
- Does not control for: who participates (left/right mix), thread sampling noise, or search error (it is a small difference of two large numbers, so search error matters more).
- The paper score instead divides by the most the graph could be frustrated: it removes the loop-structure scale but NOT the week's share of disagreement.

## Per RQ: methodology / results / analysis
| RQ | Methodology slide | Results slide | Analysis slide |
|---|---|---|---|
| RQ6 (first) | A vs C versions; rank correlation, difference, reliability | [placeholder: table in RQ6] | [placeholder: Result + Why in RQ6] |
| I | A vs B at 5%, 20%, 9 weeks, full weeks | [placeholder: RQ I tables] | [placeholder] |
| II | pre-set conditions; score construction 2x2 (shuffled vs paper, old vs new search); data amount; dependence | [placeholder: RQ II table; new-search rows PENDING] | [placeholder] |
| III | same graphs, signs swapped (LLM, sentiment, noise); sign accuracy | [placeholder: RQ III table] | [placeholder] |
| IV | rolling one-week-ahead forecast of the change; event prediction and detection | [placeholder: error table] | [placeholder] |
| V | week-to-week drivers; composition check | [placeholder: driver and mix tables] | [placeholder] |

Method for IV in one line: expanding-window linear model, 20 training weeks, 29 one-step forecasts, Diebold-Mariano test (small-sample corrected). Method for V: standardised regression with Newey-West errors, circular-shift p, Holm over the four drivers.

Compact tables for RQ II (data amount) and RQ III (sign arms): `docs/slide_tables.md`.

# Final figures
| Question | Figure | Shows |
|---|---|---|
| Data / GT | `D:/analysis_v3/final_figures/gt_vote_events.png` | both main ground truths with event weeks, correct sign |
| Data / GT | `D:/SNA_gt/crossside_v2/weekly_series.png` | structural ground-truth series |
| RQ6 | `D:/analysis_v3/final_figures/rq6_network_informed_A.png` | A vs A across the network's camps |
| RQ I | `D:/analysis_v3/final_figures/rq1_weekly_series.png` | ground truth, A, network (paper score) week by week |
| RQ I | `D:/analysis_v3/final_figures/rq1_correlation_reliability.png` | correlation and reliability, 5% and 20% |
| RQ I | `D:/analysis_v3/tier_compare/figures/A_matched_weeks.png` | A at 5% vs 20% |
| RQ II | `D:/analysis_v3/final_figures/rq2_score_construction.png` | reliability by how the score is built |
| RQ II | `D:/analysis_v3/final_figures/rq2_data_amount.png` | paper score on the full weeks |
| RQ III | `D:/analysis_v3/final_figures/rq3_sign_quality.png` | LLM vs sentiment signs |
| RQ IV | `D:/analysis_v3/final_figures/rq4_forecast_error.png` | forecast error |
| RQ IV | `D:/analysis_v3/rq4_events/figures/prediction_brier.png` | event prediction |
| RQ IV | `D:/analysis_v3/rq4_events/figures/detection_effects.png` | event reaction |
| RQ V | `D:/analysis_v3/final_figures/rq5_drivers_and_mix.png` | drivers and the left/right mix |

Regenerate with `python scripts/figures/final_figures.py` after the pending results land (02-08 at 100%, thinning and window tests, better search on our score).
