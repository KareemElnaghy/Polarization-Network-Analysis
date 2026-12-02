# Week selection for the labelling deadline

Written for: the project team deciding which weeks to label before Friday 08:00 Cairo time.

## Read this first

- **Nothing is running now.** The labelling chain was stopped for good on Thu 26 Nov at 11:17. The 5% stance run used prompts that mislabelled stance, so its rows are not reused. The vLLM 9B server is up and idle.
- **Pipeline A must be relabelled with the new prompts in every week. Pipeline B (Guo v2) is already complete at 5%** (617,041 pairs), so any 5% plan costs only Pipeline A time. At 20%, Pipeline B is about 13% done (982,590 v2 rows in the store minus 617,041 at 5%; the runner works through threads in the same random order in every week, so the done share is about equal per week). Per-week counts were not read from the live store.
- **Throughput is today's measurement of the final setup**, not the older 13.9 pairs/s. A1 stance+affect 8.8 calls/s (every comment); A2 stance thinking 1.83 calls/s on 31% of comments; A3 agreement 15.3 calls/s (every reply pair); B 14.4 calls/s (every reply pair).
- **The old guidance numbers are too low.** "2.7 h per average 20% week (A+B)" was an earlier estimate from before the prompts were finalised. The measured figure is 6.6 h. The new stance thinking pass is the biggest cost.
- **It is already past 13:00.** At about 15:28 the usable budget is 13.2 h, not 15.2 h. All plans below assume the 13:00 restart, as asked; subtract the delay.
- **The new labeller is not yet in the labelling code.** Allow time to implement and smoke-test it, plus a per-week filter (see Step 4), before any of these plans can start.

## Budget

Deadline Fri 2026-11-27 08:00 Cairo (UTC+2). Safety margin 25% on all predicted times. Usable GPU time: restart 13:00 -> 15.2 h; 14:00 -> 14.4 h; 15:00 -> 13.6 h; now (15:28) -> 13.2 h.

## Week rating rule

- **Event score:** tier 1 = 3, tier 2 = 2, tier 3 = 0.5. Multiplied by 1.0 for election, debate, convention and shock, and by 0.6 for the other categories (calendar, outside news, platform). A week's raw score is the sum over its events.
- **Clarity:** raw score minus 0.75 for each adjacent week (t-1 or t+1) with a tier-1/2 event, and a further 0.75 if t-1 itself has a tier-1/2 event. Floored at 0.
- **Quiet week:** no tier-1/2 event in the week or in the week before.
- **Groups:** HIGH = a tier-1 event in the week; MEDIUM = tier-2 but no tier-1; BASELINE = quiet.
- **No measure values used.** No ground-truth or measure values were read. Direction counts (n_LL, n_LR, n_RL, n_RR) and costs only.

## Sizes and times

- **5%:** Pipeline A calls per week min/mean/max 5,084/13,398/28,254. Hours to do per week (A only, B done) mean 1.27 h, max 2.68 h (2016-11-07).
- **20%:** A calls per week mean 59,345. Hours to do (A+B) mean 6.51 h, max 17.89 h (2016-11-07). From scratch: 6.64 h per average week.
- **The 200-replies-per-direction rule:** passed by 19 of 51 full weeks at 5% and 51 of 51 at 20%. This rule, not the budget, is what removes most weeks at 5%.
- **Election week 2016-11-07:** 2.7 h at 5% (A only) and 17.9 h at 20%. It is left out of the pair plans; Plan 4 includes it only if it falls inside the chosen block.

### PLAN 1 "5% only"

Every selected pair at 5%. Pipeline B is already done at 5%, so only Pipeline A costs time.

Predicted GPU time 12.1 h, 15.1 h with the 25% margin (usable budget 15.2 h for a 13:00 restart). If restarted Thu 13:00: finish ~Fri 04:06, slack 3.9 h before 08:00.

