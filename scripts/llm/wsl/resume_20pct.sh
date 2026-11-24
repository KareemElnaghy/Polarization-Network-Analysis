#!/bin/sh
# Resume the paused 20% run (cached pairs are skipped; a new run folder is created). Starts the vLLM server if it is down.
# usage (from Windows, detached): Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','Ubuntu-24.04','-e','sh','/home/ubuntu/pna/scripts/llm/wsl/resume_20pct.sh'
cd "$HOME/pna" || exit 1
mkdir -p logs_llm
exec nice -n 10 "$HOME/pna-env/bin/python" scripts/llm/watch_extraction.py --name tier20pct_vllm -- \
  --backend vllm --rate 0.2 --budget 1000000000 --stop-at 2026-11-26T08:00+02:00 >>logs_llm/watch_tier20pct_vllm.stdout 2>&1
