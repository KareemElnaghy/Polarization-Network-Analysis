#!/bin/sh
# Serve each small GGUF with llama-server (16 slots) and run the prompt evaluation (old JSON prompt v2 and the compact prompt v5) on it.
# usage: sh scripts/llm/small_models_eval.sh   (stops any running llama-server first)
SRV=/c/Users/admin/llama_cpp/b12503/bin/llama-server.exe
for M in 4B 2B; do
  taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 4
  "$SRV" -m /c/Users/admin/llama_cpp/models/Qwen3.5-$M-Q4_K_M.gguf -ngl 99 -np 16 -c 32768 -fa on --host 127.0.0.1 --port 8081 > logs_llm/llama_server_$M.log 2>&1 &
  until curl -s localhost:8081/health | grep -q '"ok"'; do sleep 3; done
  echo "== model $M"
  .venv/Scripts/python.exe scripts/llm/eval_prompt.py --model qwen3.5-$M --variants v2json:v2:json_schema:1200,v5c1200:v5:gbnf:1200 --tag eval_$M 2>&1 | grep -v -i warn | cut -c1-700
done
taskkill //F //IM llama-server.exe >/dev/null 2>&1
echo ALLDONE
