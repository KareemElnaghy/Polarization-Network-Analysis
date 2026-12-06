#!/bin/sh
# GCN B full + A 20% (exploratory). Resume-safe. Rules: RULES.md. Workers = configs/gcn_v2_full.yaml (6). Stop: touch ~/sna_final/gcn_c_v2/bfull_a20/STOP
R=~/sna_final/gcn_c_v2/bfull_a20
cd $R || exit 1
. ~/analysis_v3/rq124_5pct/env.sh
RQ=~/analysis_v3/rq124_5pct/.venv/bin/python; TV=~/sna_final/venv/bin/python
say() { echo "$(date '+%F %T') $*" >> logs/chain.log; }
[ -f STOP ] && { say "STOP present: exit"; exit 0; }
$RQ code/gcn_prep_full.py >> logs/prep.log 2>&1; rc=$?; say "prep rc=$rc"; [ $rc -eq 0 ] || exit $rc
$TV code/gcn_train_full.py full chosen >> logs/train.log 2>&1; rc=$?; say "train rc=$rc"
