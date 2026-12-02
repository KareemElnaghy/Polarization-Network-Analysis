# Every figure in REPORT.md and its source

All "51 weeks" figures exclude the partial weeks 2015-12-28 and 2016-12-26. W = weekly_crossside.csv; R = relationships.csv; E = event_tests.csv; L = late_june.csv; RA = reliability_all.csv; T = thread_weights.csv; C0 = controversy_abs_readout.md; v4 = D:\SNA_gt\gt2_v4\weekly_v4.csv.

| figure | value | source (file : column; filter) |
|---|---|---|
| stage times | C0 4 s, C1C2 41 s, C3C4 3 s; 265 cells, 0 missing | D:\SNA_gt\logs\crossside.log; runs/crossside/status.json |
| labelled replies, year | 2,976,702 (full weeks) | W : n_replies; sample=full, series=reply_share, partial False, summed |
| reply_share mean real / null / excess | 0.4371 / 0.4623 / −0.0253 | W : real, null_mean, excess; full, reply_share, mean over 51 weeks |
| reply_share weeks z<−2 / z>2 | 31 / 12 | W : z |
| r/politics real / excess; weeks below/above | 0.4446 / −0.0177; 25 / 14 | W : series=reply_share_politics |
| r/PD real / null / excess; weeks below/above | 0.3721 / 0.4626 / −0.0905; 43 / 4 | W : series=reply_share_PD |
| mixed_share real / null / excess; below | 0.7872 / 0.8457 / −0.0585; 44 | W : series=mixed_share |
| mixed_cross excess; below | −0.0526; 43 | W : series=mixed_cross |
| thread_eq / sqrt / cap / eq_min2 excess | −0.0184 / −0.0193 / −0.0232 / −0.0105 | W : excess |
| thread weeks below/above | eq 21/7, sqrt 27/10, cap 29/11, eq_min2 19/10 | W : z |
| 20% mean excess | reply_share −0.0056, politics +0.0016, PD −0.063, thread_eq +0.0002, mixed −0.042 | W : sample=s20 |
| 5% mean excess | reply_share −0.0023, politics +0.0033, PD −0.0497, thread_eq +0.0192, thread_eq_min2 +0.0291 | W : sample=s05 |
| null mean range (reply_share) | 0.379 to 0.501 | W : null_mean |
| median null sd / sd of weekly excess / median band width | 0.0060 / 0.0497 / 0.0226 | W : null_sd, excess, band_hi − band_lo |
| real share range | 0.251 to 0.577 | W : real |
| Spearman raw share vs left-user share; null mean vs left share | −0.951; −0.998 | W : real, null_mean vs n_users_L / n_users |
| concentration medians top1 / top10 (eq, prop, sqrt, cap) | 0.010/0.097, 0.293/0.717, 0.078/0.349, 0.067/0.542 | T : share_top1, share_top10 (median over full weeks) |
| cap (p95 thread size), median | 92 labelled replies | T : cap95 |
| events reply_share: tier-1 diff, jump t | −0.35 SD p_rand 0.300; −0.20 SD p 0.014 q 0.12 | E : family crossside, series "reply_share excess" |
| events PD tier-1 diff | −0.77 SD, p_rand 0.022, q 0.14 | E : series "reply_share_PD excess" |
| events thread_cap jump t | −0.20 SD, p 0.025, q 0.14 | E |
| min BH q in crossside family | 0.120 | E : bh_q; family crossside |
| 06-27 reply_share jump, rank; shift | −0.00 SD, 23 of 49; +1.45 SD | L : jump_06-27_sd, rank_of_jump_most_negative, shift_sd |
| Spearman reply_share vs GT1 / vote / dict / contro_abs | −0.723 / −0.514 / −0.379 / −0.016 | R : spearman |
| same-direction weekly change with GT1; spearman of changes | 0.50; 0.024 | R : same_direction_share_weekly_change, spearman_weekly_change |
| partial given volume: GT1, vote | −0.491, −0.460 | R : partial_spearman_given_volume |
| reply_share vs n_replies / active authors / labelled users / left share | −0.543 / +0.318 / −0.365 / −0.847 | R : spearman |
| other series vs GT1 (PD, eq, sqrt, cap, mixed) | 0.005, −0.524, −0.641, −0.683, −0.625 | R |
| reply_share reliability level / change SB; full vs 20% | 0.996 / 0.969; 0.928 | RA : sb_spearman, full_vs_s20_spearman; source crossside, smoothing 1 |
| reply_share change=0 / last-change RMSE; 4-wk | 0.572 / 0.891; 0.227 / 0.205 | RA : rmse_change0, rmse_lastchange |
| other series reliability (level/change SB; full vs 20%) | PD 0.981/0.944, 0.695; eq 0.975/0.868, 0.744; sqrt 0.993/0.939, 0.904; cap 0.995/0.948, 0.915; mixed 0.960/0.765, 0.693 | RA |
| GT2 vote change=0 RMSE | 1.016 | RA : source gt2_v4, z_vote_gap_aligned, change, smoothing 1 |
| contro abs excess mean, raw, null; weeks z>2 / z<−2 | 0.00711, 0.01100, 0.00390; 33 / 0 | C0 (a) from v4 : contro_abs_gap_excess, contro_abs_gap, _null_mean, _z |
| contro signed excess; halves; opposite signs | 0.00021; −0.00630 / +0.00673; 35 of 51 | C0 (a) from v4 : contro_gap_excess, contro_half_L/R_excess |
| contro abs Spearman with dict gap / dict abs / vote gap / vote abs / signed contro | 0.115 / 0.160 / −0.030 / 0.019 / 0.172 | C0 (a) |
| reliability per GT2 measure (level SB, change SB, full vs 20%, 4-wk) | table in C0 (b) | D:\SNA_gt\gt2_v4\reliability.csv : sb_spearman, full_vs_s20_spearman |
| dict_abs t+1 jump | +0.62 SD, p 0.0001, q 0.001; no-election +0.71, q 0.002 | E : family C0_gt2_v4 |
| contro_abs t+1 jump | +0.53 SD, p 0.020, q 0.09 | E |
| vote_abs jump t; signed vote jump t | −0.46 SD p 0.002 q 0.012; +0.60 SD q 0.001 | E |
| dict_abs 06-27 jump | −1.84 SD, 2 of 49 | L : family C0_gt2_v4 |
| signed references match earlier events check | effect_sd identical (e.g. vote jump t +0.595) | results/event_check/test_results.csv vs E |
| plots non-empty | pixel sd 0.110, 0.115, 0.148 | plot_checks.csv |
