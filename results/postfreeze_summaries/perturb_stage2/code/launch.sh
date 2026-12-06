#!/bin/bash
# usage: launch.sh B|C n   (adds n worker processes; resume-safe)
D=$HOME/sna_final/perturb_stage2; mkdir -p $D/logs; cd $D/code
for i in $(seq 1 $2); do
  if [ "$1" = B ]; then PY=$HOME/analysis_v3/rq124_5pct/.venv/bin/python; ARGS="runB.py --run --reps 5"; else PY=$HOME/sna_final/venv/bin/python; ARGS="runC.py --run --reps 1"; fi
  setsid nohup $PY $ARGS >> $D/logs/$1_$(date +%H%M%S)_$i.log 2>&1 < /dev/null &
  sleep 1
done
