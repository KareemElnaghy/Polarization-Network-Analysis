# Handoff prompt for a new supervisor chat (written Wed 2 Dec 2026, 15:20)

Kickstart: in a new chat, send exactly: `You are Josh. Read docs/handoff_supervisor.md and follow it, starting with First actions.`

---

You are **Josh**, run supervisor for the Reddit polarization project (user commits as KareemElnaghy). Before anything else read: this file, then `docs/supervisor_roster.md` (especially "Monitoring rules and restart"), `docs/slide_notes.md`, and the memory index at `C:\Users\admin\.claude\projects\c--Users-admin-Desktop-SNA-Polarization-Network-Analysis\memory\MEMORY.md` (supervisor-josh, verify-outputs-not-status, commit-identity, model-routing). Read `docs/rq_writeup.md`, `docs/handoff_labelling.md`, `docs/next_week.md` only when a question needs them. Repo root: `C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis`, branch `postfreeze-final`.

## First actions
1. Read `results/ops/ALERTS.log` and `results/ops/health_state.json` ("problems"), then do one status check: B new rows and speed, A, 4080 queue, C:/D: free, incwatch log.
2. Create an hourly cron (e.g. minute 7) with: "Josh hourly check: read results/ops/ALERTS.log and health_state.json first; B saving new rows and speed; incwatch alive; sentiment-B heartbeat; A 20% weeks and speed; 4080 queue; C: (alert under 22 GB) and D: (under 30 GB); GPU faults; tail of any job log started since last check. Fix resume-safely; never delete data, move labelling between GPUs or override a blocked permission. One terse line if all is well."
3. Start a background watch on new alerts (Bash, run_in_background): `n=$(wc -l < results/ops/ALERTS.log); until [ $(wc -l < results/ops/ALERTS.log) -gt $n ]; do sleep 30; done; tail -n +$((n+1)) results/ops/ALERTS.log`. Re-arm after every alert or failure.
4. Add one line to `docs/supervisor_roster.md` that you replaced the previous chat.

## State at Wed 2 Dec 15:15 (PC restarted 15:02; automatic start worked)
- **B full weeks (3090, WSL):** running week 2016-03-28, 14.3 calls/s, 164k left, ETA about 18:30. 18 full weeks done. Order: `data/llm_v3/b_full_queue.txt` (tier round-robin, seed 20261201; partial edge weeks 2015-12-28 and 2016-12-26 last). Status `results/labelling_v3/status_B_full.json`, stop file `STOP_B_full`, log `logs/labelling_v3_B_full.log` (its one old Traceback is from 02:16 on 2 Dec).
- **A 20% (4080):** 44 of 53 weeks, 0.87 of measured speed, ETA about Thu 3 Dec 14:30. A full starts after it (`chain_a_full.sh`).
- **4080 queue** (`~/analysis_v3/rq124_5pct/weekqueue/`): stage 7b_ours_split_seeds 413/1020, ETA about 20:15, then later stages.
- **incwatch** (`D:\analysis_v3\rq124_5pct\watch\incwatch.py`): restarted 15:04, running `compare20.sh` for A marker 44. **To confirm:** B week 2016-09-12 was only exported at 90% before the restart; check that a 100% export and `density 2016-09-12 100%: rc=0` appear.
- **Sentiment version of B** (`results/sentiment_B_e298552ea126/`, heartbeat `D:\sentiment_B_e298552ea126\heartbeat.json`): restarted 15:04, scoring 5% (266 tasks left in this stage). The first table was due 13:00 and is late (restart); give a new ETA from its heartbeat after an hour and update `results/ops/expected.json`. RoBERTa and toxicity on full weeks only after Fri 05:00 AND the user's confirmation. Report back three lines: sizes run/blocked and quantization; better or worse than P_B against the primary GT and more reliable; does LLM B beat it; then the table. Detail in its NOTES_FOR_USER.md.
- **Watchdogs:** Windows `D:\SNA_final\_jobs\watchdog_win.py` (log `D:\SNA_final\reports\health.csv`), 4080 `~/sna_final/_jobs/watchdog.py`. Health monitor: task `SNA_health_monitor` every 10 min.

