#!/bin/sh
# B spec curve chain: B 5% then B 20%. Resume-safe (per-task json). Deadline: no new task after 21:30 Sun 6 Dec.
cd ~/sna_final/speccurve || exit 1
PY=$HOME/analysis_v3/rq124_5pct/.venv/bin/python
DEAD=$(date -d "2026-12-06 21:30" +%s)
echo "$(date +%T) start B5" >> chain.log
$PY code/run_B.py 5pct 14 $DEAD >> logs_B5.txt 2>&1; echo "$(date +%T) B5 rc=$?" >> chain.log
$PY code/eval_curve.py B_5pct >> logs_evalB5.txt 2>&1; echo "$(date +%T) evalB5 rc=$?" >> chain.log
$PY code/run_B.py 20pct 14 $DEAD >> logs_B20.txt 2>&1; echo "$(date +%T) B20 rc=$?" >> chain.log
$PY code/eval_curve.py B_20pct >> logs_evalB20.txt 2>&1; echo "$(date +%T) evalB20 rc=$?" >> chain.log
