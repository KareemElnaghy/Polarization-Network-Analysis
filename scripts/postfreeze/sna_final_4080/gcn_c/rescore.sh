#!/bin/sh
cd ~/sna_final/gcn_c || exit 1
say() { echo "$(date "+%F %T") $*" >> logs/rescore.log; }
PY=$HOME/analysis_v3/rq124_5pct/.venv/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
nice -n 19 $PY s3_score.py --tag primary > logs/s3_primary.log 2>&1 & P=$!; sh $HOME/sna_final/_jobs/register.sh gcn_c $P; wait $P; say "s3 primary rc=$?"
for f in out/sweep_*.json; do T=$(basename $f .json); nice -n 19 $PY s3_score.py --tag $T --light > logs/${T}_s3.log 2>&1 & P=$!; sh $HOME/sna_final/_jobs/register.sh gcn_c $P; wait $P; say "sweep $T rc=$?"; done
say "rescore finished"