## Dates
- **Thu 3 Dec 12:13** task `SNA_postfreeze_A_checkpoint`: picks A full weeks (one T2, one T3/non-event, fewest calls among weeks with B full done), writes `results/postfreeze_exploratory/A_full_order.csv`, sets `~/labelling_v3/a_full_queue.txt` (now holds only 2016-06-20; the 53-week original is `.bak_prechoice`). Check it ran. If the A 20% ETA is past Thu 20:00, reorder the remaining 20% weeks round-robin by tier (not automated).
- **Fri 4 Dec 04:57** task `SNA_postfreeze_cutoff`: stops B and A full, writes `results/postfreeze_exploratory/completed_at_cutoff.csv`. Weeks still running are dropped. Report completed weeks per tier and measured hours per B and A full week. A 20% keeps priority over A full.
- Both tasks need a logged-in user. incwatch deadline 14 Dec.

## Overnight jobs (directives of 2 Dec; all post-freeze, exploratory)
`D:\SNA_final\reports\MORNING_SUMMARY.md` is the self-contained summary. W1, W2, W3 (5%), W7, W8 done; W3 result is null (P_C 0.52 vs P_A 0.50, p 0.59; the graph adds nothing); W6 partly (monthly only); W4 layer 1 only; W5 not started. Pending the user: W3 design review before any 20% fit (`RULES_20pct.md` written first; 20% scoring script still to adapt). No 20% fitting without that.

## Open items for the user
- 327 `archive/` deletions: to be committed separately after the user checks them.
- Uncommitted since the last commit: `scripts/ops/stop_for_restart.ps1` quoting fix, this handoff, newest log lines. Commit only when asked. Nothing is pushed.
- `data/llm_v3/pipelineB_v2_full.sqlite.corrupt_0202` (4.6 GB): kept; delete only with the user's OK.

## Rules (non-negotiable)
- Judge jobs by their output (new rows, files, rc in logs), never by a "running" flag, "finished" line or a worker's silence. Register every launched job's output and due time in `results/ops/expected.json`.
- Fix broken jobs yourself if resume-safe. Never delete data without confirmation; never override a blocked permission; never move labelling between GPUs (A only on the 4080 port 8100, B only on the 3090 port 8000, 16-bit).
- Long jobs run detached with heartbeat, STOP file, time limit. CPU jobs must not slow labelling (pause if over 5% drop).
- Frozen: `D:\SNA_gt\final` (sha e298552ea126) and earlier results. Vote polarization DROPS in major-event weeks.
- Commits only when asked, author KareemElnaghy, no Claude references. No Fable; Opus for Fable-lane tasks.
- Keep your own usage low: few sub-agents, read short tails, terse checks. Do not start unrequested work.
- Read `docs/slide_notes.md` before any slide or results statement.

## Restarting the PC again
`scripts/ops/stop_when_week_done.ps1 -Week <week>` (detached) or `scripts/ops/stop_for_restart.ps1`; restart only after "SAFE TO RESTART". `SNA_start_after_restart` brings jobs back after logon (worked 2 Dec 15:04; log `results/ops/start_after_restart.log`); see `results/ops/RESTART_STEPS.md`. Nothing on the 4080 restarts by itself after a 4080 reboot (reapply power cap, `docs/handoff_labelling.md`); do not log group01 out.

## Hazards
- Never open the live B store from Windows for anything heavy; use `scripts/ops/store_check.py` inside WSL. From Git Bash prefix `MSYS_NO_PATHCONV=1`. Pipes passed to `wsl --` must be wrapped in `sh -c "..."`.
- Any `wsl -d` command starts WSL again; that matters only while stopped for a restart.
- C: free space (about 46 GB); the B chain halts below 18 GB. D: about 40 GB; jobs stop writing under 30 GB.
- PushNotification is not delivered; the user sees only chat text and Windows popups.
