#!/bin/sh
# hourly canary on both servers; exits (notifies) if a live server drifts from its quant-check output (<95%) or returns unparsed answers
cd /c/Users/admin/Desktop/SNA/Polarization-Network-Analysis || exit 1
for i in $(seq 1 ${1:-6}); do
  sleep 3600
  curl -s -o /dev/null --max-time 5 http://127.0.0.1:18100/health || ssh -f -N -o BatchMode=yes -o ExitOnForwardFailure=yes -L 18100:127.0.0.1:8100 sna-ubuntu
  sleep 3
  for p in "A 18100" "B 8000"; do
    set -- $p
    out=$(timeout 600 .venv/Scripts/python.exe -I scripts/labelling_v3/qc_canary.py $1 --url http://127.0.0.1:$2 2>&1) || { echo "ALERT canary $1 failed: $out" | tail -5; exit 1; }
    echo "$(date '+%F %T')"; echo "$out"
    echo "$out" | /c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/.venv/Scripts/python.exe -I scripts/labelling_v3/monitoring/qc_check.py || { echo "ALERT drift $1"; exit 1; }
  done
done
echo "qc window ok"
