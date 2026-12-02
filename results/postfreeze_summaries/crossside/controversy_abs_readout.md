# Controversy abs_gap readout (from D:\SNA_gt\gt2_v4\, no new computation except the event tests)

## (a) Controversy flag, absolute gap

abs_gap = (|half_L| + |half_R|) / 2, half_L = L->R minus L->L, half_R = R->L minus R->R (share of replies flagged controversial). It is always >= 0, so it measures *how differently* each side treats the other side, without direction. The null is the same quantity under shuffled labels, so the excess removes the positive bias an absolute value has.

- Mean weekly excess (51 full weeks): 0.00711 (raw abs_gap mean 0.01100, null mean 0.00390).
- Weeks outside the null band (z > 2): 33 of 51; z < -2: 0.
- Signed controversy gap: mean excess 0.00021; z > 2 in 12, z < -2 in 14 weeks. The halves cancel: half_L mean excess -0.00630, half_R 0.00673; opposite signs in 35 of 51 weeks.
- Spearman (51 weeks) of contro_abs excess with: dict gap excess 0.115, dict abs excess 0.160, vote gap excess -0.030, vote abs excess 0.019, signed contro gap excess 0.172.

## (b) Reliability per measure (from reliability.csv; split-half = odd/even replies, Spearman-Brown corrected; full vs 20% is not independent)

| series | level SB | level full-vs-20% | change SB | change full-vs-20% | 2-wk level SB | 2-wk change SB | 4-wk level SB | 4-wk change SB |
|---|---|---|---|---|---|---|---|---|
| z_dict_gap | 0.813 | 0.689 | 0.578 | 0.689 | 0.895 | 0.508 | 0.945 | 0.806 |
| z_dict_abs | 0.681 | 0.534 | 0.522 | 0.583 | 0.796 | 0.604 | 0.879 | 0.547 |
| z_contro_gap | 0.850 | 0.637 | 0.734 | 0.570 | 0.875 | 0.853 | 0.932 | 0.882 |
| z_contro_abs | 0.654 | 0.531 | 0.617 | 0.528 | 0.642 | 0.613 | 0.733 | 0.701 |
| z_vote_gap_aligned | 0.954 | 0.518 | 0.865 | 0.415 | 0.961 | 0.917 | 0.969 | 0.886 |
| z_vote_abs | 0.949 | 0.568 | 0.876 | 0.543 | 0.967 | 0.883 | 0.979 | 0.889 |

Most reliable weekly level (Spearman-Brown, split-half): z_vote_gap_aligned (0.954), then z_vote_abs (0.949); least: z_contro_abs (0.654).

## (c) Tier-1 event reaction of the abs series

The earlier events check (results/event_check) tested the signed v3 excess series only, so the same tests were run here on the abs series (signed series rerun as a reference; they should match the earlier results).

| series | variant | T1 diff (sd) | p circ | p rand | jump t (sd), p | jump t+1 (sd), p | BH q (1/2/3) |
|---|---|---|---|---|---|---|---|
| dict_abs_gap_excess | all | -0.48 | 0.157 | 0.158 | -0.35, 0.154 | +0.62, 0.000 | 0.36/0.36/0.00 |
| dict_abs_gap_excess | no_election | -0.45 | 0.200 | 0.207 | -0.36, 0.178 | +0.71, 0.000 | 0.45/0.45/0.00 |
| contro_abs_gap_excess | all | -0.39 | 0.235 | 0.253 | -0.09, 0.700 | +0.53, 0.020 | 0.49/0.88/0.09 |
| contro_abs_gap_excess | no_election | -0.50 | 0.220 | 0.162 | -0.29, 0.278 | +0.45, 0.095 | 0.45/0.45/0.43 |
| vote_abs_gap_excess | all | -0.25 | 0.471 | 0.463 | -0.46, 0.002 | -0.27, 0.052 | 0.69/0.01/0.15 |
| vote_abs_gap_excess | no_election | -0.23 | 0.420 | 0.528 | -0.37, 0.025 | -0.09, 0.366 | 0.63/0.15/0.51 |
| dict_gap_excess (signed, reference) | all | -0.07 | 0.882 | 0.850 | -0.25, 0.350 | -0.08, 0.779 | 0.90/0.57/0.88 |
| dict_gap_excess (signed, reference) | no_election | -0.05 | 0.860 | 0.887 | -0.30, 0.260 | +0.02, 0.474 | 0.96/0.45/0.61 |
| contro_gap_excess (signed, reference) | all | +0.12 | 0.745 | 0.734 | -0.10, 0.652 | -0.02, 0.950 | 0.88/0.88/0.95 |
| contro_gap_excess (signed, reference) | no_election | +0.04 | 0.840 | 0.905 | -0.25, 0.273 | -0.03, 0.969 | 0.96/0.45/0.97 |
| vote_gap_excess (signed, reference) | all | +0.37 | 0.196 | 0.273 | +0.60, 0.000 | +0.38, 0.029 | 0.49/0.00/0.11 |
| vote_gap_excess (signed, reference) | no_election | +0.33 | 0.300 | 0.360 | +0.50, 0.005 | +0.23, 0.188 | 0.51/0.05/0.45 |

Week of 2016-06-27:

| series | z 06-20 | z 06-27 | z 07-04 | jump (sd) | rank (most negative) |
|---|---|---|---|---|---|
| dict_abs_gap_excess | +0.28 | +0.42 | -0.54 | -1.84 | 2 of 49 |
| contro_abs_gap_excess | -1.59 | -0.39 | -0.93 | +0.04 | 26 of 49 |
| vote_abs_gap_excess | +0.39 | -0.31 | -0.93 | -0.19 | 19 of 49 |
| dict_gap_excess (signed, reference) | +0.18 | +0.06 | -0.08 | -0.76 | 14 of 49 |
| contro_gap_excess (signed, reference) | -0.22 | -1.00 | +0.31 | -0.33 | 18 of 49 |
| vote_gap_excess (signed, reference) | -0.27 | +0.34 | +1.02 | +0.18 | 30 of 49 |
