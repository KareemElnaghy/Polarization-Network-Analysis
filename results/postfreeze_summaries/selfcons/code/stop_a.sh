#!/bin/sh
P=$(ps -eo pid,args | grep "[b]in/vllm serve" | grep 8100 | awk '{print $1}' | head -1)
echo "main pid=$P"
[ -n "$P" ] && kill -TERM $P
for i in $(seq 1 40); do ps -eo args | grep "[v]llm serve" | grep -q 8100 || break; sleep 2; done
ps -eo pid,user,args | grep "[v]llm" | head -3
nvidia-smi --query-gpu=memory.used --format=csv,noheader
curl -s -m 2 localhost:8100/health -w "health=%{http_code}\n"
