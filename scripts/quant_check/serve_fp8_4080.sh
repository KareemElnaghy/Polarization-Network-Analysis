#!/bin/sh
# fp8 labelling server on the second PC (RTX 4080 16 GB, native Ubuntu). Same command as the 3090's serve_fp8.sh, but the 16 GB card needs a
# smaller cache reserve and fewer parallel sequences: KV_MEM (bytes, default 2 GiB) and MAX_SEQS (default 64) are the only differences.
# usage: KV_MEM=2147483648 MAX_SEQS=64 sh ~/quant_check/scripts/quant_check/serve_fp8_4080.sh
LOG="$HOME/quant_check/logs/fp8_4080_server.log"
mkdir -p "$HOME/quant_check/logs"
exec "$HOME/vllm-env/bin/vllm" serve "$HOME/models/qwen3.5-9b" \
  --served-model-name qwen3.5-9b --host 127.0.0.1 --port 8100 --dtype bfloat16 --language-model-only \
  --max-model-len 4096 --kv-cache-memory "${KV_MEM:-2147483648}" --max-num-seqs "${MAX_SEQS:-64}" --enable-prefix-caching --mamba-ssm-cache-dtype bfloat16 \
  --max-num-batched-tokens 8192 --max-logprobs 20 --generation-config vllm --seed 0 \
  --quantization fp8 >"$LOG" 2>&1
