# LLM decisions log (phase 1 restart)

Decisions D-S1…D-S6, D-M1…D-M8, D-E5/D-E6/D-E6a and D-T1…D-T4 are in [archive/docs/llm_decisions.md](../archive/docs/llm_decisions.md) and still apply unless superseded here.

| ID | Date | Decision | Alternatives | Justification | Status |
|---|---|---|---|---|---|
| D-M11 | 2026-11-26 | **Machines and precision per pipeline (Option 2, decided by Yasmina):** Pipeline A = Qwen3.5-9B **fp8** on the **RTX 4080** (vLLM 0.34, native FP8), prompts in `results/llm/prompt_drafts/PROMPTS_IN_USE.md`. Pipeline B = Qwen3.5-9B **16-bit (bf16)** on the **RTX 3090** (prompt v2, unchanged). Never mixed across machines. Order: A 5% one-shot, A thinking pass on 5% side comments, A 20% one-shot; B 20%. Weeks run in calendar order with per-week completion markers (`results/labelling_v3/markers`). | one pipeline across both GPUs | fp8 is as accurate as 16-bit on the model-drafted reference labels, but the two GPUs' fp8 labels agree only ~92% on stance (`results/quant_check/`), so each pipeline stays on one machine; B stays 16-bit to match its existing 5% labels. | final |
| D-M10 | 2026-11-24 | Roles of the three extractions, fixed **before any evaluation** (no Pipeline A/B output, GT correlation or RQ result had been computed on the vLLM rows when this was written): (1) **vLLM bf16, complete 5% shared-venue tier** (`tier5pct_vllm`, key `qwen3.5-9b@vllm`/`bf16`) = **primary RQ1 extraction**. (2) **Ollama q4_K_M, complete 5% tier** (key `qwen3.5:9b-q4_K_M`/`Q4_K_M`) = engine/quantisation **robustness** check only. (3) **vLLM 20% tier, partial** (`tier20pct_vllm`, thread-prefix order, stops 2026-11-26 08:00) = **exploratory, RQ2 density analysis only; never used for the RQ1 verdict**. | Primary = Ollama (complete, older); primary = partial 20% (more edges) | (1) is complete, uses the full-precision weights and is the run the pipelines were set up for (D-E5 full-5% reporting). (2) differs only in engine/precision (85.9% label agreement, D-M9), so it measures sensitivity to that choice. (3) cannot finish (~49 h needed) and the 5% and 20% samples are independent draws (2,644 of 11,160 5% threads are in the 20% sample), so it is a different, incomplete sample. | final |
| D-M9 | 2026-11-24 | Serving engine for the phase 1 extraction switches from Ollama (`qwen3.5:9b-q4_K_M` GGUF) to **vLLM 0.34.0** serving **Qwen/Qwen3.5-9B bf16 HF safetensors** (WSL2, RTX 3090). Prompt v2, schema (agreement first), 1200-char truncation and decoding (temperature 0, seed 0, max_tokens 60, thinking off, logprobs top 10, schema-enforced JSON via `response_format` json_schema / xgrammar) are unchanged. New cache key: model=`qwen3.5-9b@vllm`, quant=`bf16` (Ollama rows stay under `qwen3.5:9b-q4_K_M`/`Q4_K_M`). | Keep Ollama (2.85 edges/s, single slot for qwen3.5); llama-server (5-6 edges/s, D-T4) | Throughput: **15.65 edges/s** at client concurrency 64 vs 2.85 (Ollama). Pilot dev accuracy unchanged. See details below. | final |

## D-M9 details

**Weights.** bf16 HF snapshot (commit `c202236235762e1c871ad0ccb60c8ee5ba337b9a`, per-file sha256 etags in each run manifest under `engine.weights`) instead of the q4_K_M GGUF. The two are the same model at different precision, not bit-identical: the agreement labels match on 85.9% of 2,000 pairs (below).

**Server settings** (`scripts/llm/wsl/serve_vllm.sh`; copied into `configs/llm/llm.yaml` `vllm:` block so they land in each manifest):
- `--language-model-only` (no vision tower), `--max-model-len 4096`, `--kv-cache-memory 3.5 GiB` (the 3090 also drives the Windows desktop), `--max-num-seqs 128`, `--enable-prefix-caching`, `--generation-config vllm` (the snapshot has no generation_config.json), CUDA graphs on (no `--enforce-eager`).
- `--mamba-ssm-cache-dtype bfloat16` (model config says float32). Qwen3.5 is hybrid (3 Gated-DeltaNet layers : 1 attention layer); vLLM sizes attention blocks to the Mamba state page. With float32 state the block is 576 tokens, longer than the 401-token system prompt, so prefix caching never hit (576 hits in 3.2M prompt tokens) and throughput was 7.27 edges/s. With bf16 state the block is 320 tokens, the system prompt prefix is reused (hit rate 62%) and throughput is 15.65 edges/s. Pilot dev accuracy identical (0.747, same confusion matrix); agreement with Ollama 85.85% vs 86.15%.
- `--max-num-batched-tokens 8192` (12.8 edges/s vs 10.9 at 16384 on a 200-pair test).
- Triton needs `Python.h`; without root it comes from `apt-get download libpython3.12-dev` extracted to `~/pyhdr` (CPATH set by the serve script).

**Pilot (prompt v2, never edited for these numbers).**

| | vLLM bf16 (fp32 SSM) | vLLM bf16 (bf16 SSM, used) | Ollama q4_K_M |
|---|---|---|---|
| dev accuracy / kappa (n=75) | 0.747 / 0.554 | 0.747 / 0.554 | 0.733 |
| held-out accuracy / kappa (n=75, scored once) | 0.693 / 0.405 | not re-scored | 0.707 / 0.439 |
| valid JSON first try / logprob coverage | 100% / 100% | 100% / 100% | 100% / – |

