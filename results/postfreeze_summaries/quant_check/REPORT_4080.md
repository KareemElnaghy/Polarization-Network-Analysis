MACHINE = "4080"

# Quantisation check on the second PC (RTX 4080 16 GB, native Ubuntu, host cse-p07-2179-admin)

Written for: the team deciding how to split the labelling between the two GPUs.

The run was driven over SSH from the main PC, with the user's approval. It used the same frozen `eval_set.jsonl`, the same client (`run_calls.py`) and the same prompts.

## What was done on the 4080 PC

- **Driver fix.** The NVIDIA driver (595.99.02) was installed, but the GPU was held by the open-source nouveau driver: the boot image predated the driver install. I rebuilt the boot images (`update-initramfs -u -k all`) and rebooted with the user's OK. The open RustDesk and VS Code sessions closed. It now boots kernel 7.0.0-44 with the NVIDIA driver, and CUDA is available.
- **Model and engine.** The model folder `~/models/qwen3.5-9b` is the same snapshot (config.json and weight index sha256 identical to the main PC). vLLM 0.34.0 was already installed. Nothing was downloaded.
- **Server.** fp8 server (`scripts/quant_check/serve_fp8_4080.sh`): same command as the 3090 except `--kv-cache-memory 2 GiB` and `--max-num-seqs 64`. It used vLLM's **native FP8 kernel (Cutlass W8A8)**; the 3090 uses weight-only FP8 (Marlin).
  - Weights: 10.28 GiB.
  - Cache: 43,978 tokens.
  - Peak GPU memory: 15.1 GB of 16.4 GB.
  - Concurrency 64 ran with no errors.
- **Still running.** The fp8 server is left running on the 4080 on port 8100, bound to localhost.

## Results

| Field | 4080 fp8 = 16-bit | 4080 fp8 = 3090 fp8 (cross-machine) | accuracy against the model-drafted reference: 16-bit / 3090 fp8 / 4080 fp8 |
|---|---|---|---|
| A1 stance | 90.1% | **91.7%** | 63% / 65% / 63% |
| A1 affect | 97.1% | 97.9% | 88.6% / 90.0% / 91.4% |
| A2 stance (thinking) | 83.0% | 82.3% | 61% / 63% / 60% |
| A3 agreement | 94.7% | 96.2% | 68.2% / 72.7% / 69.7% |
| B agreement | 92.7% | 96.2% | — |
| B emotional_charge | 95.4% | 96.9% | — |
| B hostility | 93.3% | 95.6% | — |
| B personal_attack | 98.3% | 99.1% | — |

No parse failures on any machine.

**Verdicts:**
- **fp8 vs 16-bit:** FAIL, as on the 3090. The labels differ from 16-bit, but accuracy on the model-drafted reference labels is the same.
- **Cross-machine consistency (≥ 97% on every field): FAIL.** Stance agrees only 91.7% between the two fp8 machines, because the two cards run different FP8 kernels. **Do not mix 3090 and 4080 labels within one pipeline.**

## Speed (concurrency 64)

| Call | 3090 16-bit (production) | 3090 fp8 | **4080 fp8** |
|---|---|---|---|
| A1 stance + affect | 8.8 /s | 12.4 /s | **27.5 /s** |
| A2 stance thinking | 1.83 /s | 2.25 /s | **3.05 /s** |
| A3 agreement | 15.3 /s | 30.3 /s | **67.7 /s** |
| B Guo v2 | 14.4 /s | 17.2 /s | **32.0 /s** |

## Recommendation

**Run all of Pipeline A on the 4080 in fp8, and all of Pipeline B on the 3090 in 16-bit.**
- **One machine per pipeline,** so each pipeline's labels are consistent.
- **B matches its existing 5% labels.**
- **A is as accurate on the 4080 as in 16-bit** on the model-drafted reference labels.
- **The 4080 is the fastest option for A,** about 2–3× the 3090.

Estimated 4080 time for the whole 5% year of Pipeline A:
- **without the stance thinking pass:** about 9.5 h, or 12 h with the 25% margin
- **with it:** about 29 h

**Caveats:**
- **Mixed precision across pipelines.** Pipeline A labels would be fp8 (4080) and Pipeline B labels 16-bit (3090). Pipeline C combines both, so report this as a limitation.
- **One engine per pipeline.** Within each pipeline, keep one machine and one precision for every tier.
