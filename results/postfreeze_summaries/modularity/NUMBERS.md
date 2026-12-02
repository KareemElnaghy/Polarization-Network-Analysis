# Every figure in RESULTS.md and its source

W = weekly_modularity.csv (51 full weeks = partial False); ET = event_tests.csv; ES = event_study.csv; G = global_correction.csv; R = relationships.csv; RB = reliability.csv; LJ = late_june.csv; DW = daily_windows.csv; C = communities_top10.csv; SR = sample_rate_check.md; S = runs/modularity/status.json (repo); L = D:\SNA_gt\logs\modularity.log.

| figure | value | source |
|---|---|---|
| status, stage times | ok; 693 / 327 / 342 / 2,598 / 53 s | S : state, stages; L |
| vLLM readings | 377.3–393.5 vs start 382.5 tok/s; never cut | L ; S : vllm, vllm_cut_to_1 |
| tests per event set | 182 (sources 18 / 33 / 48 / 55 / 14 / 14) | G : source, variant |
| min q global | 0.248 all, 0.836 no election | G : q_global |
| literal 156 bound | 0.213, 0.716 | G : q_literal_156_bound |
| MDE weekly | M1 0.948 / 0.356 / 0.333; M2 0.958 / 0.696 / 0.900 | ET : mde80_sd (variant all) |
| MDE daily median | M1 0.495, M2 0.812 | ES : mde80_series_sd |
| correction factor (182) | ≈ 1.60 | (z_{1−0.025/182} + z_{0.8}) / 2.80 |
| M2 weekly tier-1 diff | −0.910 SD, p 0.0066, q 0.040; no election −0.811, p 0.021 | ET |
| M2 daily lags 0, 1, 2 | −2.70 / −2.90 / −2.40 SD; p 0.007 / 0.003 / 0.015; q 0.077 / 0.066 / 0.110 | ES : effect_sd, p, bh_q |
| daily min p no election | 0.017 | ES |
| M1 tests | −0.303 p 0.378; −0.129 p 0.629; −0.193 p 0.458 (all); daily max −1.45 at +1, p 0.149 | ET, ES |
| weekly Q / null / excess etc. | table in RESULTS.md | W : Q, Q_seed1, null_mean, null_sd, excess, z, n_nodes, n_edges, n_communities, largest_share (grouped by series, tag) |
| null graphs per week | M1 full: 20 in 31 weeks, 5 in 22; others 5 | W : n_null |
| replies read / dropped | 13,541,475; 0 deleted/AutoModerator; 0 self | W : drop_rows_read, drop_deleted_or_automoderator, drop_self_replies (M1 full, summed) |
| ARI / NMI | M1 0.0027 (max 0.0074) / 0.0052; M2 0.0019 (max 0.0050) / 0.0045 | W : ari, nmi |
| community left shares | 0.57–0.70 (top 10, medians) | C : left_share |
| 06-27 | M1 jump −0.35, rank 13, shift −1.55; M2 −0.58, rank 9, shift +0.45 | LJ |
| relationships | M1: GT1 0.62, vote 0.56, dict_abs 0.57, contro_abs 0.03, assort 0.72, share −0.56, resid 0.30, left share 0.83, replies −0.69, authors −0.69; M2: GT1 −0.33, left −0.33, labelled replies −0.67 | R : spearman |
| same-direction with GT1 | M1 0.62, M2 0.54 | R : same_direction_share_weekly_change |
| reliability | M1 0.857 / 0.906 / 0.922, change 0.554; M2 0.657 / 0.672 / 0.625, change 0.602 | RB : full_vs_s20_spearman |
| persistence | M1 0.496 / 0.815, 4-wk 0.172 / 0.176; M2 0.994 / 1.551, 4-wk 0.334 / 0.319 | RB : rmse_change0, rmse_lastchange |
| sample rate | M1 excess 0.2434 / 0.3190 / 0.3758 (1.31×, 1.54×); M2 0.2593 / 0.3320 / 0.3673 | SR |
| daily windows | 364 per series; median nodes M1 17,207, M2 5,474; 3 null graphs | DW : n_nodes, n_null_graphs |
| plots | pixel SD 0.103, 0.140, 0.117, 0.113 | plot_checks.csv |
