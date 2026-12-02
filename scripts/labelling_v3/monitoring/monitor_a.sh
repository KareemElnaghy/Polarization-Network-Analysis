#!/bin/sh
# exits (and so notifies) on GPU loss / HALTED / no progress / unreachable x3, or after N minutes
N=${1:-30}; miss=0; prev=""; same=0
for i in $(seq 1 $N); do
  sleep 60
  out=$(timeout 40 ssh -T -o BatchMode=yes -o ConnectTimeout=10 sna-ubuntu 'cd ~/labelling_v3; [ -f HALTED ] && echo HALTED; nvidia-smi -L >/dev/null 2>&1 || echo GPULOST; echo XID=$(journalctl -k -b --no-pager | grep -cE "NVRM: Xid"); echo AER=$(journalctl -k -b --no-pager | grep -c "PCIe Bus Error"); python3 -c "import json,glob,os;s=json.load(open(max(glob.glob(\"status_A_*.json\"),key=os.path.getmtime)));g=s.get(\"gpu\") or {};print(\"LEFT\",s[\"left\"],s[\"calls_per_s_10min\"],s[\"speed_vs_measured\"],s[\"eta_h\"],s[\"weeks_marked\"],s[\"parse_fail_10min\"],g.get(\"temp_c\"),g.get(\"power_w\"),g.get(\"sm_clock_mhz\"),s[\"updated\"])"' 2>&1)
  rc=$?
  echo "$(date '+%T') rc=$rc $(echo $out)"
  if [ $rc -ne 0 ]; then miss=$((miss+1)); [ $miss -ge 3 ] && { echo ALERT unreachable; exit 1; }; continue; fi
  miss=0
  case "$out" in *HALTED*|*GPULOST*) echo ALERT gpu_or_halt; exit 1;; esac
  case "$out" in *XID=0*) :;; *) echo ALERT xid; exit 1;; esac
  left=$(echo "$out" | awk '/^LEFT/{print $2}')
  if [ "$left" = "$prev" ] && [ $i -gt 6 ]; then same=$((same+1)); else same=0; fi
  prev=$left
  [ $same -ge 4 ] && { echo ALERT no_progress; exit 1; }
done
echo "window ok"
