# Chat roster and revival notes (snapshot Sun 2026-11-29 03:23)

## Chats

| Chat | Session id | Owns | Pending |
|---|---|---|---|
| polarization-network-analysis-bd | 293c135a | supervisor ("Josh") | 30-min checks, 04:35 checkpoint (die with this session) |
| RQ3 | 258f66a8 | RQ III 20%, subsampling test | 04:30 summary, 05:00 resume (both detached) |
| polarization-network-analysis-75 | 93b3ea73 | RQ I/II/IV, split20, B 20% sweep, B full | 05:00 sweep resume (on the 4080) |
| RQV | c8a1f4e8 | RQ V, 5% vs 20% comparison | **04:30 rerun timer lives inside this chat** |
| RQIV | 99cfbb48 | RQ IV 20% | blocked, needs direct user approval |
| polarization-network-analysis-a6 | f4a24138 | A/B labelling | monitor_a and qc_loop alerts live inside this chat |
| Machine Checkup | 31f15587 | status questions | nothing known |
| polarization-network-analysis-0c | b30d0859 | not checked | nothing known |
| polarization-network-analysis-5c | a495411d | new, not checked | nothing known |
| pq-crypto-agility-iot-a7 / -9f / -3a | adb2d36b / 9a9e292e / 8a72a876 | other project, not supervised | not checked |

All were idle except the supervisor. Idle is normal while a chat waits on a timer.

## Jobs with no chat in their process chain
- 4080: A labeller and watch_a.sh, split20, resume_0500.sh, pause_resume.sh, run_sub_4080.sh.
- Windows: rq3.subsample, run_sub2.sh, at_0430.sh, mirror_pull.sh, incwatch.py. B full labelling was seen updating its status file.

## Redo if a chat process dies
1. RQV: rerun the tier comparison after 04:30 (`~/analysis_v3/tier_compare/run_tier_compare.py` on the 4080); report seed count.
2. Labelling: restart `scripts/labelling_v3/monitoring/monitor_a.sh 1500` and `qc_loop.sh 30` (stop orphans first, see docs/handoff_labelling.md).
3. Supervisor: recreate the 30-min check and the 04:35 checkpoint.

## Queue state at 04:30 Sun
Queued: 04:30 tier comparison (RQV chat) and RQ III partial summary; 05:00 RQ III 20% chain and B 20% sweep + H2b (4080); split20, A 20%, B full running; incwatch re-scores at new A weeks until 5 Dec.
Not queued: tier comparison with 5 split20 seeds (~06:45); summary updates after 04:35; RQ IV daily; RQ IV A20 arms once A 20% is complete; deferred subsample draws (run_sub2.sh).
Nothing restarts by itself after a reboot; the 4080 power cap and clock lock must be reapplied (docs/handoff_labelling.md). Linger=no on the 4080: do not log group01 out.

## Full-week runs (added 04:55, user: run until stopped)
- B: `scripts/labelling_v3/chain_b_full.sh` in WSL waits for the 3-week watcher, then one week at a time from `data/llm_v3/b_full_queue.txt`. Stop: `results/labelling_v3/STOP_B_full`. Halts if C: < 18 GB free. Log `logs/labelling_v3_B_full.log`.
- A: `~/labelling_v3/chain_a_full.sh` on the 4080 starts after "all stages finished" in watch_a.log, queue `a_full_queue.txt`, labeller `run_a_full.py`. Stop: `STOP_A`. Work lists: `build_worklist_a_full.py` -> `D:\SNA_A_full`, shipped by `ship_a_worklists.sh` (log `D:\SNA_A_full\ship.log`; must show 53 shipped).
- Watcher `incwatch.py` prepares new B weeks itself; DB copy runs via `watch/wsl_backup.py`.
- Supervisor may fix broken jobs without asking (user, 04:40).
- incwatch.py restarted 10:43 with the fix that ships full replies for new weeks.

