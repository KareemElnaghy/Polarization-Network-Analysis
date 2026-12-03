# Digest of the overnight work, tables only (post-freeze, exploratory; GT package sha e298552ea126, unchanged)

Written Wed 2 Dec 2026 evening. Sources: `D:\SNA_final\reports\METHODS_FACTS.md` (W2), `timescale\REPORT.md` (W6), `rq2_structure\REPORT.md` (W4 layer 1), `silver\REPORT.md` (W7). Every B-based number is exploratory (no B variant reaches split-half reliability 0.5).

## 1. Aggregation inventory (METHODS_FACTS section 5)

| step | current choice | file:line | alternatives |
|---|---|---|---|
| comment to user stance (A) | none: each comment's own call is scored; no user-level stance | `chowdhury.py:25-31` | user majority / probability over the week; confidence-weighted |
| A stance used | A2 (thinking pass) where present, else A1 | `PLAN_FROZEN_RQ124.md` | A1 only (`P_A_oneshot`); thinking pass for all |
| user to week (B) | weekly graph; a user pair's weight = mean of its reply weights | `structural.py:10-22` | sum; count-weighted; weight by (1 - p_neutral) (already inside w); shrink low-activity users |
| reply to week (A) | reply edge score; conversation = mean over its edges; week = mean over conversations (every conversation equal) | `chowdhury.py:56-74` | edge-weighted mean (`P_A_edge`); weight by thread size; trim top 1% of threads |
| edge weight (B) | soft: (p_agree - p_disagree)(1 - p_neutral) | `sign_inference.py:6` | hard sign (`llm_bin`, neutral dropped); VADER sign |
| "no side" | A: edge not scored (about 75% of stance calls); B: no sides exist | `chowdhury.py:41-53` | impute neutral; report share dropped |
| graph support | giant component only | `structural.py:25` | all components; top-k components |
| null for P_B | sign shuffle, R = 20 (10 in thinned runs) | `structural.py:43, 82-93` | maximum-spanning-forest capacity (paper P_w); rewiring |
| thread weighting (GT1) | weight proportional to labelled users in the thread (variant b) | `GT1_EXPLAINED.md` | equal weight; square-root weight (both in the package) |
| GT vote aggregation | plain mean per direction, pooled over both subreddits; two author sides equal | `docs/rq_writeup.md:56-64` | per subreddit; volume-weighted; same-thread or same-user demeaning |
| composition | not adjusted in the main results; partial correlation on left share + volume as secondary | `docs/rq_writeup.md`; `eval/metrics.py:22` | post-stratify to a fixed Dem/Rep mix; fixed panel |
| window | Monday-start week; 2- and 4-week windows descriptive; GT window = reply-count-weighted mean of weekly GT | `PLAN_FROZEN_RQ124.md` | rescore from pooled replies (W6) |
| heavy posters | more than 500 replies a week: unlabelled | `config/labels.yaml:9` | cap each user's contribution |
| edge sample | thread-level sample (1, 5, 20%); min activity k = 3 once; top 25 subreddits | `config/prep_jobs.yaml:95-104` | user-level sampling |

Not implemented anywhere: empirical-Bayes shrinkage of low-activity users, confidence weighting of A, trimming the top 1% of threads (done only for GT1), post-stratification.

## 2. LLM setup for the report