| Week | Group | Clarity | Paired week (gap) | Rate | A h | B h | A+B h (margin) |
|---|---|---|---|---|---|---|---|
| 2016-06-06 | HIGH | 4.25 | 2016-02-22 (15, nearest quiet, volume-matched) | 5% | 1.90 | 0.00 | 2.38 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-06-06 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-07-11 | MEDIUM | 0.35 | 2016-02-22 (20, nearest quiet, NOT volume-matched) | 5% | 0.78 | 0.00 | 0.97 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-07-11 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-07-18 | HIGH | 8.05 | 2016-02-22 (21, nearest quiet, volume-matched) | 5% | 1.76 | 0.00 | 2.20 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-07-18 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-07-25 | HIGH | 5.5 | 2016-02-22 (22, nearest quiet, volume-matched) | 5% | 2.08 | 0.00 | 2.60 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-07-25 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-09-05 | MEDIUM | 4.0 | 2016-08-15 (3, nearest quiet, volume-matched) | 5% | 1.31 | 0.00 | 1.63 |
| 2016-08-15 | baseline | 0.0 | pair of 2016-09-05 | 5% | 1.32 | 0.00 | 1.65 |
| 2016-09-26 | HIGH | 2.75 | 2016-08-15 (6, nearest quiet, volume-matched) | 5% | 1.35 | 0.00 | 1.69 |
| 2016-08-15 | baseline | 0.0 | pair of 2016-09-26 | 5% | 1.32 | 0.00 | 1.65 |

Colab overflow (lowest priority last):

- 2016-03-14 (MEDIUM, clarity 2.4): A 18,446 calls, B 0 calls still to do, 1.74 h at 3090 speed
- 2016-02-22 (pair of 2016-03-14, clarity 0.35): A 16,876 calls, B 0 calls still to do, 1.60 h at 3090 speed
- 2016-05-02 (HIGH, clarity 2.1): A 11,612 calls, B 0 calls still to do, 1.10 h at 3090 speed
- 2016-02-22 (pair of 2016-05-02, clarity 0.35): A 16,876 calls, B 0 calls still to do, 1.60 h at 3090 speed
- 2016-09-19 (MEDIUM, clarity 0.95): A 14,645 calls, B 0 calls still to do, 1.39 h at 3090 speed
- 2016-09-12 (pair of 2016-09-19, clarity 0.0): A 15,636 calls, B 0 calls still to do, 1.48 h at 3090 speed
- 2016-10-31 (MEDIUM, clarity 0.0): A 20,745 calls, B 0 calls still to do, 1.97 h at 3090 speed
- 2016-02-22 (pair of 2016-10-31, clarity 0.35): A 16,876 calls, B 0 calls still to do, 1.60 h at 3090 speed

### PLAN 2 "mixed"

The highest-clarity pairs are upgraded to 20% while the budget allows; the remaining pairs stay at 5%. Both weeks of a pair always use the same rate, and contrasts are only ever made within a pair, never across rates.

Predicted GPU time 12.1 h, 15.1 h with the 25% margin (usable budget 15.2 h for a 13:00 restart). If restarted Thu 13:00: finish ~Fri 04:06, slack 3.9 h before 08:00.

| Week | Group | Clarity | Paired week (gap) | Rate | A h | B h | A+B h (margin) |
|---|---|---|---|---|---|---|---|
| 2016-06-06 | HIGH | 4.25 | 2016-02-22 (15, nearest quiet, volume-matched) | 5% | 1.90 | 0.00 | 2.38 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-06-06 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-07-11 | MEDIUM | 0.35 | 2016-02-22 (20, nearest quiet, NOT volume-matched) | 5% | 0.78 | 0.00 | 0.97 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-07-11 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-07-18 | HIGH | 8.05 | 2016-02-22 (21, nearest quiet, volume-matched) | 5% | 1.76 | 0.00 | 2.20 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-07-18 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-07-25 | HIGH | 5.5 | 2016-02-22 (22, nearest quiet, volume-matched) | 5% | 2.08 | 0.00 | 2.60 |
| 2016-02-22 | baseline | 0.35 | pair of 2016-07-25 | 5% | 1.60 | 0.00 | 2.00 |
| 2016-09-05 | MEDIUM | 4.0 | 2016-08-15 (3, nearest quiet, volume-matched) | 5% | 1.31 | 0.00 | 1.63 |
| 2016-08-15 | baseline | 0.0 | pair of 2016-09-05 | 5% | 1.32 | 0.00 | 1.65 |
| 2016-09-26 | HIGH | 2.75 | 2016-08-15 (6, nearest quiet, volume-matched) | 5% | 1.35 | 0.00 | 1.69 |
| 2016-08-15 | baseline | 0.0 | pair of 2016-09-26 | 5% | 1.32 | 0.00 | 1.65 |

