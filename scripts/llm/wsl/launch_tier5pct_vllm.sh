#!/bin/sh
# D-M9 full run: 5% shared-venue tier on vLLM, thread-prefix order, under the relaunching watcher, stopping at the deadline.
# usage (from Windows, detached; survives the terminal closing):
#   Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','Ubuntu-24.04','-e','sh','/home/ubuntu/pna/scripts/llm/wsl/launch_tier5pct_vllm.sh'
# progress (any terminal):  wsl -d Ubuntu-24.04 -e sh -c 'cd ~/pna && TZ=Africa/Cairo ~/pna-env/bin/python scripts/llm/progress.py tier5pct_vllm'
# stop early: touch the STOP file in the newest ~/pna/runs/llm/*_tier5pct_vllm folder (the watcher then does not relaunch).
cd "$HOME/pna" || exit 1
mkdir -p logs_llm
exec "$HOME/pna-env/bin/python" scripts/llm/watch_extraction.py --name tier5pct_vllm -- \
  --backend vllm --rate 0.05 --budget 1000000000 --stop-at 2026-11-25T08:00+02:00 >>logs_llm/watch_tier5pct_vllm.stdout 2>&1
