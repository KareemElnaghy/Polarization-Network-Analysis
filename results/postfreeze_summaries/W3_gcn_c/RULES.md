# W3 Pipeline C as a signed GCN, 5% development set. POST-FREEZE, EXPLORATORY, NOT PART OF THE FROZEN RESULTS.
GT package: sha256 prefix e298552ea126 (D:\SNA_gt\final; copy ~/analysis_v3/rq124_5pct/inputs/gt_final/e298552ea126, read-only). Written 2026-12-02 before any model was fitted.
Environments: torch stage = ~/sna_final/venv (new, approved); data/evaluation stages = existing ~/analysis_v3/rq124_5pct/.venv (used read-only, no installs). Code reused unchanged: rq124.a_adapter / chowdhury.py (Table 1), rq124.common, rq124.gtpkg, rq124.evaluate (delta_block, rq4_one), rq124.stats2, rq124.partial_controls, rq3.stats.

## Inputs (5% only)
- A: frozen final snapshot pipelineA_5pct_final_20261128_024702.sqlite (sha256 af9010..0e43c) via the rq124 labels cache. Comment stance = A2 thinking stance where an ok A2 row exists, else A1 (the "final" P_A convention); affect = A1; agreement = A3.
- B: ~/analysis_v3/rq3_5pct/edges/replies.parquet (p_agree, p_neutral, p_disagree, f_agreement, vader). This is the vLLM bf16 B 5% store (labels/b_v2_bf16.parquet, export of the WSL extractions.sqlite) on which the P_B 5% results (RQ III, RQ I) were scored. It is NOT the Windows data/llm/extractions.sqlite (Ollama Q4_K_M, a different older run). FLAG: chosen to stay comparable with P_B.
- Edge set: the 617,567 5% reply edges. The 51 full weeks are scored; 2015-12-28 and 2016-12-26 are in the graphs only.

## Graph, per week (node = user-week)
- Nodes: users who author a reply or a parent in the week. Edge = reply, between the reply author (source) and the parent author (target).
- Edge weight per user pair: w = sum over their replies (both directions) of (p_agree - p_disagree) from B. A+ has pairs with w>0 (weight w), A- pairs with w<0 (weight |w|). A+ gets self-loops. Both symmetric-normalised, D^-1/2 (.) D^-1/2, with their own degrees (+eps).
- Features (A only; no GT, no B): A one-shot (A1) share of the user-week comments labelled Dem / Rep / dont_know, share with a side, share affect=yes (A1), share agreement=yes among known A3 on the user-week replies, log(1+comments), log(1+degree). Standardised on training folds only.
- Target: the user-week final A side (A2 thinking stance where present, else A1), majority over the user-week comments that have Dem/Rep. Users with none are unlabelled.
- LIMITATION stated up front: the features hold the A1 one-shot side of the same comments the target is derived from (A2 is only run where A1 gave a side), so a text-only model reaches high accuracy by construction. The informative quantities are the gain of the graph variants over C_mlp and the P_C differences, not absolute accuracy. GT sides (GT1, cross-side, M2, GT2) come from posting in partisan subreddits, not from A, so training on A sides is not circular with the GTs; no posting-based feature is used anywhere.
- Model: 2-layer signed GCN in plain torch: h1 = ReLU(X W0 + A+hat X W+ + A-hat X W-), h2 the same on h1, linear head -> p(Rep). Hidden 32, dropout 0.5, Adam lr 0.01, weight decay 5e-4, early stopping on a 10% validation split of the training labels (patience 20), max 200 epochs. One model shared by all weeks. 5 seeds x 5 folds.
- Folds: labelled user-weeks assigned to 5 folds within each week (seeded shuffle, round robin). Out-of-fold probabilities for labelled nodes; mean over folds and seeds for unlabelled nodes. Held-out accuracy and AUC per week and overall are reported.

## Variants (same features, seeds, folds)
C_mlp (A+hat = A-hat = 0, text only), C_unsigned (|w| as one positive adjacency), C_signed (PRIMARY), C_shuffled (B weights permuted among edges within the week, seed 20261202), C_vader (w = vader compound, the existing vader_cont arm; complete for all 617,567 edges).

## Score P_C
For each reply edge with A affect (A1 reply/parent; either yes -> true, both no -> false) and A3 agreement known (same drop rule as P_A for these two), the relation is soft: p_opp = ps(1-pt) + (1-ps)pt, ps and pt = GCN p(Rep) of the source and target user-weeks. Edge score = p_opp * T[opposite, affect, agree] + (1-p_opp) * T[same, affect, agree] with the chowdhury TABLE. P_A aggregation unchanged: mean over conversations (week, link_id) of the mean edge score, then the weekly mean. Consequence: edges whose stance was dont_know in A are now scored when affect and agreement are known; coverage is reported. Secondary C_hard (sides = p>0.5). Identity check asserted: with ps, pt replaced by A's own hard sides the code reproduces chowdhury P_A. Also (a) standardised distance between the Dem and Rep centroids of the second-layer embedding (seed 0, fold 0 model; C_signed and C_mlp), (b) signed cross-side score = share of negative weight among cross-side edges minus among within-side edges (predicted hard sides), per week.

## Evaluation (reusing pipeline_c.py / evaluate.py code, no new choices)
Primary GT = package primary (vote); structure primary gt1_excess; all roles reported. Weekly levels primary; first differences; circular-shift p; plain and left-share + log-volume partial Spearman with block-bootstrap CIs (block 4, 5,000); split-half reliability by thread (seeds 0-4, Spearman-Brown); RQ I style deltas vs P_A and vs P_B[llm_cont] with CI and circular-shift p; RQ IV one-step forecasts (C-only vs persistence, A+C vs A-only, DM-HLN); H2a analogue. 51 full weeks.

## PRE-REGISTERED DECISION RULE
C_signed counts as better than A only if rho(C_signed, GT_primary) - rho(P_A, GT_primary) > 0 AND the circular-shift p (two-sided, delta_block) < 0.05 on the primary GT. Otherwise the result is a NULL. The ablation order mlp -> unsigned -> signed -> shuffled (and vader) says what graph structure and sign quality add. Every variant and every failure is reported.

## 20% (confirmation set)
Tonight only preparation: graphs and node features cached for weeks where A 20% and B 20% are both complete, one week timed on CPU, and a launcher (design config file, --device cpu|cuda, picks up new A 20% weeks). NO model fitting or scoring on 20%, no look at 20% results. The design is fixed in RULES_20pct.md only after the 5% review at ~13:00. No GPU use.

## Design sweep (5% only, only if budget remains, after the primary run)
hidden {16,32,64} x layers {1,2} x edge weight {soft, hard sign} x features {with, without activity counts}; the pre-registered setting (32, 2, soft, with) is marked. All cells reported.

## Safety
nice 19, <=4 threads, one job at a time on the 4080, pid registered with the watchdog (~/sna_final/_jobs), heartbeat out/heartbeat.json, STOP file ~/sna_final/gcn_c/STOP, per-stage time limit, hard stop Fri 04:50, memory cap 6 GB, writes only under ~/sna_final/gcn_c (small outputs mirrored to D:\SNA_final\gcn_c, <200 MB).