### PLAN 3 "full 20%"

Every selected pair at 20%. The priority-(1) minimum (2 HIGH + 2 MEDIUM pairs) costs 49.0 h, 61.3 h with the margin, which does NOT fit the 15.2 h budget (finish ~Sun 02:15 if restarted 13:00).

Predicted GPU time 11.8 h, 14.8 h with the 25% margin (usable budget 15.2 h for a 13:00 restart). If restarted Thu 13:00: finish ~Fri 03:48, slack 4.2 h before 08:00.

| Week | Group | Clarity | Paired week (gap) | Rate | A h | B h | A+B h (margin) |
|---|---|---|---|---|---|---|---|
| 2016-06-06 | HIGH | 4.25 | 2016-05-30 (1, t-1) | 20% | 5.72 | 0.90 | 8.28 |
| 2016-05-30 | baseline | 0.0 | pair of 2016-06-06 | 20% | 4.51 | 0.71 | 6.53 |

Colab overflow (lowest priority last):

- 2016-07-18 (HIGH, clarity 8.05): A 70,171 calls, B 52,901 calls still to do, 7.64 h at 3090 speed
- 2016-05-23 (pair of 2016-07-18, clarity 0.3): A 48,896 calls, B 38,339 calls still to do, 5.38 h at 3090 speed
- 2016-10-03 (HIGH, clarity 6.0): A 77,870 calls, B 57,867 calls still to do, 8.45 h at 3090 speed
- 2016-08-08 (pair of 2016-10-03, clarity 0.0): A 54,796 calls, B 42,681 calls still to do, 6.02 h at 3090 speed
- 2016-07-25 (HIGH, clarity 5.5): A 112,743 calls, B 85,553 calls still to do, 12.30 h at 3090 speed
- 2016-05-30 (pair of 2016-07-25, clarity 0.0): A 47,573 calls, B 36,942 calls still to do, 5.22 h at 3090 speed
- 2016-09-05 (MEDIUM, clarity 4.0): A 50,827 calls, B 39,364 calls still to do, 5.58 h at 3090 speed
- 2016-08-29 (pair of 2016-09-05, clarity 0.0): A 39,107 calls, B 30,617 calls still to do, 4.30 h at 3090 speed
- 2016-07-04 (MEDIUM, clarity 3.65): A 66,618 calls, B 52,011 calls still to do, 7.33 h at 3090 speed
- 2016-06-27 (pair of 2016-07-04, clarity 0.0): A 39,201 calls, B 30,449 calls still to do, 4.30 h at 3090 speed
- 2016-02-29 (HIGH, clarity 3.1): A 50,024 calls, B 38,372 calls still to do, 5.47 h at 3090 speed
- 2016-02-22 (pair of 2016-02-29, clarity 0.35): A 57,549 calls, B 43,568 calls still to do, 6.27 h at 3090 speed
- 2016-02-08 (HIGH, clarity 2.8): A 48,040 calls, B 37,241 calls still to do, 5.27 h at 3090 speed
- 2016-01-25 (pair of 2016-02-08, clarity 0.0): A 33,783 calls, B 26,221 calls still to do, 3.71 h at 3090 speed
- 2016-09-26 (HIGH, clarity 2.75): A 77,562 calls, B 60,689 calls still to do, 8.54 h at 3090 speed
- 2016-08-08 (pair of 2016-09-26, clarity 0.0): A 54,796 calls, B 42,681 calls still to do, 6.02 h at 3090 speed
- 2016-03-14 (MEDIUM, clarity 2.4): A 61,197 calls, B 47,498 calls still to do, 6.72 h at 3090 speed
- 2016-03-07 (pair of 2016-03-14, clarity 0.0): A 56,666 calls, B 43,732 calls still to do, 6.21 h at 3090 speed
- 2016-11-21 (MEDIUM, clarity 2.15): A 62,525 calls, B 49,500 calls still to do, 6.90 h at 3090 speed
- 2016-11-14 (pair of 2016-11-21, clarity 0.0): A 96,947 calls, B 76,577 calls still to do, 10.70 h at 3090 speed

### PLAN 4 "consecutive block" (5%): the primary plan if the research question is forecasting

