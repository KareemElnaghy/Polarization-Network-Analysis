# Pipeline C v2: chosen configurations. POST-FREEZE, EXPLORATORY. Written automatically by code/gcn_select.py.

Ground-truth roles for scoring: GT_ROLES.md (primary gt2_vote_polarization; events; dictionary absolute; GT1 canonical and top-1%-threads-removed as structural reference). Written 2026-12-02 15:55:20, before any v2 ground-truth step.

## 5pct: chosen 2026-12-02 19:52:35 (before any ground-truth correlation for 5pct v2)
Rule: highest C_signed held-out AUC over the 48-cell grid, 51 weeks. No GT file was read.
- C_signed (primary): hidden 16, layers 2, dropout 0.3, soft weights, label trick on; AUC 0.6218
- C_mlp own best: hidden 64, layers 2, dropout 0.3; AUC 0.5421
- C_signed range over the grid: 0.5478 to 0.6218
- best C_signed AUC with the label trick off 0.5703, on 0.6218
- training settings id 6dcc6db8; weeks: 2016-01-04, 2016-01-11, 2016-01-18, 2016-01-25, 2016-02-01, 2016-02-08, 2016-02-15, 2016-02-22, 2016-02-29, 2016-03-07, 2016-03-14, 2016-03-21, 2016-03-28, 2016-04-04, 2016-04-11, 2016-04-18, 2016-04-25, 2016-05-02, 2016-05-09, 2016-05-16, 2016-05-23, 2016-05-30, 2016-06-06, 2016-06-13, 2016-06-20, 2016-06-27, 2016-07-04, 2016-07-11, 2016-07-18, 2016-07-25, 2016-08-01, 2016-08-08, 2016-08-15, 2016-08-22, 2016-08-29, 2016-09-05, 2016-09-12, 2016-09-19, 2016-09-26, 2016-10-03, 2016-10-10, 2016-10-17, 2016-10-24, 2016-10-31, 2016-11-07, 2016-11-14, 2016-11-21, 2016-11-28, 2016-12-05, 2016-12-12, 2016-12-19
