#!/bin/sh
cd ~/sna_final/gcn_c_v2/a3arm || exit 1
. ~/analysis_v3/rq124_5pct/env.sh
export A3ARM_HARD_STOP="2026-12-07 20:00:00" GCN_WORKERS=28
say() { echo "$(date "+%F %T") $*" >> logs/chain.log; }
say "a3 halves prep start"; ~/sna_final/venv/bin/python code/a3arm_halves_prep.py >> logs/halves_prep.log 2>&1; rc=$?; say "a3 halves prep rc=$rc"; [ $rc -eq 0 ] || exit $rc
say "a3 halves train start"; nice -n 5 ~/sna_final/venv/bin/python code/a3arm_halves_train.py train >> logs/halves_train.log 2>&1; rc=$?; say "a3 halves train rc=$rc"; [ $rc -eq 0 ] || exit $rc
~/sna_final/venv/bin/python code/a3arm_halves_train.py table >> logs/halves_table.log 2>&1; say "a3 halves table rc=$?"