RQ4 forecasts the change dP = P_t - P_(t-1) by rolling-origin out-of-sample error, so it needs an unbroken weekly series. Consecutive weeks cannot all be quiet, so the pair rules are relaxed here. Every block also needs Pipeline B's 5% labels, and those are already complete for all 51 weeks: a **Pipeline-B-only forecast is possible over the whole year now**. The block below adds Pipeline A.

Definitions: L weeks give L-1 values of dP. One-step-ahead pairs (predict dP_t from dP_(t-1)) = L-2. Rolling-origin test points with an initial training window of 8 = L-10.

| Block length | Best-clarity block | 3090 hours (margin) | dP values | one-step pairs | rolling test points |
|---|---|---|---|---|---|
| 8 | 2016-06-06 to 2016-07-25 | 10.5 (13.1) | 7 | 6 | 0 |
| 10 | 2016-07-04 to 2016-09-05 | 12.3 (15.3) | 9 | 8 | 0 |
| 12 | 2016-07-18 to 2016-10-03 | 16.3 (20.3) | 11 | 10 | 2 |
| 16 | 2016-07-04 to 2016-10-17 | 21.3 (26.6) | 15 | 14 | 6 |
| 20 | 2016-06-27 to 2016-11-07 | 27.9 (34.9) | 19 | 18 | 10 |
| 26 | 2016-05-30 to 2016-11-21 | 36.3 (45.4) | 25 | 24 | 16 |
| 51 | 2016-01-04 to 2016-12-19 | 64.8 (81.0) | 50 | 49 | 41 |

**3090 core (fits 15.2 h):** 11 consecutive weeks, 2016-01-04 to 2016-03-14, 10.9 h (13.7 h with margin). Finish ~Fri 02:40, slack 5.3 h. Weeks: 2016-01-04 (BASELINE), 2016-01-11 (BASELINE), 2016-01-18 (BASELINE), 2016-01-25 (BASELINE), 2016-02-01 (HIGH), 2016-02-08 (HIGH), 2016-02-15 (other), 2016-02-22 (BASELINE), 2016-02-29 (HIGH), 2016-03-07 (other), 2016-03-14 (MEDIUM).

**Colab overflow to reach 16 weeks (2016-01-04 to 2016-04-18):** 2016-03-21 A 14,306 calls / 1.35 h at 3090 speed; 2016-03-28 A 11,333 calls / 1.07 h at 3090 speed; 2016-04-04 A 10,306 calls / 0.98 h at 3090 speed; 2016-04-11 A 11,955 calls / 1.14 h at 3090 speed; 2016-04-18 A 9,937 calls / 0.94 h at 3090 speed.

**Is the test usable?** With the 8-week initial window, a block of 11 weeks gives 1 rolling test points. That is not a usable out-of-sample test. About 10 test points (a block of ~20 weeks) is the least I'd call usable. That needs Colab or more time. Pipeline B alone can already be tested over all 51 weeks.

Wild-card pair (week 2016-06-27 with 2016-02-22): 2.39 h at 5%. Add only if a plan leaves slack.

### PLAN 4b "autumn block": 5%, 2016-09-26 to 2016-11-07 (7 consecutive weeks, debates to election)

The brief asked for a block around the debates and the election. The script's PLAN 4 picked January to March (highest total clarity among the 11-week blocks that fit). This block is the autumn one:

| Week | Group | Clarity | Tier-1/2 events | A calls | A hours |
|---|---|---|---|---|---|
| 2016-09-26 | HIGH | 2.75 | First presidential debate (Hofstra University) | NYT reports Trump's 1995 $916 million loss on tax records | 14,268 | 1.35 |
| 2016-10-03 | HIGH | 6.0 | Washington Post publishes Access Hollywood tape of Trump | WikiLeaks begins releasing Podesta emails; DHS and DNI blame Russia for hacks | Second presidential debate (Washington University, St. Louis) | 14,837 | 1.41 |
| 2016-10-10 | other | 0.0 |  | 19,313 | 1.83 |
| 2016-10-17 | MEDIUM | 1.25 | Third presidential debate (UNLV) | 16,315 | 1.55 |
| 2016-10-24 | HIGH | 1.05 | Comey letter: FBI reviewing newly found emails related to Clinton | 12,611 | 1.19 |
| 2016-10-31 | MEDIUM | 0.0 | Comey tells Congress new emails do not change July conclusion | 20,745 | 1.97 |
| 2016-11-07 | HIGH | 3.5 | Election Day; Trump projected winner early Nov 9 | Anti-Trump protests begin in multiple cities | 28,254 | 2.68 |