## STOPPED Tue 1 Dec 14:40 (C: nearly full)
- Network (B) full-week labelling stopped on purpose: do NOT restart without the user. C: fell 21 -> 2 GB; the page file had grown to 52 GB (WSL commit about 45 GB plus the watcher's whole-store export, the likely trigger). Store intact (quick_check ok, 3,515,287 rows; 15 full weeks marked; 07-11 partly labelled, 105k left).
- Resume after freeing at least 25 GB on C: (a Windows restart should shrink the page file): delete results/labelling_v3/STOP_B_full, then in WSL `setsid nohup sh scripts/labelling_v3/chain_b_full.sh &`. First fix the watcher export (incremental, not the whole store).
- incwatch runs with the B part skipped while STOP_B_full exists (A comparisons and the A-20%-complete trigger keep working).
- 15:40: C: briefly at 0 GB; ran `wsl --shutdown` (only the idle labelling server was in it): commit fell 65 -> 39 GB, page file still 52 GB. A Windows restart is needed. After a restart also restart incwatch (`D:\analysis_v3\.venv\Scripts\pythonw.exe D:\analysis_v3\rq124_5pct\watch\incwatch.py`, working dir rq124_5pct).

## Week run (set up Sun 29 Nov ~17:40; user back in a day or two)
- Runs without any chat: A 20% then A full weeks (4080: watch_a.sh -> chain_a_full.sh; stop STOP_A); B full weeks (3090: chain_b_full.sh; stop results/labelling_v3/STOP_B_full); incwatch (Windows; stop watch/STOP_INC; deadline in file extended to 14 Dec, takes effect on its next restart); analysis queue on the 4080 (`~/analysis_v3/rq124_5pct/weekqueue/`, status.json, weekq.log; stop `bash stop.sh`, resume `bash start.sh`; about 28 h from Sun 17:45; results not auto-mirrored to D:). A-20%-complete analysis starts itself from rq124.eval20 while incwatch runs.
- Watch: C: free space (34 GB; B store grows about 1.4 KB per pair, about 13 GB more; chain halts below 18 GB). Late in the week the watcher's whole-store export may get slow or run out of memory.
- Nothing restarts after a reboot; 4080 power cap and clock lock must be reapplied (docs/handoff_labelling.md). Do not log group01 out.

## Replacing the supervisor
A new chat: "You are Josh, the run supervisor. Read docs/supervisor_roster.md and docs/handoff_labelling.md." Role: read-only checks every 30 min, alert on stalls/GPU faults/disk, message other chats only with user approval. Rebuild the check from the job list above (the old script is in this session's scratchpad: C:\Users\admin\AppData\Local\Temp\claude\b713b7c13737e2f0\293c135a-f9ae-475c-b155-5d1c1df5e296\scratchpad\josh_check.sh).

## Revival
Send the supervisor one message first; it then lists live chats (ListAgents), messages them, and compares with this table.
- 21:25 Tue: moved C:\Users\admin\models (17 GB, qwen3.5-27b GGUF) to D:\moved_from_C\models; C: free about 19 GB. Nothing deleted. Candidates to delete need the user's confirmation first.
- Tue 1 Dec 22:25: new supervisor chat (Josh) took over from the expired one per docs/handoff_supervisor.md; hourly check set up; restart reminder due Wed 2 Dec 13:00.

## B full store incident Wed 2 Dec (Josh)
- 02:16:51 the labeller's writer thread died ("database disk image is malformed", table extraction_probs, a hole of zero pages near rowid 3.713M-3.719M). run_b_full kept calling vLLM with nothing saved until 03:36 (about 80 min, about 70k calls lost). Found at the 03:34 check via incwatch "B store backup failed" errors plus the traceback in logs/labelling_v3_B_full.log. Cause unknown (the page file had been under pressure earlier; no disk-full at the time: C: 37 GB free).
- Stopped chain and run 03:36. Salvage (scripts/recover/salvage_b_full.py, log logs/salvage_b_full.log) copied every readable row to a new file: 3,728,431 extractions, 6,158 rows lost (all week 2016-10-17, rowids 3.713M-3.719M), quick_check ok. Swapped in 06:11 (old file kept as data/llm_v3/pipelineB_v2_full.sqlite.corrupt_0202, 4.6 GB, not deleted; delete only with the user's OK). Chain restarted 06:11, week 10-17 re-labels the 115k missing pairs (ETA about 2.4 h). The 16 finished full weeks are intact.
- Lesson: after any B writer traceback or "backup failed" in incwatch.log, check logs/labelling_v3_B_full.log first. The status file keeps showing "running" even with a dead writer thread.

## Monitoring rules and restart (Wed 2 Dec 11:30, user: "make sure what happened does not happen again")
Two misses: the B writer died while status said "running" (80 min lost); overnight W3 scoring failed (rc=1) and W6/W7/W4 never launched, unnoticed for hours because checks waited for completion notices.
Rules for the supervisor:
1. Judge a job by its output (new rows, new files, rc in logs), never by a "running" flag, a "chain finished" line or silence from a worker.
2. Every launched job gets an entry in results/ops/expected.json (output path + due time) and, within 10 min of launch, one look that it produced a log line.
3. Each hourly check starts with `results/ops/ALERTS.log` and `results/ops/health_state.json` ("problems"), then reads the tail of any job log started since the last check.
4. Keep a background watch on ALERTS.log (re-arm after each alert).
Tools: task SNA_health_monitor (every 10 min, scripts/ops/health_monitor.py: store growth, tracebacks, rc!=0, heartbeats, disks, 4080, missing outputs; popup + ALERTS.log; tested 11:25). run_b_full.py now halts everything (writes STOP_B_full "writer failed") if its writer thread dies (backup run_b_full.py.bak_0202; takes effect at the next process start).
PC restart: when the user says go, run `scripts/ops/stop_for_restart.ps1` (up to about 20 min), restart only after it prints SAFE TO RESTART. After login, task SNA_start_after_restart brings back B, sentiment-B, incwatch and the Windows watchdog (only if armed by the stop script; log results/ops/start_after_restart.log). The 4080 is unaffected. Chat timers die: the supervisor chat must recreate its hourly check and the ALERTS watch. Scheduled tasks need a logged-in user.
- Wed 2 Dec 15:20: PC restarted 15:02, automatic start verified; this chat hands over to a new Josh (docs/handoff_supervisor.md); its hourly timer deleted.
- Wed 2 Dec 15:25: new supervisor chat (Josh) replaced the previous one per docs/handoff_supervisor.md; hourly check (minute 7) and ALERTS watch armed.
- Wed 2 Dec 19:20: handoff rewritten in docs/handoff_supervisor.md for a new Josh; this chat's cron jobs and watches should be stopped once the new Josh has taken over.
- Wed 2 Dec 20:55: no new supervisor yet; this chat continues (user said "continue") and is now running the GCN v2 ground-truth evaluation. A new Josh should not start it a second time.
