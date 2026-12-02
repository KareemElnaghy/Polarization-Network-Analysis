# Windows restart: steps (written Wed 2 Dec 11:55)

## Before
1. The detached waiter `scripts/ops/stop_when_week_done.ps1` waits until B week 2016-09-12 has its marker (expected about 13:15), then runs `scripts/ops/stop_for_restart.ps1`.
2. Result: `results/ops/stop_for_restart.log`. Restart ONLY if its last line starts with `SAFE TO RESTART`. A popup also says so.
   The next B week may have been opened for a few seconds by then; that is harmless (resume-safe).
3. Commit (pending the user's answer on scope).

## Restart, then log in as the same user
Task `SNA_start_after_restart` runs 1 minute after logon and:
- removes `STOP_B_full`, starts `chain_b_full.sh` in WSL (Ubuntu-24.04). `watch_b_full.sh` starts the 16-bit vLLM server itself
  (`~/pna/scripts/llm/wsl/serve_vllm.sh`, KV_MEM=2684354560 MAX_SEQS=64, port 8000) when /health fails;
- relaunches sentiment-B (`results/sentiment_B_e298552ea126/launch.ps1`, resumable, finished tasks skipped), incwatch, the Windows watchdog.

## If the automatic start did not happen (log: results/ops/start_after_restart.log)
PowerShell, in the repo: `& scripts\ops\start_after_restart.ps1` (needs results/ops/RESTART_PENDING; create it if missing).
vLLM by hand, only if /health stays down after 10 min (WSL):
`KV_MEM=2684354560 MAX_SEQS=64 setsid nohup sh ~/pna/scripts/llm/wsl/serve_vllm.sh > ~/serve_vllm.log 2>&1 &`

## Verify within 15 minutes
- `results/ops/health_state.json`: `b_rows` rises, `problems` empty; ALERTS.log has nothing new.
- `results/labelling_v3/status_B_full.json`: state running, calls_per_s_10min about 13-15.
- `Get-ScheduledTask SNA_* | Get-ScheduledTaskInfo`: checkpoint Thu 3 Dec 12:13, cutoff Fri 4 Dec 04:57 still listed.
- Watchdog adds rows to `D:\SNA_final\reports\health.csv`.
- Add a line to `D:\SNA_final\reports\SCHEDULER_LOG.md`.
- In the chat: recreate the hourly check and the ALERTS watch.

Not tested: a full stop, reboot and automatic start has never been run end to end. The 4080 is not affected; do not log group01 out.
