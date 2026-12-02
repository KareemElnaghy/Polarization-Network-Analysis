#!/bin/sh
# W3 chain (detached): wait for s2 primary -> s3 scoring (rq124 venv) -> 20% preparation + timing -> 5% design sweep. POST-FREEZE, EXPLORATORY.
cd ~/sna_final/gcn_c || exit 1
R=~/sna_final/_jobs/register.sh
say() { echo "$(date '+%F %T') $*" >> logs/chain.log; }
stopped() { [ -f STOP ] || [ "$(date '+%F %T')" \> "2026-12-04 04:50:00" ]; }
until [ -f out/primary/pred_C_vader.parquet ] && grep -q '"state": "done"' out/heartbeat_primary.json 2>/dev/null; do stopped && exit 0; sleep 60; done
say "s2 primary done"
nice -n 19 ~/analysis_v3/rq124_5pct/.venv/bin/python s3_score.py --tag primary > logs/s3_primary.log 2>&1 & P=$!; sh $R gcn_c $P; wait $P; say "s3 primary rc=$?"
stopped && exit 0
nice -n 19 ~/analysis_v3/rq124_5pct/.venv/bin/python s1_prep_20.py > logs/s1_20.log 2>&1 & P=$!; sh $R gcn_c $P; wait $P; say "20% prep rc=$?"
nice -n 19 ~/sna_final/venv/bin/python time20.py > logs/time20.log 2>&1 & P=$!; sh $R gcn_c $P; wait $P; say "20% timing rc=$?"
for H in 32 16 64; do for L in 2 1; do for W in soft hard; do for F in with without; do
  stopped && { say stopped; exit 0; }
  T=sweep_h${H}_l${L}_${W}_${F}
  echo "{\"hidden\":$H,\"layers\":$L,\"weight\":\"$W\",\"features\":\"$F\",\"seeds\":[0],\"variants\":[\"C_signed\"],\"tag\":\"$T\"}" > out/$T.json
  nice -n 19 ~/sna_final/venv/bin/python s2_train.py --config out/$T.json > logs/$T.log 2>&1 & P=$!; sh $R gcn_c $P; wait $P
  nice -n 19 ~/analysis_v3/rq124_5pct/.venv/bin/python s3_score.py --tag $T --light > logs/${T}_s3.log 2>&1 & P=$!; sh $R gcn_c $P; wait $P
  say "sweep $T done"
done; done; done; done
say "chain finished"
