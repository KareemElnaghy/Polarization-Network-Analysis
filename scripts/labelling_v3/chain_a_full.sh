#!/bin/sh
# Pipeline A full weeks, after the 20% stage (user 2026-11-29). 4080, native Ubuntu, same server and settings as watch_a.sh.
# Waits for "all stages finished" in watch_a.log, then labels the weeks of a_full_queue.txt one at a time with run_a_full.py
# (run_a.py with free --tier). Needs data/worklist_A_full_<week>.jsonl.gz. Stop: touch STOP_A. Halts after 3 failures or a lost GPU.
# usage (on the 4080): setsid nohup sh ~/labelling_v3/chain_a_full.sh >/dev/null 2>&1 < /dev/null &
cd "$HOME/labelling_v3" || exit 1
LOG=chain_a_full.log
say() { echo "$(date '+%F %T') $*" >>"$LOG"; }
server_ok() { curl -s -o /dev/null --max-time 5 http://127.0.0.1:8100/health; }
start_server() {
  say "fp8 server not answering; starting it"
  KV_MEM=2147483648 MAX_SEQS=64 setsid nohup sh "$HOME/quant_check/scripts/quant_check/serve_fp8_4080.sh" >/dev/null 2>&1 < /dev/null &
  for i in $(seq 1 60); do server_ok && break; sleep 5; done
}
say "waiting for the 20% stage to finish"
until grep -q "all stages finished" watch_a.log; do
  [ -f STOP_A ] && { say "STOP_A present, exiting"; exit 0; }
  sleep 120
done
for w in $(cat a_full_queue.txt); do
  ls markers/${w}__A_full__full_${w}.json >/dev/null 2>&1 && continue
  f=data/worklist_A_full_${w}.jsonl.gz
  [ -f "$f" ] || { say "HALTED: missing $f"; echo "chain: missing $f" > HALTED; exit 1; }
  fails=0
  while true; do
    [ -f STOP_A ] && { say "STOP_A present, exiting"; exit 0; }
    nvidia-smi -L >/dev/null 2>&1 || { say "HALTED: GPU not visible"; echo "GPU lost $(date)" > HALTED; exit 1; }
    server_ok || start_server
    say "week $w start"
    "$HOME/vllm-env/bin/python" run_a_full.py --stage full --tier "full_$w" >>"run_a_full_$w.log" 2>&1
    rc=$?
    say "week $w exit rc=$rc"
    [ $rc -eq 0 ] && break
    [ $rc -eq 3 ] && { sleep 10; continue; }
    fails=$((fails + 1))
    [ $fails -ge 3 ] && { say "HALTED: week $w failed 3 times"; echo "chain $w rc=$rc $(date)" > HALTED; exit 1; }
    sleep 30
  done
done
say "queue finished"
