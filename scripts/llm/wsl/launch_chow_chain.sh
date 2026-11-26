#!/bin/sh
# Overnight labelling chain (2026-11-26), each stage under the relaunching watcher (restarts a crashed run, restarts the vLLM server if
# /health fails; finished pairs are cached so a relaunch only redoes in-flight work):
#   1. 5% tier,  stance2 (stance explanation + stance + affect) -> Pipeline A on 5% with the existing v2 agreement   (~692k calls)
#   2. 20% tier, chow2   (stance explanation + stance + agreement + affect) -> Pipeline A on 20%                    (~3.07M calls)
#   3. 20% tier, v2      remaining pairs of the Pipeline B labels (cached pairs skipped)                              (~2.25M calls)
# Code runs from the Windows checkout; rows go to the main store in ~/pna under their own prompt-version keys.
# usage (from Windows, detached):
#   Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','Ubuntu-24.04','-e','sh','/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/llm/wsl/launch_chow_chain.sh'
# stop the current stage: touch STOP in its newest runs/llm/*_<name> folder (the chain then moves to the next stage);
# stop the whole chain: touch logs_llm/STOP_CHAIN (checked between stages) and the STOP file of the running stage.
cd /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis || exit 1
mkdir -p logs_llm
PY="$HOME/pna-env/bin/python"
STORE="$HOME/pna/data/llm/extractions.sqlite"
SERVE="$HOME/pna/scripts/llm/wsl/serve_vllm.sh"
LOG=logs_llm/chow_chain.log
stage() {  # name, then run_extraction args
  name=$1; shift
  if [ -f logs_llm/STOP_CHAIN ]; then echo "$(date '+%F %T') STOP_CHAIN present, not starting $name" >>"$LOG"; exit 0; fi
  echo "$(date '+%F %T') start $name" >>"$LOG"
  "$PY" scripts/llm/watch_extraction.py --name "$name" --serve "$SERVE" -- --backend vllm --budget 1000000000 --store "$STORE" "$@" \
    >>"logs_llm/watch_$name.stdout" 2>&1
  echo "$(date '+%F %T') end $name rc=$?" >>"$LOG"
}
stage tier5pct_stance2 --rate 0.05 --prompt-version stance2
stage tier20pct_chow2 --rate 0.2 --prompt-version chow2
stage tier20pct_v2 --rate 0.2 --prompt-version v2
echo "$(date '+%F %T') chain finished" >>"$LOG"
