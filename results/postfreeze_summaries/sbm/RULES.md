# Synthetic signed-SBM check (RQ II). POST-FREEZE, EXPLORATORY. Written Sun 6 Dec 2026 ~13:30, BEFORE any synthetic graph was scored.
Question: do P_B (frustration score) and C (GCN S1) recover the ORDER of a planted polarization level when edge signs are noisy at the accuracy measured for B and A3,
and does the answer change with the edge density of the 5% vs the 20% tier? No design for this existed beyond the one-line sketch in docs/handoff_supervisor.md (b); this file is the design.

## Generator (src: D:\SNA_final\sbm\sbm_gen.py), all seeded, nothing tuned
- N = 5000 candidate users; m = 5,300 (5%-like) or 9,500 (20%-like) user pairs drawn, calibrated by one trial before any scoring so that the giant component has about 3,200 / 4,000 users and mean degree about 3.25 / 4.75 (measured medians of real 5% / 20% weeks: 3,562 users, 5,973 pairs / 10,420 users, 24,562 pairs; the 20%-like graph is kept small, same order of size). Two balanced blocks (50/50). Activity weights lognormal(0, 1) so hubs exist.
- Mean degree of the giant-component user-pair graph = 3.25 ("5% density") or 4.75 ("20% density"); realised n and m are stored per graph.
  Pairs drawn by activity-weighted endpoints, duplicates and self-loops dropped, giant component kept (as P_B does). Endpoints are in the same block with probability 0.5 (topology carries NO block information; polarization lives only in the signs).
- Replies per pair = 1 + Poisson(0.71) (measured mean 1.71).
- Planted polarization pi in {0, .2, .4, .6, .8, 1.0}: each reply's TRUE sign is the block-consistent sign (+1 same block, -1 other block) with probability pi, otherwise a uniform random +-1.
- Observed sign = true sign flipped with probability 1 - acc. acc in {1.00 (no noise), 0.73 (B llm_cont, held-out non-neutral reference items), 0.70 (A3 agreement vs model-drafted reference, n=66), 0.50 (chance control)}.
  Noise is symmetric and independent per reply (real errors are not; neutral replies are not modelled): an optimistic setting. 
- Pair weight = mean of the observed reply signs (B's pair_weights, agg=mean).
- 6 replicate graphs per (density, acc, pi); replicate seed fixes graph, signs, labels.

## Scores
- P_B: rq3.core.score_signed (D:\analysis_v3\repo\rq3\core.py), R = 5 sign shuffles, 3 restarts, seed fixed, eigensign off. (Real runs use R = 20; R = 5 here for time. Effect sizes only.)
- C: gcn_train.run_task of the chosen GCN v2 config (hidden 32, 2 layers, dropout 0.3, soft weights, label trick on; W3b_gcn_c_v2/code), code copied unchanged, run on the 4080 CPU (the Windows venv has no torch), 4 processes max,
  5 folds x 1 seed (the real chosen run has 5 x 5). Node inputs: log comments, log degree only (the affect and agreement shares are uninformative in this design and set missing). Training/side labels = a noisy A2-like side: 30% of users labelled, each label correct with probability 0.70. S1 on the completed side map (label where known, GCN otherwise) exactly as in the real pipeline.
  Controls with the same graphs: C_mlp (no graph), and S1 computed with the labels only (unlabelled users set to 0.5) is NOT run (not part of the real pipeline).
- Raw true-sign accuracy of the GCN (auc, acc on labelled) is stored as a diagnostic.

## What is reported (every cell, no selection)
Table per (score, density, acc): mean +- sd over replicates at each pi, Spearman rho(pi, score) over all graphs, number of pi levels where the mean is monotone-ordered, and the attenuation relative to acc = 1.00. Figure: score vs pi per (density, acc).
"Recovers the ordering" is stated descriptively when rho >= 0.9 AND the replicate means increase with pi; thresholds fixed here and not adjusted. Failure is reported as failure.
Caveats to print: synthetic and simplified (balanced blocks, topology without homophily, iid sign noise, GCN gets only degree features and noisy labels, R = 5, 1 seed per fold); says nothing about validity on Reddit.
Outputs: D:\SNA_final\sbm\ and results/postfreeze_summaries/sbm/.

## Amendments (logged, none changes a score after seeing it)
- Sun 6 Dec ~13:35, before any graph was scored for the results: (a) the first draft said N = 3,500 with mean degree set on the whole graph; one `--time` test graph (5%-like, acc 0.73, pi 0.6, rep 0; P_B 0.007, not used) and a one-off calibration sweep of (N, m) showed the giant component was too small and too dense, so N = 5,000 candidates and m = 5,300 / 9,500 pairs were fixed to give giant-component mean degree about 3.2 / 4.7. (b) The header time "~14:10" was a typo for ~13:30. Both edits were made before the 288-graph run was started.
- Sun 6 Dec ~14:10, after the results: `sbm_diag.py` (true-block AUC of the GCN and of a signed neighbour vote, acc 1.00 pi 0.6 / 1.0 and acc 0.73 pi 1.0) was added on advice to check the explanation of C's weak signal; not part of the preset criteria. RESULTS_summary.md states what it found.
