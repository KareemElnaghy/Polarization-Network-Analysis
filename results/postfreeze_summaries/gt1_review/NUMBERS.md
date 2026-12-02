# Every figure reported, with its source

| figure | value | source (file : column / field) |
|---|---|---|
| weeks in GT1 series | 53 (2015-12-28 to 2016-12-26) | archive/presentation_context/results/ground_truth/ground_truth_weekly.csv : week_start |
| gt1_excess mean / range | 0.174 / 0.109 to 0.246 | archive/results_ignored/ground_truth/summary.md : "Series" section |
| GT1 one-shuffle null-check mean | 0.0006 | archive/results_ignored/ground_truth/summary.md : "Null checks" |
| median users per side (shared) | 7781 dem, 5622 rep | archive/results_ignored/ground_truth/summary.md : venue table |
| GT1 main vs gold rho | 0.847 | archive/results_ignored/ground_truth/summary.md : agreement table |
| GT1 full vs 1% / 5% / 20% rho | 0.384 / 0.724 / 0.894 | same table |
| gt1_excess 2016-06-20 / 06-27 / 07-04 | 0.187351 / 0.146567 / 0.131503 | ground_truth_weekly.csv : gt1_excess |
| n_dem, n_rep 2016-06-20 | 7418, 5018 | ground_truth_weekly.csv : n_dem, n_rep |
| n_dem, n_rep 2016-06-27 | 6853, 4306 | ground_truth_weekly.csv : n_dem, n_rep |
| 2016-06-27 cell (shared/main/full) | observed 0.31003, null_mean 0.16346, null_sd 0.00322, excess 0.14657, n_threads 3773, n_threads_both 2358 | archive/runs/gt1_dissimilarity/work/2016-06-27.json |
| mean shift at 06-27 | 0.207 before, 0.146 after (R^2 0.71) | archive/docs/SNA_Handbook.md line 260 (from results/gt1_drivers) |
| composition R^2 | 0.79 (leave-one-out 0.62); month dummies 0.80 | archive/docs/SNA_Handbook.md line 260 |
| events check, gt1_excess, tier-1 vs others | +0.03 SD, p_random 0.931, p_circular 0.902 | results/event_check/analysis_tables.md : Main table row gt1_excess |
| events check, jump t / t+1 | +0.00 SD p 0.872 / +0.06 SD p 0.482 | same row |
| events check, without election | +0.01 SD p 0.981; jump -0.05 SD p 0.842 | same row |
| 06-27 jump in gt1_excess | -1.64 SD, most negative of 49 | results/event_check/analysis_tables.md : "Week of 2016-06-27" table |
| archived copies sha256 | 10ae1986... (x3), 1ca27136... (before_transfer) | computed with sha256sum; see archive_copies_check.md |
| GT1 column differences between copies | max abs diff 0 | computed (pandas) on gt1_excess, gt1_excess_0.01/0.05/0.2, n_dem, n_rep |
| GT1 n_perm, seed, min users per side | 200, 0, 50 | config/gt_runs.yaml : gt1.n_perm, seed; config/labels.yaml : min_users_per_side |
| label rule (main) | score_ge_1, min 10 comments, share 0.75 | config/labels.yaml : main |
| heavy-poster threshold | > 500 replies a week | config/gt_runs.yaml : heavy_poster_threshold |
| synthetic self-test, (b) vs GT1 | max abs diff 0.0 | scripts/gt1_review/run.py --selftest (console output, not saved) |
| C free disk at gate check | 25.5 GB, 3.14% | scripts/gt1_review/run.py --check (console), 2026-11-27 ~23:25 |
| D free disk at start | 90.6 GB, 43.2% | shutil.disk_usage("D:/"), 2026-11-27 ~23:21 |
| Governor disk rule | min_free_disk_gb 25, min_free_disk_percent 7 | config/prep_jobs.yaml : load_guard |

## Step 2 and 3 results (run 2026-11-27 23:30)

| figure | value | source (file : column) |
|---|---|---|
| run times full / 20% / 5% | 14 s / 6 s / 5 s; 0 missing weeks | runs/gt1_review/status.json (C) : steps |
| permutations per week | 200 | variant_*.csv : n_perm |
| reproduction (b vs archived GT1) | 159 cells, max abs diff excess 1.67e-16, counts match 159/159 | reproduction_check.csv : abs_diff_excess, counts_match |
| Spearman vs gt1_excess, 51 weeks: equal / equal_min2 / sqrt / cap95 / size | 0.766 / 0.833 / 0.885 / 0.927 / 1.000 | comparison.csv (sample full, weeks 51_full_weeks) : spearman |
| ratio of means (same order) | 0.674 / 0.797 / 0.832 / 0.913 / 1.000 | comparison.csv : ratio_of_means |
| same-sign share of levels | 1.00 for all | comparison.csv : same_sign_share |
| same-sign share of weekly changes | 0.52 / 0.52 / 0.72 / 0.84 / 1.00 | comparison.csv : same_sign_share_weekly_change |
| median excess / null sd | 23.1 / 24.2 / 39.5 / 44.7 / 61.5 | comparison.csv : variant_excess_over_null_sd_median |
| 5%-sample variant vs gt1_excess_0.05 Spearman | equal 0.534, min2 0.594, sqrt 0.768, cap 0.829 | comparison.csv (sample 0.05, reference gt1_excess_0.05) : spearman |
| pairwise variant Spearman range | 0.766 (equal-size) to 0.972 (sqrt-cap) | variant_pairwise_spearman.csv : spearman_51 |
| GT1 tier-1 effect, archived | +0.029 SD, p_circ 0.902, p_rand 0.931; jump t p 0.872; t+1 p 0.482 | event_tests.csv : effect_sd, p_circular, p_random, p_placebo |
| variants tier-1 effect range | -0.037 to +0.035 SD (all/no-election) | event_tests.csv : effect_sd (series *excess, test 1_mean_diff) |
| smallest p among variant excess tests | 0.257 (d_cap95 jump t) | event_tests.csv : p_placebo |
| BH q (family) | 0.98 for all | event_tests.csv : bh_q_family |
| 06-27 jump (sd) and rank of 49: GT1/b | -1.635, 1 | late_june.csv : jump_06-27_sd, rank_of_jump_most_negative |
| equal / sqrt / cap / min2 | -0.028 (30) / -0.474 (5) / -0.729 (1) / -0.166 (20) | late_june.csv |
| before/after-06-27 mean, GT1 | 0.207 / 0.147, shift -1.671 sd | late_june.csv : mean_before_06-27, mean_from_06-27, shift_sd |
| before/after, equal | 0.170 / 0.070, shift -1.744 sd | late_june.csv |
| shift sd sqrt / cap / min2 | -1.822 / -1.825 / -1.763 | late_june.csv : shift_sd |
| top 1% largest threads' share of GT1 value, 06-20 / 06-27 / 07-04 | 0.203 / 0.129 / 0.182 | variant_b_size.csv : top1pct_size_share |
| mean top 1% / 10% contribution share, size vs equal | 0.262 / 0.597 vs 0.024 / 0.240 | variant_b_size.csv, variant_a_equal.csv : top1pct_share, top10pct_share |
| mean threads per week | 4822 (a2: 3673) | variant_*.csv : n_threads |
| weeks with excess > 2 null sd | 53 of 53 for every variant | variant_*.csv : excess, null_sd |
