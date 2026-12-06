#!/bin/sh
cd /tmp
S=/mnt/d/SNA_final/selfcons
for arm in P S Q; do
  $HOME/pna-env/bin/python $S/code/selfcons.py --pipeline B --arm $arm --reps 1,2,3 --sample $S/raw/sample.jsonl --db $S/raw/rows_B.sqlite --status $S/raw/status_B.json >> $S/raw/run_B.log 2>&1 || { echo "arm $arm rc=$?" >> $S/raw/run_B.log; exit 1; }
done
echo ALLDONE >> $S/raw/run_B.log
