# Sentiment baseline suite: REPORT (in progress)

Exploratory job, so there is no freeze file. Outputs: D:\SNA_gt\sentiment_suite\. Scripts: scripts/sentiment_suite/.

## Run rules (written before any work started)

### Machine
16 logical cores (os.cpu_count()).
- Thread budget = max(2, floor(0.30 × 16)) = 4, capped at 6, so 4.
- Workers = max(1, 4 // 2) = 2, each limited to 2 threads (OMP/MKL/OPENBLAS/NUMEXPR_NUM_THREADS=2, torch.set_num_threads(2)).
- All processes run at BELOW_NORMAL priority (psutil). They never use IDLE priority.

### Load guard (checked every 30 s, system CPU averaged over the last minute)
- Above 60%: no new chunks are handed out until load is back under 50%.
- Above 75%: everything pauses until load is under 50%.

### Hand brakes
- `D:\SNA_gt\PAUSE_SUITE` present: pause at the next chunk.
- `D:\SNA_gt\THROTTLE_SUITE` containing 1, 2 or 3: use at most that many workers.
- `runs/PAUSE_ALL` present: pause.
- The job resumes automatically once these files are removed.

### vLLM guard
- The newest `serve_*.log` under `\\wsl.localhost\Ubuntu-24.04\home\ubuntu\vllm_logs\` is read (read-only) at the start and every 10 minutes.
- If generation throughput falls more than 10% below the first reading, the job drops to 1 worker.
- If it is still low 10 minutes later, the whole job pauses.

### Safety checks (before every chunk and every 2 minutes)
- System free RAM must stay above 8 GB.
- D: free space must stay above 25 GB.
- `runs/PAUSE_ALL` must be absent.
- If a check fails, the job waits up to 10 minutes and then pauses the task.
- The job's own memory stays under 8 GB; no new tasks are handed out above 6 GB.
- If C: free space drops below 2.5%, the job stops and reports.
- The disk rule is applied to D: for this job only (user approval), reusing the mechanism in scripts/crossside_v2/.

### Isolation
- CPU only: CUDA_VISIBLE_DEVICES="" always.
- Model inference runs only in D:\SNA_gt\tox_venv. Torch and transformers are never imported in the main .venv.
- TEMP, TMP, PIP_CACHE_DIR, HF_HOME, TORCH_HOME and MPLCONFIGDIR point to D: folders, set in the child-process environment only.

### Step 0: wait rules
- Start only when D:\SNA_gt\final\validation_report.md and D:\SNA_gt\final\GROUND_TRUTHS.md both exist AND runs/final/status.json shows a finished state (ok, failed or blocked).
- Start at once if `D:\SNA_gt\START_SUITE_NOW` exists.
- Poll every 2 minutes with a file check only.
- Log the state every 10 minutes.
- Wait at most 180 minutes and never past 14:00 Cairo. The wait started at 00:55 Cairo, so the limit is 03:55 Cairo.
- If the final package is still running at the limit, start with 1 worker.
- Hard stop: everything finished or cleanly checkpointed by Sat 28 Nov 17:00 Cairo.

## Judgement calls
1. While waiting, I only read existing scripts (read-only) and wrote new script files. I loaded no data and ran nothing that used real CPU, apart from one read of four parquet schemas (metadata only, under a second).
2. **Text and subreddit.**
   - The reply table has neither text nor subreddit.
   - `edges_5pct_labelled.parquet` carries `body`. In the RQ III build (`D:\analysis_v3\repo\rq3\build_edges.py` → `src/algorithms/llm/data.py::load_shared`), `body` is `body_clean` renamed. VADER (`rq3/prep_replies.py`) was computed on exactly this text, untruncated. Part B scores the same text.
   - Subreddit comes from `data/processed/edges_sampled/rate=0.05`, joined by comment_id; this is the sample the labeller drew from.
   - The whole 5% table is the GT2 venue (r/politics + r/PoliticalDiscussion), so the gaps are computed on the same venue as GT2.
3. **Unit for the gaps.** Replies where both author and target have a side label (venue=shared/set=main; dem = left, rep = right). Heavy posters of the week count as unlabelled at both ends, exactly as GT2.
4. **Gap machinery.** `scripts/gt2_v4/v4lib.py` `engine()` is imported unchanged: 100 label permutations per week, 200 user-bootstrap draws, halves, gap, absolute gap.
   - Seed key: `sentiment_suite:<model>:<week>`.
   - outside_null means |excess| > 2 null sd, the GT2 (gt2lib) rule.
5. **Comparisons, event tests and reliability** use the 51 full weeks (2016-01-04 to 2016-12-19), as every earlier GT job. The two partial end weeks are in the CSVs but flagged `partial`.
   - The test code is copied from `scripts/crossside_v2/v2analysis.py`.
   - Odd/even split: crc32(comment_id) & 1, the GT2 v4 rule.
6. **Part B work order.** Replies are scored in hash deciles: decile = (crc32(comment_id) mod 100) div 10.
   - Wherever scoring stops, the finished deciles form the same deterministic subsample in every week.
   - The benchmark sets a planned fraction (a multiple of 10%) for both models.
7. **Detached chain.** At 01:15 Cairo the session-bound waiter was replaced by one detached process, `scripts/sentiment_suite/chain.py`, so the job finishes even if the chat session ends. It runs the wait (same rules, same 03:55 limit), then Part A, then the venv and downloads, benchmark, scoring and Part B analysis, then AUTO_SUMMARY.md.
   - One-line notes for the user go to D:\SNA_gt\sentiment_suite\NOTES_FOR_USER.md.
   - Scoring stops handing out chunks at 15:45 Cairo so the analysis fits before the 17:00 hard stop.
