#!/bin/sh
# GCN A3-signs arm (exploratory). Resume-safe. Usage on the 4080:  setsid nohup sh ~/sna_final/gcn_c_v2/a3arm/code/run_a3arm.sh 20pct > /dev/null 2>&1 < /dev/null &
# Josh decides when; the 4080 week queue is busy. Workers = configs/gcn_v2_<size>.yaml in this folder (set to 12). Stop: touch ~/sna_final/gcn_c_v2/a3arm/STOP
SIZE=${1:-20pct}
R=~/sna_final/gcn_c_v2/a3arm
cd $R || exit 1
. ~/analysis_v3/rq124_5pct/env.sh
TV=~/sna_final/venv/bin/python
say() { echo "$(date '+%F %T') $*" >> logs/chain.log; }
[ -f STOP ] && { say "STOP file present: exit"; exit 0; }
$TV code/a3arm_prep.py $SIZE >> logs/prep_$SIZE.log 2>&1; rc=$?; say "prep_$SIZE rc=$rc"; [ $rc -eq 0 ] || exit $rc
$TV code/gcn_train_a3arm.py $SIZE chosen >> logs/train_$SIZE.log 2>&1; rc=$?; say "train_$SIZE rc=$rc"
