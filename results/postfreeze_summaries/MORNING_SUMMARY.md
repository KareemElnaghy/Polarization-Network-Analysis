# Morning summary, Wed 2 Dec 2026 (written 11:45 Cairo). Everything below is post-freeze, exploratory; frozen results unchanged.
Terms: P_A = score from comment text; P_B = score from the signed reply network (agree/disagree); P_C = new combined score (graph neural network, GNN);
GT = ground truth; primary GT = vote polarization; rho = Spearman rank correlation over weeks (1 = same order, 0 = none).

| Task | Status | Headline | Folder (D:\SNA_final\) |
|---|---|---|---|
| W1 status pull | done | A 20% 38/53 and B full 16 weeks at 01:20; the 20% gain of P_B looks real, not luck | reports/STATUS_0202.md |
| W2 methods facts | done | GT user sides come from posting in partisan subreddits, not from the LLM | reports/METHODS_FACTS.md |
| W3 GNN Pipeline C, 5% | done (scoring rerun late) | Null: P_C is not better than P_A; the graph adds nothing | gcn_c/ |
| W3 20% preparation | partly done | 38 weeks prepared; about 1.9 CPU hours estimated for the main design; 20% scoring script still to adapt | gcn_c/ |
| W4 network structure | layer 1 done, layer 3 not started | No structure measure explains score errors after multiple-testing correction | rq2_structure/ |
| W5 perturbing graphs | not started | No time | |
| W6 two-week / monthly windows | partly done | Monthly correlations are higher but 12 months cannot show a clear improvement | timescale/ |
| W7 check of A's user sides | done | Agrees with posting-based sides well above guessing at user level | silver/ |
| W8 human-validation sheets | done | Two sheets of 150 rows, 30 shared; key kept separate | human_val/ |
| Sentiment version of B (separate job) | running | No results yet; first 5% table expected about 13:00 | repo results/sentiment_B_e298552ea126/ |

## W3 detail (51 weeks, primary GT, weekly levels)
- rho: P_C (signed graph) 0.52, P_A 0.50, P_B -0.05. P_C minus P_A = +0.02, 95% interval -0.03 to 0.13, circular-shift test p = 0.59. By the rule written beforehand: not better.
- Without the graph 0.523, graph without signs 0.525, signs scrambled 0.525, signs from a sentiment lexicon (VADER) 0.523. All 24 design variants: 0.518 to 0.525.
- Controlling for left-leaning share and reply volume: P_C -0.11, P_A -0.16. The level agreement mostly reflects who posts.
- Second GT (thread segregation, gt1_excess): P_C -0.61, P_A -0.63, P_B 0.21.
- Predicting a held-out user's side: accuracy about 0.65-0.67, AUC about 0.63 (AUC 0.5 = guessing).
## W4, W6, W7 detail
- W4: descriptors for 51 weeks at 5% and at 20% plus 17 full weeks; 72 tests, 0 survive correction (6 raw p < 0.05). User sides cover few users.
- W6: P_B vs primary GT, weekly to monthly: 5% -0.05 to 0.29; 20% 0.32 to 0.67 (lower interval bound about 0.00). P_A 0.50 to 0.73. n = 12. Month-to-month changes: no clear association. Not reached: two-week P_B, P_B split-half reliability; P_B used 3 shuffles instead of 20.
- W7: comments (26% get a side): accuracy 0.68 vs 0.64 for always guessing the majority. Users: 0.76 (0.75-0.78) vs 0.58. The reference sides share the definition used by one GT, so this is not a test of true stance.

## What failed or was cut
- W3 scoring failed 03:40-06:55 on a missing data column and was only noticed at 10:38; one-line fix, rescored without retraining.
- W4, W6 and W7 never launched overnight (empty script, waiting step never fired); found 10:38, run in a shortened form.
- Full-size labelling store (Pipeline B) damaged at 02:16; about 80 minutes of labelling not saved; recovered (6,158 rows re-labelled automatically), finished weeks intact, restarted 06:11.
- W5 and the W4 synthetic check were not started.

## Decisions made without asking
- Disk D: was already under the 50 GB limit: heavy work ran on the Linux machine, only small outputs on D:; stop limit set to 30 GB (later instruction).
- New separate Python environment on the Linux machine (approved); at most one new job per machine at a time.
- Added a separate health monitor (every 10 minutes) and a rule to judge jobs by their output files, after the misses above.

## Machine health
Linux machine (4080): peak load 20.9 of 32, CPU 80 C, GPU 62 C. Windows machine: CPU reached 100% at times, GPU up to 78 C. One automatic pause (W6, 11:28, labelling slowed). No overheating, D: never under the 30 GB limit.

## Commits (branch postfreeze-final, not pushed; written Wed 2 Dec ~12:00)
- d3e366a Ignore bulk, private and local files for the post-freeze branch
- 7b5096f Labelling: Pipeline A and B week chains, post-freeze order and cutoff, B store writer halts on failure, salvage script
- d41e7b1 Quantization check: scripts and summary
- 13dcb72 Cross-side analyses: code and summaries
- 1e7c16f Event check: code and summaries
- d35b4d1 Ground-truth review and GT2 variants: code and summaries
- 9813aa7 Modularity: code and summaries
- af77705 Sentiment suite: code and summaries
- 056f2ef Final figures script
- 36faab3 RQ III size test: summaries (post-freeze, exploratory)
- 3b6f39e Sentiment version of Pipeline B: code and preliminary summaries (post-freeze, exploratory)
- 8bd2c9f W1 status pull: summary
- ea27d50 W2 methods facts and prompts
- 0cf8702 W3 graph neural network Pipeline C at 5%: code, rules and summaries (post-freeze, exploratory)
- 647b2d2 W4 network structure descriptors: code and summaries (post-freeze, exploratory)
- 43b7d68 W6 longer time windows: code and summaries (post-freeze, exploratory)
- 182e95b W7 silver-label check of user sides: code and summaries (post-freeze, exploratory)
- 798cc68 W8 human-validation sheets: code and instructions (sheets and key not included)
- f5de1a0 Watchdogs, scheduler log, incremental watcher, health monitor and restart scripts
- 3b09ace Docs: write-up, slide notes, handoffs, supervisor roster
- Left out on purpose: 327 archive/ deletions, data, raw labels, caches, weights, environments, logs, PDFs, validation sheets and key, config/ changes, results/llm drafts. No file named DIAGNOSIS was found.
