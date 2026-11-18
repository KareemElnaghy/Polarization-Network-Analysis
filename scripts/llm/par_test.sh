#!/bin/sh
# Does Ollama batch requests for MODEL? Restarts the server per OLLAMA_NUM_PARALLEL setting (no PowerShell), warms the model, runs bench.py on the
# pilot slice (fresh store per setting under data/llm/bench/, never touches extractions.sqlite) and greps the server log for the
# "does not currently support parallel requests" warning. usage: sh scripts/llm/par_test.sh MODEL "1 8" [N]
MODEL="$1"; SLOTS="$2"; N="${3:-200}"
TAG=$(echo "$MODEL" | tr ':/' '__')
for S in $SLOTS; do
  taskkill //F //IM ollama.exe >/dev/null 2>&1; taskkill //F //IM "ollama app.exe" >/dev/null 2>&1
  sleep 4
  OLLAMA_NUM_PARALLEL=$S OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_FLASH_ATTENTION=1 OLLAMA_CONTEXT_LENGTH=4096 OLLAMA_KEEP_ALIVE=30m \
    nohup ollama serve > "logs_llm/partest_${TAG}_s${S}.out" 2> "logs_llm/partest_${TAG}_s${S}.err" &
  until curl -s localhost:11434/api/version >/dev/null; do sleep 1; done
  curl -s localhost:11434/api/generate -d "{\"model\":\"$MODEL\",\"prompt\":\"hi\",\"stream\":false,\"think\":false,\"options\":{\"num_predict\":2}}" >/dev/null
  echo "== server OLLAMA_NUM_PARALLEL=$S model=$MODEL"
  grep -c "does not currently support parallel requests" "logs_llm/partest_${TAG}_s${S}.err" | sed 's/^/parallel-unsupported warnings: /'
  nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed 's/^/VRAM loaded: /'
  .venv/Scripts/python.exe scripts/llm/bench.py "$MODEL" --parallel "$S" --n "$N" --tag "_partest" 2>&1 | grep -E "edges_per_s|REFUSED|Error|Traceback" | cut -c1-300
  grep -c "does not currently support parallel requests" "logs_llm/partest_${TAG}_s${S}.err" | sed 's/^/warnings after run: /'
done
echo ALLDONE
