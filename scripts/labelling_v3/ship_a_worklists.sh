#!/bin/bash
# Waits for build_worklist_a_full.py to finish, then copies the full-week work lists to the 4080 (low priority, detached).
LOG=/d/SNA_A_full/ship.log
until grep -q "all work lists built" /d/SNA_A_full_build.log 2>/dev/null; do sleep 60; done
for f in /d/SNA_A_full/worklist_A_full_*.jsonl.gz; do
  n=$(basename "$f")
  scp -q -o BatchMode=yes "$f" "sna-ubuntu:labelling_v3/data/$n.part" && ssh -o BatchMode=yes sna-ubuntu "mv ~/labelling_v3/data/$n.part ~/labelling_v3/data/$n" \
    || echo "$(date '+%F %T') FAILED $n" >>$LOG
done
echo "$(date '+%F %T') shipped $(ls /d/SNA_A_full/*.gz | wc -l) work lists" >>$LOG
