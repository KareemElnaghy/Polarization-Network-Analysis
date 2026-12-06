# Spec curve C and B: implementation note (POST-FREEZE, EXPLORATORY). Written Sun 6 Dec 2026 13:25 Cairo (4080 clock), BEFORE any C or B specification was scored.
Implements RULES.md (incl. the 6 Dec amendment). Nothing here is tuned; no result has been looked at. Every specification that runs is reported. B numbers are exploratory (reliability < .5).

## 1. p_neutral (amendment point 6): RECOVERABLE
The edge cache `~/sna_final/gcn_c_v2/cache/{5pct,20pct}/edges_<week>.parquet` has no p_neutral, but it was built (gcn_prep.py) as the rows of the B reply table
`~/analysis_v3/rq3_{5,20}pct/edges/replies.parquet` (comment_id deduplicated, filtered by week, order kept). Checked on all 51 weeks of both sizes: row counts equal, and
`p_agree - p_disagree` equals the cached `w` EXACTLY (max abs difference 0); the tables have no duplicate comment_id. So p_neutral is joined by position. F1 is DEFINED for B and C; 24 distinct specs per pipeline and size.

## 2. Specifications (24 per pipeline/size; fixed run order F2, F3, F4, F5, F1 lexicographic, first level first; baseline first)
Spec id = F2{s soft|h hard}_F3{e every user equal = pair MEAN | a activity = pair SUM}_F4{n none | s shrink n/(n+2)}_F5{n none | t trim top 1% threads}_F1{1|2}. Hard x F1 level 2 is the same as level 1 and is not run (F2h always F1 level 1).
- B: reply value level 1 (current, baseline) = (p_agree - p_disagree) * (1 - p_neutral) (= rq3.core arm llm_cont); level 2 = p_agree - p_disagree (p_neutral set to 0). Hard = sign of the level-1 value, zero stays zero.
- C: the stored side maps were fitted on edge weight w = p_agree - p_disagree, so the "current" weight of C (level 1, needed for the identity gate) is w with NO neutral factor; level 2 for C is the other construct, w * (1 - p_neutral). Level labels are therefore "current weight" vs "other", and for C the neutral factor is switched ON in level 2 (opposite direction to B). Hard = sign(w). Stated here so the C/B figures are not misread.
- n for shrinkage = number of retained replies of the user pair (pair count after selection); pair weight multiplied by n/(n+2).
- F5 trimming: on the pipeline's own sampled replies of the week, thread size = distinct users (source and target) per link_id; threads ranked by size descending (ties by link_id), the first ceil(1% x number of threads) removed together with all their replies. Order of operations: trim, then panel/label selection, then value/weights, then graph. (Sample-based thread sizes: the edge caches carry no full-thread sizes.)
- Graph: undirected user pairs, self-loops dropped, giant component of the retained replies, zero-weight pairs kept (rq3.core.topology/pair_weights for B; same logic for C pair graph as gcn_eval.pair_graph, extended with sum/count).

## 3. Targets
T0 package column; T1 residual of rank(T0) on rank(left share) and rank(log reply volume) (regression_control.csv, OLS over the 51 weeks); T2 and T3 from `D:\SNA_final\speccurve\targets_weekly.csv` (recomputed GT; T0 recomputed vs package rho .996). T0 and T1 use the unrestricted pipeline reply set ("base" input).
- T2 panel: the 26-of-51-weeks panel (4,399 users). Floor check done on the pipelines' own sampled reply sets (both ends in the panel): minimum replies per week 5%: 303, 20%: 1,142 (>= 200 in every week; at 13 weeks: 673 / 2,511). So the 26-week panel is used for B 5%, B 20%, C 5%, C 20% and T2 is kept for all. Pipeline scores use only replies with both ends in the panel.
- T3: pi = (.712, .288) = year-average share of replies sent by authors with GT side 0 / 1 (side 0 = left/Dem). Weeks need >= 30 labelled authors per side (GT table, unique sources): all 51 weeks pass. Pipeline: replies from authors without a GT side are dropped; the rest get weight c_s = pi_s / (week share of side s among the retained labelled replies); reply value multiplied by c_s before pair aggregation (so for hard weights: sign, then c).
- Spearman on levels, weeks with both values, moving-block bootstrap (rq3.stats.block_boot, block 4, 5,000 draws, seed 0), 95% CI. "CI excludes 0" = interval does not contain 0.

## 4. C (5% and 20%, chosen config, S1, signed variant)
Side maps NOT refit: the "full" (completed) side map of the signed cell `C_signed__...` of the chosen config (chosen.json: train_id, hidden/layers/dropout/weight/label trick) from `~/sna_final/gcn_c_v2/out/<size>/`; S1 = 1 - sum(x*max(w,0) + (1-x)*max(-w,0)) / sum|w| over the giant-component pairs (as gcn_eval.scores). Panel/side joins through the node `uid` (sha1 of the user name) of nodes_<week>.parquet.
Identity gate (before anything else is reported): the baseline spec (F2s F3e F4n F5n F1-current) must reproduce the stored S1 of the signed variant in weekly_scores_<size>.csv for all 51 weeks (max abs difference < 1e-4: the side maps are stored as float32, gcn_eval itself asserts the same 1e-4) and the same rho with each target (to 3 decimals). If it fails, no other C spec is reported until explained.

## 5. B (5% first, then 20%)
Score P_B = 1 - F_obs / mean F_null (rq3.core.score_signed, with_eig False), frustration seed 0, null seed `stable_seed("null", week, "llm_cont")` (the same seed as the RQ III run; one null seed; the R=5 null is the first 5 of the same permutation stream).
- Baseline spec: R = 20 shuffles and restarts = 10, exactly as the RQ III point run (identity gate: the 51 P_B values must match `weekly/week=*/point__llm_cont.parquet` of the RQ III run, max abs difference < 1e-9, else no other B spec is reported). The baseline is also run with R = 5 twice, restarts 3 and restarts 10, on the base input, so the R effect and the restarts effect are visible (listed as extra rows `BASE_R5_r3`, `BASE_R5_r10`; they are not part of the 24).
- Every other spec: R = 5 shuffles, 3 restarts; effect sizes only, no p-values.
- Inputs per spec: base (T0, T1), panel (T2), post-stratified (T3): 3 solves per spec and week. T1 shares the base input.
- B 20%: same procedure in the run order above; launch of new specs stops at Sun 21:30; unfinished specs are listed as not run (a spec counts as run only if all its inputs/weeks are complete).
- Compute: up to 14 worker processes on the 4080, one thread each (numba/BLAS threads 1), niceness 10.

## 6. Outputs (per pipeline: C -> D:\SNA_final\speccurve\C\ ; B5 ; B20; copies of small outputs in results/postfreeze_summaries/speccurve_{C,B5,B20}/)
full csv (every spec x target: rho, CI, n weeks), summary table (share of CIs excluding 0, median rho, range, overall and per target), figure sorted by rho with CI band and a panel of which levels are on (one figure per target group), all tagged "post-freeze, exploratory". No headline from the best spec. Progress in `D:\SNA_final\speccurve\PROGRESS.md`.
