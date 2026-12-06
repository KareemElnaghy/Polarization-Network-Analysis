#!/bin/sh
cd ~/selfcons
for arm in P S Q; do
  r=1,2,3
  python3 selfcons.py --pipeline A --arm $arm --reps $r --sample sample.jsonl --db rows_A.sqlite --status status_A.json >> run_A.log 2>&1 || { echo "arm $arm rc=$?" >> run_A.log; exit 1; }
done
echo ALLDONE >> run_A.log
