#!/bin/sh
# prints: prompt_tokens_start success_start prompt_tokens_end success_end (60 s apart) from the local vLLM server
m() { curl -s -m 5 http://127.0.0.1:8000/metrics | awk '/^vllm:prompt_tokens_total/{p=$NF} /^vllm:request_success_total.*finished_reason="stop"/{s=$NF} END{printf "%s %s ", p, s}'; }
a=$(m); sleep 60; b=$(m); echo "$a$b"
