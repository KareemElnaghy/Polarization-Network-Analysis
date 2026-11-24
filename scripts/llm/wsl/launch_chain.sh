#!/bin/sh
# D-M10 chain: after tier5pct_vllm -> Pipeline A + B (continuous_llm) on it, and the 20% tier (nice +10, stops 2026-11-26 08:00).
# usage (from Windows, detached): Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','Ubuntu-24.04','-e','sh','/home/ubuntu/pna/scripts/llm/wsl/launch_chain.sh'
cd "$HOME/pna" || exit 1
mkdir -p logs_llm
exec "$HOME/pna-env/bin/python" scripts/llm/chain_after_5pct.py >>logs_llm/chain_5pct.stdout 2>&1
