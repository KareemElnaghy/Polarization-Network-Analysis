# W3 GCN Pipeline C (post-freeze, exploratory) - how to check
- Where it runs: 4080 (nice 19, 4 threads), ~/sna_final/gcn_c. Chain: s2 train 5 variants x 5 seeds x 5 folds (about 75 min from 01:38) -> s3 scoring -> 20% preparation + timing -> 5% design sweep (24 cells, 1 seed each).
- Progress: `ssh sna-ubuntu 'cat ~/sna_final/gcn_c/out/heartbeat_primary.json; tail -5 ~/sna_final/gcn_c/logs/chain.log'`
- Results when done: ~/sna_final/gcn_c/out/primary/{c_weekly,c_gt_correlations,c_rq1,c_rq4,c_reliability}.csv and summary.json (decision rule); sweep cells in out/sweep_*/light.json.
- Stop: `touch ~/sna_final/gcn_c/STOP` (hard stop Fri 04:50 anyway). Watchdog can pause it (pid registered).
- 20% only prepared (no fitting/scoring); launcher design still to fix at ~13:00 (RULES_20pct.md).