| | Pipeline A (Chowdhury) | Pipeline B (Guo) |
|---|---|---|
| model | Qwen3.5-9B | Qwen3.5-9B, snapshot c202236235762e1c871ad0ccb60c8ee5ba337b9a |
| precision, machine | fp8, RTX 4080, native Ubuntu, port 8100 | bf16 (16-bit), RTX 3090, WSL2, port 8000 |
| engine | vLLM 0.34; KV 2 GiB, 64 sequences; 250 W cap | vLLM 0.34.0; max length 4096, KV 3.5 GiB, 128 sequences, prefix caching |
| decoding | temperature 0, seed 0; A1 max 30 tokens, A3 max 10; logprobs top 10; thinking off for A1 and A3 | temperature 0, seed 0; top_p not set; max 60 tokens; top logprobs 10; JSON schema enforced |
| text limit | 1,200 characters per comment | 1,200 characters, parent and reply |
| thinking pass | A2 stance second look: prefilled think block, budget 256 tokens, then forced stance JSON (40 tokens) | none |
| label schema | A1 stance (democratic / republican / dont_know) + affect (yes / no / dont_know); A2 stance; A3 agreement (yes / no / dont_know) | agreement (agree / neutral / disagree), emotional charge, hostility, personal attack; probabilities from logprobs of the first field |
| calls per item | A1 every comment; A2 for comments A1 put on a side; A3 every reply pair | one per reply pair |
| parse failures | 1 of 2.83 M (A1), 0 of 0.79 M (A2), 1 of 2.52 M (A3); over-long prompts recorded as too_long | 0 retries in all three stores; 0 invalid answers |
| rows at 01:45 on 2 Dec | A1 2,829,937; A2 792,044; A3 2,517,733 (total 6.14 M; 21.8 M, 210.1 M and 10.4 M tokens) | full-week store 3,688,180 (87.6 M tokens); 20% store 2,246,225 (53.4 M); 5% bf16 617,040 |
| mean latency | 2.1 s (A1), 22.6 s (A2), 1.45 s (A3) | 4.1 s |
| throughput | about 12.7 calls/s on each of A1 and A3, 0.69/s on A2 | 15 calls/s (11 since 21:00 today) |
| GPU-hours (estimated, my arithmetic from status files; not logged) | not computed | about 67 (full weeks) + 41 (20%) + 11 (5%), estimated |

| A one-shot (A1) vs thinking (A2), stance | value |
|---|---|
| accuracy against the model-drafted reference, 100 items | one-shot 63%, thinking 74% (quality check: 62% one-shot) |
| A2 changed the side on | 29.7% of the sided items it re-checked |
| on items A2 flipped, correct | A1 53.7%, A2 46.3% |
| label mix, one-shot (Dem / Rep / no side) | 25.1% / 3.3% / 71.6% |
| label mix, final (A2 where present) | 15.2% / 9.4% / 75.4% |
| other accuracy against the model-drafted reference | A affect 94%, A agreement 70%, B agreement 59% (rough) |
| fp8 vs 16-bit | labels differ (check failed), accuracy on model-drafted reference labels the same; cross-machine fp8 stance agreement 91.7% |

### A3 vs B agreement, same 617,567 reply pairs (5% edge set; rows A3, columns B; mapping yes = agree, no = disagree, dont_know = neutral)

| A3 \ B | agree | disagree | neutral | total |
|---|---|---|---|---|
| yes | 82,713 | 43,253 | 5,292 | 131,258 |
| no | 112,544 | 293,369 | 57,406 | 463,319 |
| dont_know | 6,310 | 1,893 | 14,787 | 22,990 |

Agreement rate 0.633 (390,869 of 617,567); Cohen's kappa 0.287; decisive pairs only (yes/no vs agree/disagree): agreement 0.707, kappa 0.319. Caveats: different prompts and categories, fp8 (4080) vs 16-bit (3090) models, B labels are the 16-bit replies store. Self-consistency (re-label with a new seed and a paraphrased prompt) is planned for the Friday GPU slot.

## 3. Timescale (W6): Spearman with the vote ground truth, block-bootstrap 95% CI, split-half reliability

| window | score | n | rho [95% CI] | reliability (Spearman-Brown) |
|---|---|---|---|---|
| weekly | A 5% | 51 | +0.50 [+0.13, +0.68] | 0.87 |
| weekly | B 5% | 51 | -0.05 [-0.42, +0.25] | 0.09 |
| weekly | B 20% | 51 | +0.32 [-0.04, +0.51] | 0.18 |
| biweekly | A 5% | 25 | +0.54 [+0.10, +0.74] | 0.93 |
| biweekly | B 5%, B 20% | 25 | not computed (time limit) | not measured |
| monthly | A 5% | 12 | +0.73 [-0.08, +0.94] | 0.95 |
| monthly | B 5% | 12 | +0.29 [-0.47, +0.75] | -0.43 (3 seeds; per seed -0.64, +0.29, -0.18) |
| monthly | B 20% | 12 | +0.67 [+0.00, +0.88] | 0.74 (2 seeds; split-half r +0.61, +0.56) |

