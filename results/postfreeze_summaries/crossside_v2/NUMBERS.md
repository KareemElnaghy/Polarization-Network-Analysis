# Every figure in REPORT.md and its source

W = weekly_v2.csv (filter: sample, null, series; 51 full weeks = partial False); ET = event_tests.csv; ES = event_study.csv; G = global_correction.csv; R = relationships.csv; RB = reliability.csv; LJ = late_june.csv; SR = sample_rate_check.md; RC = regression_control.csv; DW = daily_windows.csv; S = runs/crossside_v2/status.json (repo); L = D:\SNA_gt\logs\crossside_v2.log.

| figure | value | source |
|---|---|---|
| stage times | D1D2 73 s, days 10 s, windows 35 s, D4D5 89 s; 318 + 53 + 364 tasks, 0 missing | S : stages; L |
| vLLM readings | start 373.5 tok/s (35 lines), end 383.5 tok/s (20 lines); never cut | S : vllm_start, vllm_end, vllm_watch_cut_to_1 |
| GT1 gate | Spearman 0.964 ≥ 0.8 → GT1 on windows | S : gt1_gate |
| days, windows | 2016-01-01 to 2016-12-31, 366 days; 364 windows 2016-01-02 to 2016-12-30 | S : days; DW : center |
| median replies per window | 23,993 | DW : n_replies (median) |
| structural tests corrected | 154 per event set (gt1_review 18 / 6 series, crossside 33 / 11, v2 weekly 48 / 16, daily 55 / 5) | G : source, series, variant |
| min global q | 0.319 (all events), 0.879 (no election) | G : q_global |
| min weekly p overall | 0.0065, bridge_major (std) jump t, −0.18 SD | G / ET : p_main, effect_sd |
| daily min p / q | 0.050 / 0.80 (bridge_any lag 7, −1.94); no election 0.069 / 0.99 | ES : p, bh_q, effect_sd |
| daily min global q | 0.58 | G : q_global; source daily |
| weekly tier-1 diff range (new series) | −0.652 (bridge_major_L) to +0.284 (assort) SD | ET : effect_sd; test 1_mean_diff, variant all |
| weekly MDE80 | mean diff 0.94–0.96 SD; jump t 0.21–0.72 (median 0.39); t+1 0.23–0.76 (median 0.50) | ET : mde80_sd |
| daily MDE80 | 0.39–0.74 series SD, median 0.53; per series medians assort 0.47, bridge 0.47, ei 0.53, gt1_like 0.49, mixed 0.60 | ES : mde80_series_sd |
| correction factor | 1.58 (= (z_{1−0.025/154} + z_{0.8}) / 2.80) | computed with scipy.stats.norm |
| daily max response | 0.37 series SD | ES : response_in_series_sd (abs max, variant all) |
| daily peaks | assort +7 +1.28 p 0.20; ei +7 −1.53 p 0.13; mixed −2 +1.66 p 0.10; bridge +7 −1.94 p 0.050; gt1_like +2 +1.51 p 0.13 | ES (largest abs effect_sd per series) |
| placebo days | 270 | ES : n_placebo_days |
| assort std: real / null / excess / below / above | −0.0509 / −0.0006 / −0.0503 / 33 / 13 | W : null std, series assort |
| assort act | −0.0509 / 0.0003 / −0.0513 / 32 / 13 | W : null act |
| share_cross std | 0.4371 / 0.4623 / −0.0252 / 30 / 12 | W |
| share_cross act | 0.4371 / 0.4216 / +0.0155 / 11 / 28 | W |
| Spearman with left share / replies / active authors | assort std +0.89 / +0.48 / −0.43; act +0.90 / +0.48 / −0.44; share std −0.85 / −0.54 / +0.32; share act −0.86 / −0.53 / +0.36; resid −0.03 / −0.16 / −0.02; bridge_any std −0.74 | R : spearman (reference composition: *) |
| regression | R² 0.854; coef 0.397, −0.569, −7.23e-7, −6.07e-7; 51 weeks | D:\SNA_gt\tmp\crossside_v2\regression.json; RC |
| bridging excess std (below/above) | any −0.053 (46/0); any_L −0.089 (50/0); any_R +0.023 (5/27); major +0.009 (16/20); major_L −0.049 (37/1); major_R +0.128 (2/40) | W |
| bridging excess act | any −0.028; any_L −0.047; any_R +0.006; major +0.041; major_L +0.032; major_R +0.049 | W |
| bridging real | any 0.774 (null 0.826); any_L 0.695 (0.783); any_R 0.936; major_R 0.727 | W : real, null_mean |
| weekly raw p < 0.05 | share/ei jump t p 0.011 (−0.21); bridge_any t 0.028; bridge_any_R t 0.027; resid t+1 0.022 (+0.45) | ET |
| v2 family min q | 0.184 | ET : bh_q |
| 06-27 | gt1_like jump −1.57, rank 1/49; assort shift −1.62; share +1.44; mixed +1.08; bridge_any +1.34; resid −0.06 | LJ |
| Spearman with GT1 | assort +0.71, share −0.72, bridge_any −0.77, mixed −0.62, resid −0.19, gt1_like +0.96 | R : reference "GT1 excess (variant b)" |
| same-direction change with GT1 | 0.34–0.60; gt1_like 0.92 | R : same_direction_share_weekly_change |
| with GT2 vote | assort +0.58, share −0.51, resid +0.14 | R |
| reliability | assort 0.998 / 0.962, full-vs-20% 0.95 / 0.82; bridge_any 0.979 / 0.822, 0.93 / 0.71; gt1_like 0.993 / 0.978, 0.92 / 0.65; mixed 0.964 / 0.788, 0.70 / 0.38 | RB : sb_spearman, full_vs_s20_spearman (null std, smoothing 1) |
| persistence | change=0 RMSE 0.54–0.58; change=last 0.72–0.96; 4-wk 0.18–0.24 | RB : rmse_change0, rmse_lastchange |
| sample-rate ratios | assort 1.01 / 1.00 / 0.83; share_cross 0.22 / 0.54 / 0.08; mixed 0.73 / 0.97 / 0.44 (s20 / s20r / s05) | SR |
| replies written by left | 67% (from GT2 v4 S6) | D:\SNA_gt\gt2_v4\REPORT.md, S6/H4 basis 3 |
