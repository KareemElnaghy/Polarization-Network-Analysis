# Implementation clarifications for the Pipeline A specification curve (appended Sun 6 Dec 2026 ~13:50, BEFORE any specification was scored against any target)
POST-FREEZE, EXPLORATORY. RULES.md (incl. the 6 Dec amendment) is unchanged; this file only fixes ambiguities. Everything below was decided from counts and
data layout, not from any rho. Every specification that runs is reported.

Findings that fixed the choices (no GT involved):
1. Existing series. A 5% = rq124 `weekly/A_final_af90107326d8.csv` (snapshot pipelineA_5pct_final_20261128_024702, sha af90107326d8): stance A2-else-A1, affect A1,
   agreement A3 (via `rq124/a_adapter.py`, NOT the stance1/v2 hybrid), `chowdhury.edge_scores` + `chowdhury.weekly` unchanged, 53 weeks.
   A 20% = `A20_final_130fb36a4833.csv` (snapshot pipelineA_20pct_partial_20261203_173503, built by the same code; 51 full weeks, all labelled).
   Snapshot coverage: the snapshot's 53 week markers include every week of the series; all 2,736,711 sampled 20% reply edges have an extracted reply call, so no week
   is missing and the live store was not needed (A's later work after 3 Dec 17:35 was the A-full week 2016-06-20 and not part of the 20% series).
2. Baseline = F1 unweighted, F3 plain edges, F4 off, F5 off, F6 mean of per-thread means; it must reproduce the existing series (gate).
3. F3 naming: RULES lists "every user equal" first, but for A the current choice (the baseline that must reproduce P_A) is the plain edge mean, which RULES calls
   "activity-weighted (A: plain edge mean)". So for A: F3 level 0 = plain edges (baseline), level 1 = every user equal (weight 1/n_u). Same two levels, same 32 specs.
4. F1 for A, stance factor not stored: every scored edge uses an A2 ("thinking pass") stance for at least one end, and A2 rows store no `conf`
   (196,427 of 196,427 null at 5%; 100% of scored edges at both sizes). Read literally ("edges without a stored conf get the week mean") F1 would be identical to the baseline
   for every edge. Fixed instead: edge confidence = product of the stored `p_chosen` of the labels Table 1 uses that HAVE one: reply affect (A1), parent affect (A1),
   agreement (A3); the two stance factors are omitted for all edges alike (so every edge has the same three factors and no edge is favoured by having fewer). Rescaled
   to mean 1 over the week's edges in the set being aggregated. Share of scored edges with all five factors = 0%; share with the three stored factors = 100%. This is the
   only F1 definition run.
5. Order of operations inside a specification: (a) F5 removes edges in the week's ceil(1%) largest threads; (b) target setup restriction (T2: both ends in the panel;
   T3: author labelled, drop the rest); (c) F4 shrinks each edge score toward the week mean of the edges still in the set: x' = mu + n_u/(n_u+2) (x - mu), mu = plain mean of the
   week's set, n_u = scored edges of that reply author (source) in the set; (d) weights: w = w_F1 * w_F3 (1/n_u if user-equal) * w_T3 (pi_s / week share of side s among labelled edges
   after (a)); (e) F6: level 0 = unweighted mean over threads of the weighted thread mean (sum w x' / sum w); level 1 = sum w x' / sum w over all edges of the week.
   User = reply author (`source`). Trimming universe: thread size = distinct commenting users per thread in `data/processed/thread_user` of the week over ALL subreddits (A's
   sample covers the whole corpus; only about a quarter of its scored edges lie in the GT venue table), tie order users, comments, link_id as in GT_ROLES.md.
6. Sides for T3: `data/processed/labels/venue=shared/set=main.parquet` author -> side (dem=0, rep=1); this is identical to the compact GT table's s_side (checked on a week).
   pi = year-average share of replies by Dem / Rep authors from the compact table (targets.py). T3 floor "30 labelled authors per side": met in every one of the 51 weeks in the
   GT table (min 2,427 Dem / 1,164 Rep) and in each pipeline's scored sample (min 110/48 at 5%, 340/169 at 20%), so no week is dropped.
7. T2 panel floor (counts only): the rule's "pipeline's own restricted reply set (its 5% or 20% sample, both ends in the panel)" is read as the SAMPLED reply edges
   (replies of the 5% / 20% sample), not the scored subset. With the 26-week panel (4,399 users) min sampled replies in panel per week = 303 (5%) and 1,142 (20%), none under 200, so
   level 26 is used for both sizes and T2 is kept. CAVEAT (reported with the results): the scored edges that A actually averages are far fewer (min 24 / median 104 per week at 5%,
   min 90 / median 485 at 20%; weeks under 200 scored edges: 46 at 5%, 2 at 20%), so T2 values for A are very noisy, especially at 5%.
8. Targets: T0 = package column gt2_vote_polarization, T1 = rank residual as in gt_fairness/code/audit.py (regression_control.csv left_share, n_replies), T2 = T2_panel and
   T3 = T3_poststrat from `D:\SNA_final\speccurve\targets_weekly.csv`; 51 full weeks. Bootstrap: `rq3.stats.block_idx` moving blocks, block 4, 5,000 draws, seed 0 (same draws as `block_boot`),
   percentile 2.5 / 97.5; a draw with an undefined rho is skipped as in `block_boot`.
9. Gate (identity): baseline weekly series vs the existing series, same weeks, max abs diff < 1e-6, same rho with each target. If it fails nothing else is reported.