- **Contents:** all three presidential debates, the VP debate and election week. Every event week's week-before is inside the block, so the before/after contrasts come with it.
- **Full setup:** 12.0 h, 15.0 h with the margin. That fits a 13:00 restart (finish ~Fri 04:00). It does not fit a start now: about 13.2 h usable at 15:30, and less once the labeller is implemented.
- **Without the stance thinking pass:** 6.0 h, 7.5 h with the margin. That fits a start as late as about 22:00. The cost is stance accuracy, about 73% with the pass and 64% without it (test half, random-200).

## Recommendation

**PLAN 4b, the autumn block (2016-09-26 to 2016-11-07) at 5%.** Run it with the full setup only if labelling can start by about 15:00, which is no longer possible. Otherwise run it without the stance thinking pass (7.5 h with margin).
1. No affordable block gives a usable forecasting (RQ4) test: blocks of 11 weeks or fewer give at most 1 rolling test point. Pipeline B alone already covers all 51 weeks at 5% for RQ4.
2. The pair plans at 5% are thin. Only 19 of 51 weeks pass the 200-per-direction rule, so the baselines sit 15-22 weeks from their events, and one baseline (2016-02-22) serves four pairs.
3. The autumn block holds the strongest events of the year (three debates, VP debate, election), each with its own week-before, in one unbroken run.
4. Plan 2 came out identical to Plan 1, because no pair could be upgraded to 20% within the budget. Plan 3 fits only 1 pair, and even the 2 HIGH + 2 MEDIUM minimum at 20% costs 49 h (61 h with margin). 20% needs Colab or a rented GPU.
5. Realistic start: the new labeller still has to be added to the labelling code and smoke-tested (about 1-2 h), so labelling starts around 17:00-17:30, not 13:00.

## Colab: comparability

- **Same setup or the labels are not comparable.** The Colab run must use exactly the same model (Qwen3.5-9B, bf16, HF snapshot c202236235762e1c871ad0ccb60c8ee5ba337b9a), the same engine settings (vLLM 0.34, temperature 0, seed 0), the same prompts (results/llm/prompt_drafts/PROMPTS_IN_USE.md), 1,200-character truncation, the same output constraints and the same thinking settings (A2: 256-token budget).
- **It may not fit.** In bf16 the 9B weights are about 19 GB, so they do not fit a 16 GB T4. It needs an L4 (24 GB, tight) or an A100.
- **Check agreement.** Label the same fixed overlap sample of about 200 items on both machines and compare before mixing the two sets.
- **Speed.** Colab speed is unknown: use the 3090 hours listed above to scale once it is measured.

## Step 4: how to run a chosen week list (information only, nothing changed)

- **No week filter exists today.** `scripts/llm/run_extraction.py` has no week option: it selects every week of the chosen sampling rate (`--rate`) and processes threads in the same random order in every week. Restricting to a week list needs a small new `--weeks` option, about 5 lines: filter the loaded edges by week before selection.
- **The new labeller is not yet in that script.** It needs the A1 stance+affect call, the A2 thinking pass on side comments, the A3 agreement call and the keyed/regex outputs. Then a smoke test on about 200 comments. Rough guess: 1-2 hours of work.
- **Finished work is reused.** The store is keyed by pair text hash and prompt version, so a relaunch skips finished pairs. Pipeline B v2 rows at 5% are reused as they are.
- **Restart overhead is small.** About 2 minutes to start the vLLM server (already running), and a few minutes to load and select the edges.
- **Nothing to stop.** No chain is running, so nothing has to be stopped.

## Caveats

- **Speed variation.** Speeds are from 1,000 random 5% comments; busy weeks have longer threads and may run a little slower.
- **Thinking share.** The share sent to the stance thinking pass (31%) varies by week.
- **Plan search.** Pair plans are a small search: the best 2 HIGH + 2 MEDIUM among the top 8 of each, then a greedy fill by clarity. Shared baseline weeks are counted once.
- **Rating rule.** The clarity rule and its weights are judgement calls, stated above.