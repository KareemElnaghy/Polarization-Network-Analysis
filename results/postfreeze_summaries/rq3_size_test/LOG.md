# Size test (EXPLORATORY, D20)
- 2026-11-29 00:15 user: test whether sample size changes the RQ III result; run on the Windows PC (the 4080 is busy until next week).
- Why: the 5% and 20% samples are independent thread draws (19.8% of 5% comments, 23.7% of 5% threads are in 20%), so 5% vs 20% alone
  cannot separate size from draw luck. Already visible: between-week sd of P_B is 0.026 (llm_bin) at 5% vs 0.0099 at 20%.
- Design: random thread subsamples of the 20% replies (1/4 = 5%-sized x 30 draws, 1/2 = 10%-sized x 15 draws), 51 full weeks, llm_bin +
  vader3, frozen point scoring (restarts 10, seed 0, R_null 20; no Eigensign). Smoke test 2016-03-14 at full 20%: topology and F_obs identical
  to the 20% point output. Delta per draw vs every GT series (package e298552ea126, provisional), levels + diff, vs the real 20% delta.
- Code rq3/subsample.py; driver run_sub.sh (12 workers, below-normal, keep-awake, eval every 30 min -> SIZE_TEST.md).
- 2026-11-29 01:02 reordered (user): 20 x 5%-sized draws first -> FIRST_SUMMARY.md as soon as complete (driver checks every 2 min), then 15 x 10%-sized, then 5% draws 20-29. 97 finished tasks of draw 05 d00 kept.
- 2026-11-29 01:45 SPLIT of the first batch (user): the 20 x 5%-sized draws are shared between this PC and the 4080's idle CPU cores.
  - Same seeds (thread sample = stable_seed("subsample", frac, draw); null seed = stable_seed("null", week, arm, frac, draw)) and same task
    list on both machines. Windows runs the full order forward (5% d00 -> d19, then 10% d00-d14, then 5% d20-d29); the 4080 runs only the
    first batch, draws in reverse (d19 -> d00). Outputs are synced both ways every 5 min (staging dir + mv); each machine skips a task whose
    output exists at submission, so the two meet in the middle (a task can occasionally run on both; results are identical).
  - Machine independence checked: 05 d00 2016-01-04 llm_bin recomputed on the 4080 = Windows output to the last digit (P_B -0.0070433750678447,
    F_obs 79.542857142857..., F_null_mean 78.986525419...). 4080 input replies.parquet sha256 312c19ddf53c (same file).
  - 4080 limits: CPU only (CUDA_VISIBLE_DEVICES=""), nice 19, at most 6 tasks (1 thread each) in flight until 03:00, then at most 12; systemd
    user scope rq3-sub-4080 MemoryMax 12G. Code: rq3/subsample.py run --first-only --reverse --cap-before 6 --cap-until "2026-11-29 03:00".
  - Labelling guard (run_sub_4080.sh, log ~/analysis_v3/rq3_sub/guard.log): every 10 min the mean speed_vs_measured of the A labeller over
    the last 10 min (~/labelling_v3/gpu_log.csv, read-only) vs a fixed baseline = median of the six 10-min means in the hour before start
    (1.070 1.051 0.952 1.014 0.960 0.919 -> 0.987). Below 95% (0.938) -> the 4080 part is stopped at once. speed_vs_measured is used, not raw
    calls/s, because raw calls/s swings 2.8-44/s with the labelling phase (A2 thinking vs A1/A3); natural 10-min dips of ~5% occur, so the
    guard may stop the 4080 part without a real slowdown (Windows then finishes the batch alone).
  - FIRST_SUMMARY.md is written as soon as all 2040 first-batch outputs are on Windows (checked every 2 min); then the 4080 part is told to stop
    and Windows continues with the 10%-sized draws. Windows driver: run_sub2.sh (replaces run_sub.sh after the old run drained).
- 2026-11-29 02:11 user: cut the first batch from 20 to 10 x 5%-sized draws to move on to other RQs. FIRST_SUMMARY.md uses draws d00-d09 (+ min-max range, as 10th-90th is rough with 10); the run stops after it (STOP_SUB). 10%-sized draws and 5% d10+ deferred (resumable with run_sub2.sh).
- 2026-11-29 03:11 supervisor request (user "go", Sun 03:05), 05:00 deadline:
  - 20% chain paused at 03:11:13 right after split reached 265/265 (scope stopped; 20/265 noise outputs kept). evaluate/report rerun after an
    E1 fix (117 of 150 with a model-drafted reference label pairs are not in the 20% draw -> E1 skipped there). Resume: pause_resume.sh relaunches it at 05:00.
  - 4080 part restarted after the pause: d00-d09 only (FIRST_N 10, reverse), 12 workers, nice 19, CPU only, MemoryMax 12G. STOP_SUB on the
    4080 removed at start; Windows still stops after its 10 draws (FIRST_SUMMARY.md -> STOP_SUB here + on the 4080).
  - Guard v2 by phase (gpu_log col 9 calls/s < 4 = A2 thinking): A2 -> stop only if the 10-min svm mean < 0.88; other phases -> 95% of the
    non-A2 baseline (median of 10-min means with calls/s >= 4 over the last 6 h = 0.960 -> 0.912).
  - at_0430.sh writes FIRST_SUMMARY.md at 04:30 from the complete draws (marked PARTIAL n of 10) unless the full one exists.
  - GT package declared FROZEN by the user (D:\SNA_gt\final\FROZEN.md, csv sha256 e298552ea126 unchanged): size-test outputs tagged frozen.
