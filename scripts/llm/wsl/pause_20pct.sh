#!/bin/sh
# Pause the 20% vLLM run cleanly (e.g. to use the machine): STOP file -> in-flight requests finish, writes flushed, manifest written
# as partial, watcher does not relaunch. With --free-gpu also stops the vLLM server afterwards (frees ~20 GB VRAM).
# usage: wsl -d Ubuntu-24.04 -e sh ~/pna/scripts/llm/wsl/pause_20pct.sh [--free-gpu]      resume: resume_20pct.sh
cd "$HOME/pna" || exit 1
RUN=$(ls -d runs/llm/*_tier20pct_vllm 2>/dev/null | tail -1)
[ -n "$RUN" ] || { echo "no tier20pct_vllm run yet"; exit 1; }
touch "$RUN/STOP"; echo "STOP written to $RUN"
while pgrep -f "watch_extraction.py --name tier20pct_vllm" >/dev/null; do sleep 5; done
echo "20% run stopped: $(cat "$RUN/status.json")"
if [ "$1" = "--free-gpu" ]; then pkill -INT -f "bin/vllm serve"; echo "vLLM server stopping"; fi
