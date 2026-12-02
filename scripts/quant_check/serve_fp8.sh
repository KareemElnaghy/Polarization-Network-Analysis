#!/bin/sh
# fp8 copy of the labelling server for the quantisation check: the SAME command as the running 16-bit server (recorded with ps on 2026-11-26:
#   vllm serve /home/ubuntu/models/qwen3.5-9b --served-model-name qwen3.5-9b --host 0.0.0.0 --port 8000 --dtype bfloat16 --language-model-only
#   --max-model-len 4096 --kv-cache-memory 3758096384 --max-num-seqs 128 --enable-prefix-caching --mamba-ssm-cache-dtype bfloat16
#   --max-num-batched-tokens 8192 --max-logprobs 20 --generation-config vllm --seed 0)
# plus --quantization fp8 (weights quantised on the fly, no download) and port 8100. Same Python.h workaround as scripts/llm/wsl/serve_vllm.sh.
# usage (WSL): sh /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/quant_check/serve_fp8.sh
if [ ! -f /usr/include/python3.12/Python.h ] && [ -d "$HOME/pyhdr/root/usr/include/python3.12" ]; then
  export CPATH="$HOME/pyhdr/root/usr/include/python3.12:$HOME/pyhdr/root/usr/include${CPATH:+:$CPATH}"
fi
LOG=/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/logs/quant_check_fp8_server.log
exec "$HOME/vllm-env/bin/vllm" serve /home/ubuntu/models/qwen3.5-9b \
  --served-model-name qwen3.5-9b --host 0.0.0.0 --port 8100 --dtype bfloat16 --language-model-only \
  --max-model-len 4096 --kv-cache-memory 3758096384 --max-num-seqs 128 --enable-prefix-caching --mamba-ssm-cache-dtype bfloat16 \
  --max-num-batched-tokens 8192 --max-logprobs 20 --generation-config vllm --seed 0 \
  --quantization fp8 >"$LOG" 2>&1