| persistence comparison (MAE ratio, above 1 = worse than persistence) | origins | A | A + B |
|---|---|---|---|
| biweekly | 16 | 1.05 | not computed |
| monthly | 5 | 1.09 | 1.30 |

Month-over-month changes against the change in the vote ground truth (n = 11): A 5% +0.15 (p 0.67), B 5% -0.10 (p 0.77), B 20% +0.23 (p 0.50). Rule fixed in advance: **no clear improvement shown**; A rises too, so the gain is not specific to B. Window P_B used 3 sign shuffles instead of 20. Monthly reliability: thread split-half as for weekly, but 5 sign shuffles, 10 restarts, 3 seeds at 5% and 2 at 20% (fewer than weekly), n = 12 months, so noisy; at 5% the halves do not agree (negative), at 20% they do (0.74), the first B variant above 0.5 on any window. Biweekly B not computed.

## 4. Structure descriptors as moderators (W4 layer 1): error of each score against the vote ground truth, by descriptor

72 tests (descriptor x score x size), 0 pass the Benjamini-Hochberg 5% threshold; 6 have raw p < 0.05. The ten smallest:

| error of | size | descriptor | rho | raw p | error, low tertile | error, high tertile | q (BH) |
|---|---|---|---|---|---|---|---|
| C signed (old) | 5% | side homophily | -0.33 | 0.018 | 0.31 | 0.16 | 0.48 |
| B | 20% | balanced-triangle share | -0.32 | 0.022 | 0.40 | 0.20 | 0.48 |
| B | 20% | nodes | +0.30 | 0.031 | 0.20 | 0.32 | 0.48 |
| C signed (old) | 5% | cross-side negative share | +0.30 | 0.033 | 0.15 | 0.25 | 0.48 |
| B | 20% | average clustering | -0.30 | 0.034 | 0.34 | 0.17 | 0.48 |
| B | 20% | density | -0.28 | 0.043 | 0.29 | 0.20 | 0.52 |
| B | 20% | edges | +0.27 | 0.053 | 0.23 | 0.34 | 0.55 |
| B | 20% | replies | +0.25 | 0.080 | 0.22 | 0.34 | 0.71 |
| B | 20% | degree assortativity | +0.24 | 0.088 | 0.20 | 0.34 | 0.71 |
| B | 20% | triangles | +0.23 | 0.105 | 0.25 | 0.32 | 0.72 |

Median descriptors: 5%: 11,973 replies, 4,220 nodes, density 0.0008, global clustering 0.026, side homophily 0.54, negative share within sides 0.55, across sides 0.70. 20%: 48,612 replies, 11,576 nodes, clustering 0.017, homophily 0.55, 0.56 within, 0.65 across. Sides come from A's 5% labels (low coverage: 39% of nodes at 5%, 10% at 20%). Layer 3 (synthetic signed block model) was not started.

## 5. Silver check (W7): A's sides against posting in partisan subreddits

Silver set: 79,653 Republican, 35,299 Democratic users (at least 5 comments in one party's subreddits, none in the other's).

| A version | level | n | coverage | accuracy [95% CI] | majority baseline | recall Dem / Rep | precision Dem / Rep |
|---|---|---|---|---|---|---|---|
| final (with thinking pass) | comments | 164,965 | 25.8% | 0.676 | 0.637 | 0.729 / 0.583 | 0.754 / 0.551 |
| final | users with an A side | 4,816 | | 0.764 [0.752, 0.776] | 0.582 | | |
| one-shot | comments | 164,965 | 28.8% | 0.649 | 0.638 | 0.916 / 0.178 | 0.663 / 0.546 |
| one-shot | users with an A side | 5,745 | | 0.611 [0.599, 0.624] | 0.584 | | |

Confusion matrix, final, users (rows silver, columns A):

| silver \ A | Democratic | Republican |
|---|---|---|
| Democratic | 2,366 | 439 |
| Republican | 697 | 1,314 |

Confusion matrix, final, comments:

| silver \ A | Democratic | don't know | Republican |
|---|---|---|---|
| Democratic | 19,764 | 79,430 | 7,333 |
| Republican | 6,431 | 43,018 | 8,989 |

Caveat: subreddit membership is not stance, and silver shares GT1's side definition, so this checks A against that definition, not against true stance.
