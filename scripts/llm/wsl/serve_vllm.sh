#!/bin/sh
# Start the vLLM OpenAI-compatible server for Phase 1 extraction (D-M9). Runs inside WSL2 (Ubuntu-24.04), weights on the Linux disk.
# usage (from Windows, detached):  wsl.exe -d Ubuntu-24.04 -e sh /mnt/c/.../scripts/llm/wsl/serve_vllm.sh
# env overrides: KV_MEM (default 3.5 GiB explicit KV+Mamba cache; gpu_memory_utilization 0.84 left only ~1-2 GiB = 16k tokens), MAX_SEQS
#   (default 128; Qwen3.5 is hybrid: one Mamba state block per running sequence, so MAX_SEQS must fit in the cache), PORT (8000).
#   MAMBA_SSM_DTYPE (default bfloat16; the model config says float32. bf16 halves the Mamba page, so the hybrid block size drops from 576 to < 401 tokens and the
#   401-token system prompt becomes prefix-cacheable), MNBT (default 8192: 12.8 edges/s vs 10.9 at 16384, D-M9). Never --enforce-eager (CUDA graphs on).
#   The 3090 also drives the Windows desktop (~1.5-3.6 GB), so do not push KV_MEM to the 4.06 GiB vLLM suggests.
# The model has no generation_config.json; --generation-config vllm makes that explicit (no hidden sampling defaults).
# --language-model-only skips the vision tower (text-only task, frees VRAM for the KV/mamba cache).
set -e
# Triton JIT-compiles a small C helper and needs Python.h. Without root we use headers extracted from the matching Ubuntu package:
#   cd ~/pyhdr/deb && apt-get download libpython3.12-dev && dpkg -x libpython3.12-dev_*.deb ~/pyhdr/root
if [ ! -f /usr/include/python3.12/Python.h ] && [ -d "$HOME/pyhdr/root/usr/include/python3.12" ]; then
  export CPATH="$HOME/pyhdr/root/usr/include/python3.12:$HOME/pyhdr/root/usr/include${CPATH:+:$CPATH}"
fi
MODEL="$HOME/models/qwen3.5-9b"
LOG="$HOME/vllm_logs/serve_$(date +%Y%m%dT%H%M%S).log"
mkdir -p "$HOME/vllm_logs"
ln -sf "$LOG" "$HOME/vllm_logs/latest.log"
exec "$HOME/vllm-env/bin/vllm" serve "$MODEL" \
  --served-model-name qwen3.5-9b \
  --host 0.0.0.0 --port "${PORT:-8000}" \
  --dtype bfloat16 \
  --language-model-only \
  --max-model-len 4096 \
  --kv-cache-memory "${KV_MEM:-3758096384}" \
  --max-num-seqs "${MAX_SEQS:-128}" \
  --enable-prefix-caching \
  --mamba-ssm-cache-dtype "${MAMBA_SSM_DTYPE:-bfloat16}" \
  --max-num-batched-tokens "${MNBT:-8192}" \
  --max-logprobs 20 \
  --generation-config vllm \
  ${SPEC:+--speculative-config} ${SPEC:+"$SPEC"} \
  ${CPU_OFFLOAD_GB:+--cpu-offload-gb} ${CPU_OFFLOAD_GB:+"$CPU_OFFLOAD_GB"} \
  --seed 0 >"$LOG" 2>&1
