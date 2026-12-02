#!/bin/sh
# Watcher for Pipeline B FULL-data weeks on the 3090 (WSL); copy of watch_b.sh for run_b_full.py (exploratory, user request 2026-11-28).
# Relaunches after a crash or server outage; restarts the 16-bit vLLM server (scripts/llm/wsl/serve_vllm.sh, unchanged) when /health fails.
# Stops on exit code 0 or when results/labelling_v3/STOP_B_full exists.
# usage (WSL, detached): WEEKS=2016-11-07,2016-02-01 setsid nohup sh .../scripts/labelling_v3/watch_b_full.sh >/dev/null 2>&1 &
R=/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis
cd "$R" || exit 1
LOG=logs/labelling_v3_B_full.log
mkdir -p logs results/labelling_v3
say() { echo "$(date '+%F %T') $*" >>"$LOG"; }
say "watcher start (weeks $WEEKS)"
while true; do
  [ -f results/labelling_v3/STOP_B_full ] && { say "STOP file, exiting"; exit 0; }
  if ! curl -s -o /dev/null --max-time 5 http://127.0.0.1:8000/health; then
    say "16-bit server not answering; starting it"
    KV_MEM=2684354560 MAX_SEQS=64 setsid nohup sh "$HOME/pna/scripts/llm/wsl/serve_vllm.sh" >/dev/null 2>&1 < /dev/null &
    for i in $(seq 1 60); do curl -s -o /dev/null --max-time 5 http://127.0.0.1:8000/health && break; sleep 5; done
    say "server health: $(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8000/health)"
  fi
  say "run start"
  "$HOME/pna-env/bin/python" scripts/labelling_v3/run_b_full.py --weeks "$WEEKS" >>"$LOG" 2>&1
  rc=$?
  say "run exit rc=$rc"
  [ $rc -eq 0 ] && { say "finished"; exit 0; }
  sleep 20
done
