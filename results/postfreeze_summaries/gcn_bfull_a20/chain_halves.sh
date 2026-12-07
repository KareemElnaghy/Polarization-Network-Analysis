#!/bin/sh
# B full + A 20% split-half reliability (7 Dec). Waits for the A3-arm halves chain, then prep (7 shards), train (28 workers), table. Writes only under bfull_a20/{cache/full_s*h*,out/full_halves,logs}.
cd ~/sna_final/gcn_c_v2/bfull_a20 || exit 1
. ~/analysis_v3/rq124_5pct/env.sh
export GCN_WORKERS=28
say() { echo "$(date "+%F %T") $*" >> logs/chain.log; }
until grep -q "a3 halves table rc" ~/sna_final/gcn_c_v2/a3arm/logs/chain.log; do sleep 20; done
say "bfull halves prep start"
RQ=~/analysis_v3/rq124_5pct/.venv/bin/python
for i in 0 1 2 3 4 5 6; do nice -n 5 $RQ code/gcn_prep_full_halves.py $i 7 >> logs/halves_prep_$i.log 2>&1 & done
wait
n=$(cat cache/full_s*h*/*.done 2>/dev/null | wc -l); say "bfull halves prep finished, done files: $(ls cache/full_s*h*/*.done | wc -l)"
say "bfull halves train start"; nice -n 5 ~/sna_final/venv/bin/python code/gcn_halves_train_full.py train >> logs/halves_train.log 2>&1; rc=$?; say "bfull halves train rc=$rc"; [ $rc -eq 0 ] || exit $rc
~/sna_final/venv/bin/python code/gcn_halves_train_full.py table >> logs/halves_table.log 2>&1; say "bfull halves table rc=$?"
