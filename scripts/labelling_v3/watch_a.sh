#!/bin/sh
# Watcher for Pipeline A on the 4080 (native Ubuntu, fp8). Stages in order: 5% one-shot -> 5% thinking pass on side comments
# -> 20% event weeks first, each week one-shot + thinking (decision 2026-11-27).
# Restarts the fp8 server (serve_fp8_4080.sh, KV 2 GiB, 64 sequences) when /health fails. A stage that exits non-zero other than a server outage
# is retried at most twice; then the watcher stops and writes HALTED (stop and report, no blind retries). STOP_A stops everything.
# usage (on the 4080): setsid nohup sh ~/labelling_v3/watch_a.sh >/dev/null 2>&1 < /dev/null &
cd "$HOME/labelling_v3" || exit 1
LOG=watch_a.log
say() { echo "$(date '+%F %T') $*" >>"$LOG"; }
# GPU lost (Xid 79) needs a reboot: halt at once instead of retrying
gpu_ok() { nvidia-smi -L >/dev/null 2>&1; }
check_gpu() { gpu_ok && return 0; say "GPU not visible to the driver; HALTED"; echo "GPU lost $(date)" > HALTED; exit 1; }
server_ok() { curl -s -o /dev/null --max-time 5 http://127.0.0.1:8100/health; }
start_server() {
  say "fp8 server not answering; starting it"
  KV_MEM=2147483648 MAX_SEQS=64 setsid nohup sh "$HOME/quant_check/scripts/quant_check/serve_fp8_4080.sh" >/dev/null 2>&1 < /dev/null &
  for i in $(seq 1 60); do server_ok && break; sleep 5; done
  server_ok && say "server up" || say "server still down"
}
say "watcher start"
# a run_a started by a previous watcher is left to finish first
while pgrep -f "[r]un_a.py --stage" >/dev/null; do sleep 30; done
for spec in "oneshot 5pct calendar" "think 5pct calendar" "full 20pct events"; do
  set -- $spec
  fails=0
  while true; do
    [ -f STOP_A ] && { say "STOP_A present, exiting"; exit 0; }
    check_gpu
    server_ok || start_server
    say "stage $1 $2 start"
    "$HOME/vllm-env/bin/python" run_a.py --stage "$1" --tier "$2" --order "$3" >>"run_a_$1_$2.log" 2>&1
    rc=$?
    say "stage $1 $2 exit rc=$rc"
    [ $rc -eq 0 ] && break
    check_gpu
    if [ $rc -eq 3 ]; then sleep 10; continue; fi
    fails=$((fails + 1))
    if [ $fails -ge 3 ]; then say "stage $1 $2 failed 3 times; HALTED"; echo "$1 $2 rc=$rc $(date)" > HALTED; exit 1; fi
    sleep 30
  done
done
say "all stages finished"
