#!/bin/sh
# Pipeline C v2 chain (detached). POST-FREEZE, EXPLORATORY. Resume-safe: rerun any time; finished files are skipped.
cd ~/sna_final/gcn_c_v2 || exit 1
. ~/analysis_v3/rq124_5pct/env.sh
RQ=~/analysis_v3/rq124_5pct/.venv/bin/python; TV=~/sna_final/venv/bin/python
say() { echo "$(date '+%F %T') $*" >> logs/chain.log; }
step() { # name, command...
  n=$1; shift
  [ -f STOP ] && { say "STOP file: exit"; exit 0; }
  "$@" >> logs/$n.log 2>&1; rc=$?; say "$n rc=$rc"; [ $rc -eq 0 ] || { say "chain halted at $n"; exit $rc; }
}
run_size() {
  S=$1
  step prep_$S $RQ code/gcn_prep.py $S
  step grid_$S $TV code/gcn_train.py $S grid
  step choose_$S $TV code/gcn_select.py $S choose
  step variants_$S $TV code/gcn_train.py $S chosen
  step table_$S $TV code/gcn_select.py $S table
}
[ -f out/t0_5pct ] || date +%s > out/t0_5pct
run_size 5pct
[ -f out/t1_5pct ] || date +%s > out/t1_5pct
[ -f code/gcn_eval.py ] && step eval_5pct $RQ code/gcn_eval.py 5pct
E=$(( $(cat out/t1_5pct) - $(cat out/t0_5pct) )); say "5pct training+selection wall seconds $E"
if [ $E -ge 7200 ] && [ ! -f RUN_20PCT ]; then say "5pct took 2 h or more: 20pct not started (touch RUN_20PCT to force)"; exit 0; fi
run_size 20pct
[ -f code/gcn_eval.py ] && step eval_20pct $RQ code/gcn_eval.py 20pct
# add A 20% weeks as they finish
while [ $(ls cache/20pct/*.done | wc -l) -lt 51 ] && [ "$(date '+%F %T')" \< "2026-12-05 18:00:00" ] && [ ! -f STOP ]; do
  sleep 900
  before=$(ls cache/20pct/*.done | wc -l)
  $RQ code/gcn_prep.py 20pct >> logs/prep_20pct.log 2>&1 || { say "prep_20pct retry later (rc=$?)"; continue; }
  now=$(ls cache/20pct/*.done | wc -l)
  [ $now -gt $before ] || continue
  say "20pct weeks $before -> $now"
  step variants_20pct $TV code/gcn_train.py 20pct chosen
  step table_20pct $TV code/gcn_select.py 20pct table
  [ -f code/gcn_eval.py ] && step eval_20pct $RQ code/gcn_eval.py 20pct
done
say "chain finished: 20pct weeks $(ls cache/20pct/*.done | wc -l)"
