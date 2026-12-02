# RQ II perturbations (W5). POST-FREEZE, EXPLORATORY. Rules written Wed 2 Dec ~23:00, before any perturbed score was computed. Priority set by Yasmina.
Families and levels (fixed): edge dropout 10/30/50/70/90%; degree-preserving rewiring (full); clustering-targeted rewiring (clustering -50% and +50%);
sign shuffle (all signs permuted); flipping within-side disagreement (A-side labels define within-side pairs; their negative edges set positive); remove top 1% users by degree; remove top 1% threads (size = distinct users);
window length 1/2/4 weeks (pooled replies, rescored). Score: P_B (and C with the frozen chosen GCN config, inference only). Targets: primary vote GT and its residual (T1).
Stage 1 (tonight): 5%, B only, 5 repeats per setting; one week timed first and the extrapolation logged. Stage 2: B 20% and C at 5% and 20% in the Friday slots (GPU_PLAN_FRI.md).
Sign shuffles: R = 20 only for the unperturbed baseline, R = 5 for every perturbed setting, effect sizes only, no p-values. 3 restarts for perturbed settings.
If capacity forces a cut, cut repeats first, then the 30% and 70% dropout levels, never a whole family; every cut is logged in the report.
Output: one figure per family (rho vs strength, unperturbed value as reference line, CI across repeats), one table; seeds fixed by stable_seed(family, level, repeat).
