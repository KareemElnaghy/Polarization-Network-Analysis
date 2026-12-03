#!/bin/sh
# GCN 20% successive halving chain (RULES.md, 4 Dec). Resume-safe. No GT is read here.
cd ~/sna_final/gcn_c_v2 || exit 1
. ~/analysis_v3/rq124_5pct/env.sh
TV=~/sna_final/venv/bin/python
say() { echo "$(date "+%F %T") $*" >> logs/chain.log; }
step() { n=$1; shift; [ -f STOP ] && { say "STOP file: exit"; exit 0; }; "$@" >> logs/$n.log 2>&1; rc=$?; say "$n rc=$rc"; [ $rc -eq 0 ] || { say "chain20 halted at $n"; exit $rc; }; }
step r1_20pct $TV code/gcn_train.py 20pct r1
step round2_20pct $TV code/gcn_select.py 20pct round2
step r2_20pct $TV code/gcn_train.py 20pct r2
step choose_20pct $TV code/gcn_select.py 20pct choose
step chosen_20pct $TV code/gcn_train.py 20pct chosen
step table_20pct $TV code/gcn_select.py 20pct table
say "chain20 complete (training and selection; GT evaluation is a separate step)"
