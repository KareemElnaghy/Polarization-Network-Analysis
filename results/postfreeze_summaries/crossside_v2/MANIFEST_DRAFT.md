# MANIFEST_DRAFT: D:\SNA_gt\crossside_v2\ (draft; exploratory, not frozen)

Unit: replies in r/politics + r/PoliticalDiscussion with author and target both labelled (set=main; dem = L, rep = R; heavy posters of the week unlabelled); input D:\SNA_gt\tmp\gt2_v4\compact. Types LL, LR, RL, RR = author side → target side; thread = link_id. Weeks: 53 Mondays (UTC), first and last partial. Days: UTC date of created_utc (data/processed/edges_clean). Standard null = 100 label permutations among the unit's users (group sizes kept); activity null = permutations within strata of replies written (0; quintiles); band = 200 user-bootstrap draws (95%).

**Signs.** assort, gt1_like: positive excess = more separation. share_cross, ei_index, mixed_share, bridge_*: negative excess = fewer cross-side replies, mixed threads or bridging users than chance = more separation. share_cross_resid: residual of the earlier cross-share excess (higher = more cross-side than the composition predicts).

| file | columns and conventions |
|---|---|
| `weekly_v2.csv` | week_start, sample (full, s20 = 20% thread sample, s05 = 5% thread sample, odd/even = crc32(comment_id) parity halves, s20r = random 20% of replies), null (std, act), series (assort, share_cross, ei_index, mixed_share, bridge_any, bridge_major, bridge_any_L/R, bridge_major_L/R, gt1_like [std only]), real, null_mean, null_sd, excess, z, band_lo/band_hi (bootstrap of real; std null only, not for gt1_like), outside_null (abs(excess) > 2 null sd), n_replies, partial, n_users, n_users_L, n_eligible (authors with ≥ 2 labelled replies). |
| `regression_control.csv` | week_start, share_cross_resid, left_share, n_replies, active_authors, share_cross_excess (earlier crossside reply_share excess). |
| `daily_windows.csv` | center (day; window = center−1..center+1), series (assort, ei_index, mixed_share, bridge_any, gt1_like), real, null_mean, null_sd, excess, z, outside_null, n_replies, n_users, n_eligible, n_threads. Standard null only. |
| `event_study.csv` | series, variant (all = 12 tier-1 events, no_election = 11), lag_days (−3..+7), n_events, response (mean over events of excess(event + lag) − mean excess(days −10..−5)), placebo_mean/sd/lo/hi (2,000 weekday-matched placebo sets), effect_sd ((response − placebo mean) / placebo sd), p (two-sided), series_sd (sd of the daily excess), response_in_series_sd, mde80_series_sd, n_placebo_days, bh_q (series × lags within variant). |
| `event_study_per_event.csv` | series, variant, event_date, lag_−3 … lag_7 (each event's response). |
| `event_tests.csv` | Weekly tests (copied from scripts/event_check): series, tier, variant (all, no_election), test (1_mean_diff, 2_jump_t, 3_jump_t+1), effect, effect_sd, p_circular, p_random, p_placebo, draw_sd, mde80_sd (80% power, 5% two-sided, in series sd), p_main, bh_q (within variant). |
| `global_correction.csv` | source (gt1_review weekly, crossside weekly, crossside_v2 weekly, crossside_v2 daily event study), series, variant, test, p, effect_sd, q_global (BH over all structural tests within variant). |
| `late_june.csv` | series, z_06-20/06-27/07-04, jump_06-27_sd, rank_of_jump_most_negative, n_jumps, shift_sd (after vs before 06-27). |
| `relationships.csv` | series, reference (GT1 excess variant b; crossside reply_share and mixed_share excess; GT2 vote_gap, dict_abs_gap, contro_abs_gap excess; composition: left_share, n_replies, active_authors), n_weeks, spearman, same_direction_share_weekly_change, spearman_weekly_change (51 full weeks). |
| `reliability.csv` | series, null, smoothing_weeks (1, 2, 4), kind (level, change), split_spearman/pearson, split_n, sb_spearman/pearson, noise_share, full_vs_s20_spearman/pearson, sd_change, mae/rmse_change0, mae/rmse_lastchange, n_changes (as GT2 v4 S7b; z units). |
| `sample_rate_check.md` | Mean excess per sample (full, s20, s20r, s05), ratios, pre-set shrink rule and attribution. |
| `weekly_series.png` | Weekly excess with null band (±2 sd) and bootstrap band: assort (std, activity null), bridge_any, bridge_major, gt1_like; residual series; tier-1 weeks orange. |
| `event_study.png` | Mean response by day relative to the event (series sd) with the placebo 95% band, per daily series. |
| `scatter_left_share.png` | Weekly excess vs left share for share_cross, ei_index, assort (std, activity), residual. |
| `plot_checks.csv` | file, bytes, pixel_sd. |
| `REPORT.md`, `NUMBERS.md` | Report; every figure with its source. |
