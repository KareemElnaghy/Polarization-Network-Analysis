# MANIFEST_DRAFT: D:\SNA_gt\modularity\ (draft; exploratory, not frozen)

M1 = label-free weekly reply network: replies in r/politics + r/PoliticalDiscussion from data/processed/edges_clean (Job C cleaning; self-replies dropped), all users. M2 = labelled-only subgraph (GT2 v4 compact unit). Graph: undirected, weight = replies between the pair, largest connected component. Q: networkx Louvain (resolution 1). Null: strength-preserving rewiring of the reply-level multigraph (20 or 5 graphs per week, 3 per daily window). Weeks: 53 Mondays UTC, first and last partial. Samples: full, s20, s05 (whole-thread samples). **Sign: higher Q / excess = the network splits more cleanly into separate groups than the rewired null.**

| file | columns and conventions |
|---|---|
| `weekly_modularity.csv` | series (M1, M2), week_start, tag (full, s20, s05), Q (best of seeds 1–3; full only; samples use seed 1), Q_seed1, null_mean, null_sd, excess (Q_seed1 − null_mean), z (excess / that row's null_sd), null_lo / null_hi (2.5 / 97.5% of the null graphs), n_null (null graphs used, 20 or 5; the brief's n_null_graphs), n_nodes, n_edges (pairs), n_replies, n_communities, largest_community, largest_share, ari, nmi (communities vs left/right labels on labelled nodes), n_labelled_nodes, partial, drop_rows_read, drop_deleted_or_automoderator, drop_self_replies. |
| `communities_top10.csv` | series, week_start, tag, rank (1–10 by size), size, n_labelled, left_share. |
| `daily_windows.csv` | series, center (day; window = center−1..center+1), Q, null_mean, null_sd, excess, z, n_nodes, n_edges, n_replies, n_communities, n_null, n_null_graphs (3). |
| `event_tests.csv` | Weekly tests (copied from scripts/crossside_v2): series, tier, variant (all, no_election), test (1_mean_diff, 2_jump_t, 3_jump_t+1), effect, effect_sd, p_circular, p_random, p_placebo, draw_sd, mde80_sd, p_main, bh_q (within this file and variant). |
| `event_study.csv` | series, variant, lag_days (−3..+7), n_events, response, placebo_mean / sd / lo / hi (2,000 weekday-matched sets), effect_sd, p, series_sd, response_in_series_sd, mde80_series_sd, n_placebo_days, bh_q. |
| `event_study_per_event.csv` | series, variant, event_date, lag_−3 … lag_7. |
| `global_correction.csv` | source, series, variant, test, p, effect_sd, q_global (BH over 182 structural tests per variant), n_tests_in_family, q_literal_156_bound (q_global × 156/182). |
| `late_june.csv` | series, z_06-20/06-27/07-04, jump_06-27_sd, rank_of_jump_most_negative, n_jumps, shift_sd. |
| `relationships.csv` | series, reference (GT1, GT2 vote / dict_abs / contro_abs, crossside_v2 assort / share_cross / residual, composition: left_share, M1 replies, active authors, labelled replies), n_weeks, spearman, same_direction_share_weekly_change, spearman_weekly_change. |
| `reliability.csv` | series, smoothing_weeks, kind, full_vs_s20_spearman / pearson, sd_change, mae / rmse_change0, mae / rmse_lastchange, n_changes (no split-half: halves dropped by Amendment 1). |
| `sample_rate_check.md` | Mean excess, Q and null per sample with the shrink rule. |
| `weekly_Q.png`, `overlay_z.png`, `event_study.png`, `scatter_left_share.png`, `plot_checks.csv` | Plots and their non-empty check. |
| `REPORT.md` | Pre-set rules and Amendment 1 (unchanged after the run; hashed by the final package). |
| `RESULTS.md`, `NUMBERS.md` | Results and the source of every figure. |
