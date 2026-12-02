#!/bin/sh
# Pipeline B full weeks, one at a time, until stopped (user 2026-11-29: "keep going until we stop you"). 3090, WSL.
# Waits for any running watch_b_full.sh, then runs it per week in data/llm_v3/b_full_queue.txt; weeks with a marker are skipped.
# Stop everything: touch results/labelling_v3/STOP_B_full. The queue file may be edited between weeks.
# usage (WSL, detached): setsid nohup sh .../scripts/labelling_v3/chain_b_full.sh >/dev/null 2>&1 &
R=/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis
cd "$R" || exit 1
LOG=logs/labelling_v3_B_full.log
MIN_FREE_GB=18
say() { echo "$(date '+%F %T') [chain] $*" >>"$LOG"; }
say "waiting for the running watcher"
while pgrep -f "[w]atch_b_full.sh" >/dev/null; do sleep 60; done
while true; do
  [ -f results/labelling_v3/STOP_B_full ] && { say "STOP file, exiting"; exit 0; }
  w=""
  for x in $(tr -d '\r' < data/llm_v3/b_full_queue.txt); do
    [ -f "results/labelling_v3/markers/${x}__B__full.json" ] || { w=$x; break; }
  done
  [ -z "$w" ] && { say "queue finished"; exit 0; }
  free=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc '0-9')
  [ "$free" -lt "$MIN_FREE_GB" ] && { say "HALTED: C: has ${free} GB free (< ${MIN_FREE_GB}) before week $w"; exit 1; }
  say "next week $w (C: ${free} GB free)"
  WEEKS=$w sh scripts/labelling_v3/watch_b_full.sh
  [ -f results/labelling_v3/STOP_B_full ] && { say "STOP file, exiting"; exit 0; }
  [ -f "results/labelling_v3/markers/${w}__B__full.json" ] || { say "HALTED: week $w ended without a marker"; exit 1; }
done
