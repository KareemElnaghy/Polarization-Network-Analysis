#!/bin/sh
# usage: register.sh <name> <pid>  -- registers a post-freeze job so the watchdog may pause/resume it
[ $# -eq 2 ] || { echo "usage: register.sh <name> <pid>"; exit 1; }
echo "$2" > "$HOME/sna_final/_jobs/$1.pid"
