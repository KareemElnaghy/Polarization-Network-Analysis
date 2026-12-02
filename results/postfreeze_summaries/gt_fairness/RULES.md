# Vote ground-truth fairness audit. POST-FREEZE, EXPLORATORY. RULES (written Wed 2 Dec ~16:25, before any audit number was computed)

Question: is `gt2_vote_polarization` a fair test for BOTH a text pipeline (A) and a structure pipeline (B / C)? Package e298552ea126, read-only.
Windows host, CPU only, BELOW_NORMAL, at most 2 threads. Code in the repo: `results/postfreeze_summaries/gt_fairness/code/`.

Known before computing (from W2 METHODS_FACTS item 4 and the ground-truth notes, so check 1 is not open): the vote ground truth uses no LLM
output, but it DOES use user side labels (from party-tagged supporter-subreddit posting) and parent-reply pairs. The request's premise of "no side
labels and no reply-network edges" is therefore expected to be only partly true; it is reported as found.

## Checks
1. Inputs: one table, vote GT vs A vs B vs C, with code references.
2. Composition: Spearman of the vote GT with weekly left share and with log reply volume (package `regression_control.csv`), levels and first
   differences, moving-block bootstrap CI (block 4, 5,000). Residual vote GT = residual of rank(GT) on rank(left share) and rank(log volume)
   (OLS, 51 weeks). Scores against raw and residual: P_A (5%), P_B llm_cont (5%, 20%), P_B llm_bin, Pipeline C (W3 5%; v2 S1 when available).
   For each: Spearman + CI, and circular-shift delta vs P_A. **Rule:** "the raw test favours composition-tracking scores" is stated if P_A's
   advantage over a network score is positive on the raw GT and, on the residual, its point difference is <= 0 or less than a quarter of the raw
   difference. The residual removes only these two controls.
3. Structure: Spearman of the vote GT (raw and residual) with the W4 weekly descriptors (cross-side disagreement share, side homophily,
   discordant-ally share, density, clustering), 5% and, where present, 20% descriptors; block-bootstrap CI. W4's sides and signs come from B/A
   labels as defined there; their definitions are copied into the report. Many correlations: no single one is treated as a test; BH q over the
   family is shown.
4. Mechanism: from the GT's own reply table, weekly mean vote value of cross-side and of same-side replies (the two parts of the gap, authors'
   sides weighted equally, as in the GT), each with its correlation with the total in levels and first differences; variance share of each in the
   raw gap. The same split with silver sides (W7 rule) where both users have one, as a sensitivity.
5. Events: restate the ground truth's own tier-1 results from the final event table (`D:\SNA_gt\crossside\event_tests.csv`, family C0_gt2_v4),
   naming signed (primary) and absolute versions separately.

## Verdict
One line per check: favours A / favours B / neutral, then one overall sentence. "Favours" means the check shows a property of the GT that gives
one pipeline family an advantage for reasons other than measuring polarization better. Modest wording; reported whichever way it goes.
