#!/bin/sh
# After the small-model run finishes: serve the 9B (same GGUF as Ollama) and evaluate the old JSON prompt v2 and the labelled prompt v6.
until grep -q ALLDONE logs_llm/small_models_eval.log; do sleep 15; done
taskkill //F //IM llama-server.exe >/dev/null 2>&1; sleep 4
GG=~/.ollama/models/blobs/sha256-02d45dc1cf451ba2475ac33b301c2dd8f985abe4c182ce04a1f2f5bf0260278d
/c/Users/admin/llama_cpp/b12503/bin/llama-server.exe -m "$GG" -ngl 99 -np 16 -c 32768 -fa on --host 127.0.0.1 --port 8081 > logs_llm/llama_server_v6.log 2>&1 &
until curl -s localhost:8081/health | grep -q '"ok"'; do sleep 3; done
.venv/Scripts/python.exe scripts/llm/eval_prompt.py --variants v2json:v2:json_schema:1200,v6c1200:v6:gbnf:1200 --tag eval_v6 2>&1 | grep -v -i warn | cut -c1-900
echo V6DONE