Held-out was scored once, on the fp32-SSM server, before the SSM dtype change; it was not re-scored (one-shot rule).

**Benchmark + agreement with the Ollama cache** (2,000 random 5% shared-venue pairs, not pilot pairs, all with Ollama v2 rows; `scripts/llm/bench_vllm.py`).

| setting | edges/s | p50 / p95 latency | failures | GPU mem peak | prefix-cache hits |
|---|---|---|---|---|---|
| fp32 SSM, concurrency 32 | 7.09 | 4.5 / 5.3 s | 0 | 23.3 GB | ~0 |
| fp32 SSM, concurrency 64 | 7.27 | 8.7 / 10.0 s | 0 | 23.4 GB | ~0 |
| fp32 SSM, concurrency 128 | 7.25 | 17.5 / 18.7 s | 0 | 23.5 GB | ~0 |
| **bf16 SSM, MNBT 8192, concurrency 64** | **15.65** | 4.1 / 5.0 s | 0 | 24.3 GB | 62% |

Agreement with Ollama rows (bf16 SSM run): agreement label 85.85%, emotional_charge 85.4%, hostility 82.9%, personal_attack 97.2%, Spearman(p_agree) 0.935. The GPU saturates at concurrency 32-64; more in-flight requests only add latency.

**Non-determinism.** vLLM batches concurrent requests; even at temperature 0 / seed 0 the floating-point reduction order depends on batch composition. The same 2,000 pairs run at concurrency 32/64/128 agree with each other on 98.9-99.1% of agreement labels. Recorded in every run manifest (`engine.nondeterminism_note`).

**Concurrency/storage.** Client: bounded thread pool (`concurrency` in llm.yaml, default 64), one SQLite writer thread with batched commits (200 rows), dedup / skip-cached / resume / STOP file / Ctrl-C / `--stop-at` unchanged or added. Transport errors are retried with backoff for 5 min, then the run exits with code 3 and the watcher relaunches it.

## Run book (vLLM, WSL2 Ubuntu-24.04)

Working copy: `~/pna` (git clone of this repo, branch `llm-labelling`; data copied in: `data/processed/edges_sampled/rate=0.05`, `sampled_threads.parquet`, `data/llm/pilot`, `data/llm/extractions.sqlite`). Client venv `~/pna-env`; server venv `~/vllm-env`; weights `~/models/qwen3.5-9b`.

```powershell
# 1. server (detached; log ~/vllm_logs/latest.log; ready when /health returns 200, ~1.5 min)
Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','Ubuntu-24.04','-e','sh','/home/ubuntu/pna/scripts/llm/wsl/serve_vllm.sh'
# 2. full 5% tier under the watcher (relaunches on crash, restarts the server if /health fails, stops at the deadline)
Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','Ubuntu-24.04','-e','sh','/home/ubuntu/pna/scripts/llm/wsl/launch_tier5pct_vllm.sh'
# 3. progress: pairs done, rate (last 10 min), ETA, failures
wsl -d Ubuntu-24.04 -e sh -c 'cd ~/pna && ~/pna-env/bin/python scripts/llm/progress.py tier5pct_vllm'
# 4. stop early (graceful): touch the STOP file in the newest run folder
wsl -d Ubuntu-24.04 -e sh -c 'cd ~/pna && touch $(ls -d runs/llm/*_tier5pct_vllm | tail -1)/STOP'
```

Logs: `~/pna/logs_llm/watch_tier5pct_vllm.log` (watcher), `tier5pct_vllm.out/.err` (run). Run folders: `~/pna/runs/llm/<ts>_tier5pct_vllm/` (manifest, status.json). Registry: `~/pna/results/llm/INDEX.md`.
Afterwards copy `~/pna/data/llm/extractions.sqlite` back to the Windows checkout (`data/llm/`) before running the pipelines there; the vLLM rows are selected with model=`qwen3.5-9b@vllm`, quant=`bf16`.

**Chain (D-M10), labelling only, re-armed 2026-11-24:** `scripts/llm/chain_after_5pct.py` (launcher `scripts/llm/wsl/launch_chain.sh`, log `logs_llm/chain_5pct.log`) waits for the 5% watcher to exit, then launches the 20% tier (`--rate 0.2 --name tier20pct_vllm --stop-at 2026-11-26T08:00+02:00`, 2,733,767 unique pairs) under the watcher. Pipelines A/B are **not** run automatically (focus on LLM labelling; run them by hand later). Does nothing if the 5% run was stopped by a STOP file or signal.

```powershell
# pause the 20% run cleanly (add --free-gpu to also stop the vLLM server and free ~20 GB VRAM)
wsl -d Ubuntu-24.04 -e sh /home/ubuntu/pna/scripts/llm/wsl/pause_20pct.sh --free-gpu
# resume it later (cached pairs skipped; starts the server if needed)
Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','Ubuntu-24.04','-e','sh','/home/ubuntu/pna/scripts/llm/wsl/resume_20pct.sh'
# 20% progress
wsl -d Ubuntu-24.04 -e sh -c 'cd ~/pna && ~/pna-env/bin/python scripts/llm/progress.py tier20pct_vllm'
```

**Run launched 2026-11-24 16:11 (Africa/Cairo):** `runs/llm/20261124T161100_tier5pct_vllm`, 617,041 unique pairs (617,568 edges, 11,160 threads), thread-prefix order, `--stop-at 2026-11-25T08:00+02:00`.
