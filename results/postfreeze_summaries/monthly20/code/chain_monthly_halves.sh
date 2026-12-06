#!/bin/sh
cd ~/sna_final/gcn_c_v2 || exit 1
. ~/analysis_v3/rq124_5pct/env.sh
say() { echo "$(date "+%F %T") $*" >> logs/chain.log; }
say "monthly halves prep start"; nice -n 5 ~/analysis_v3/rq124_5pct/.venv/bin/python code/gcn_monthly_halves_prep.py >> logs/monthly_halves_prep.log 2>&1; rc=$?; say "monthly halves prep rc=$rc"; [ $rc -eq 0 ] || exit $rc
say "monthly halves train start"; GCN_WORKERS=10 nice -n 5 ~/sna_final/venv/bin/python code/gcn_monthly_halves_train.py train >> logs/monthly_halves_train.log 2>&1; rc=$?; say "monthly halves train rc=$rc"; [ $rc -eq 0 ] || exit $rc
~/sna_final/venv/bin/python code/gcn_monthly_halves_train.py table >> logs/monthly_halves_table.log 2>&1; say "monthly halves table rc=$?"
