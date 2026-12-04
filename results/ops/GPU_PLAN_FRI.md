# Friday GPU plan (STUB, 2 Dec 22:10; the plan itself is due Thu 3 Dec 20:00)

## Standing constraints (user, 2 Dec)
- The vLLM environments (`~/vllm-env` on the 4080 and `/home/ubuntu/vllm-env` in WSL on the 3090) are used AS-IS for the Friday sentiment run: no installs, no upgrades.
  They are not touched before the Fri 04:57 cutoff (labelling runs on them).
- Disclosure: on Wed 2 Dec evening, before this instruction, those interpreters were run once on each machine: CPU-mode equivalence tests of `GPU_FRI/infer_gpu.py` on the 3090 (no GPU use), and `torch.cuda.is_available()` /
  version checks on both machines. Nothing was installed or changed. No further use until after the cutoff.
- Detoxify comes from a copy of its package folder (`D:\SNA_final\gpu_test\pylib`), added through PYTHONPATH; nothing is installed into the environments.
- GPU-hours anywhere in this plan are ESTIMATES unless measured and labelled "measured".
- No quantization. Hard stop for new GPU analysis Sat 18:00.

---
# PLAN (Thu 3 Dec, written 14:50; due 20:00). All hours are ESTIMATES until measured; the first 10 minutes of Fri 05:00 measure them (see "Measurements first").

## What can use the GPU
- **GCN v2 20% and completed full weeks:** the GCN code and its venv are CPU-only (torch 2.15 +cpu in `~/sna_final/venv`; the vllm-env has CUDA torch but no installs are allowed, and the GCN stack was not tested there). Plan: run it on the freed 4080-machine CPU from Fri 05:00, not the GPU. 5% took 14,952 s (4.2 h, measured). 20% with the config FIXED from 5% is about 4x the edges: estimated 17 h on the same CPU; re-grid at 20% is about 5x that and does not fit. **Decision needed from you: fixed config at 20% (my recommendation) or re-grid.** Full weeks: after 20%, in the order of completed weeks, as time allows.
- **RoBERTa soft and toxicity inference** (`GPU_FRI/infer_gpu.py` + `gpu_runner.py`): the CPU chain's work, on GPU (fp32, no quantization). Replies: 20% edge set 2,736,711 (RoBERTa and toxicity), full weeks about 277k per week median (about 14.1 M for 51 weeks).
- **LLM self-consistency (kappa):** needs the model servers. About 2,000 stratified pairs, new seed and paraphrased prompt, A on the 4080 (fp8) and B on the 3090 (bf16); estimated 5-10 min of server start plus about 3 min of calls each.
- Nothing else is planned; synthetic check and perturbation stage 2 are CPU.

## Order and GPU assignment (starts automatically only after the cutoff task has written completed_at_cutoff.csv and the 04:57 stop has cleared the GPUs)
| step | machine / GPU | what | estimated hours | note |
|---|---|---|---|---|
| 0 | both | Measurements first: 2 min each of RoBERTa and toxicity on 5,000 replies on each GPU, record replies/s and memory | 0.2 | replaces every estimate below with a measured number in this file |
| 1 | 4080 PC CPU | GCN v2 20% (fixed config), then full weeks | 17 (estimate) | starts 05:00; runs in parallel to the GPU work |
| 2 | 3090 (WSL) | self-consistency B (about 2,000 pairs) | 0.3 | server start first |
| 2 | 4080 | self-consistency A | 0.3 | after the A servers stop |
| 3 | 3090 | RoBERTa soft, 20% edge set, all 51 weeks (weeks in the chain's order) | 1.5-4 (est. 300-800 replies/s) | `gpu_runner.py roberta 20pct 0 1` |
| 4 | 4080 | toxicity, 20% edge set | 1.5-4 (est.) | `gpu_runner.py toxicity 20pct 0 1` |
| 5 | both | RoBERTa then toxicity on full weeks, weeks split between the GPUs (part 0/1 of 2) | 6-16 per model, halved by two GPUs (est.) | whatever is unfinished at Sat 18:00 is reported as "not run", in week order |
| - | - | hard stop 18:00 Sat; freeze about 20:00 | | `STOP_GPU` file stops cleanly |

Dependencies and risks: (1) the chain's CPU-side text preparation for the 20% and full-week chunks must keep running after 05:00 (light CPU; it writes the chunk files the GPU consumes). Please confirm that the "no CPU work after 05:00" rule excludes this preparation. (2) 20% toxicity currently runs on CPU at about 20 replies/s (week 6 of 51 at 14:20); it will be handed to the GPU at 05:00 and the outputs are interchangeable. (3) The GPU runner and infer_gpu.py are tested for CPU equivalence only; the first GPU run is the real test, hence step 0. (4) Sat 18:00 may not fit the full-week RoBERTa and toxicity; the plan lists them last on purpose.

## Launch scripts (ready, not yet run)
`results/postfreeze_summaries/GPU_FRI/infer_gpu.py` (tested on CPU), `gpu_runner.py` (this plan; uses infer_gpu.py on chunk files; resumable). The GCN launch is `W3b_gcn_c_v2/code/chain.sh` with `configs/gcn_v2_20pct.yaml` (fixed config) once you decide.

---
# REVISED PLAN (Fri 4 Dec 00:20, after Yasmina's decisions). Supersedes the order above. Hours are ESTIMATES until step 0 measures them.
Decisions: (1) GCN 20% = full re-grid on the same grid as 5%, selection by user-level held-out AUC only, chosen config in RULES_final_20pct.md before any GT correlation; the fixed 5% config on 20% as a sensitivity row; full weeks use the 20%-chosen config. (2) The sentiment chain keeps preparing text on CPU after 05:00. (3) After the 04:57 cutoff the labelling-protection CPU limits are lifted; health limits stay (load <= 75%, RAM >= 20% free, temperatures, disk); CPU work to Sat 18:00 (spec-curve B 20% cut at 04:50 is lifted). (4) Verify the cutoff first.

## Step 0, 05:00 to about 05:30: verify, then measure
1. `completed_at_cutoff.csv` exists and lists completed weeks per tier; B and A full labelling stopped cleanly (no run_a_full/run_b, no STOP flags left half-way, store_check ok on both stores); vLLM down on both machines; both GPUs idle (memory under 1 GB; the 4080 desktop apps may hold about 1 GB). Only then launch GPU jobs.
2. 10-minute test in the existing vLLM environments (no installs): imports of the GCN code (torch CUDA, sklearn, pandas, scipy) and one grid cell timed on one 20% week, CPU vs GPU; 5,000 replies of RoBERTa and of toxicity timed on each GPU. Results written here as "measured".
3. If the GCN code cannot import in the vLLM environment, GCN runs on CPU on the 4080 PC with the full core count (no GPU speed-up assumed).

## Order after the cutoff
| lane | step | what | estimated hours |
|---|---|---|---|
| GPU 4080 | 1 | GCN 20% grid (same grid as 5%) | 8-20 (est.; set by step-0 timing) |
| GPU 4080 | 2 | GCN 20% chosen + 5%-config sensitivity, then completed full weeks with the chosen config | 3-8 (est.) |
| GPU 3090 | 3 | RoBERTa soft, 20% edge set, 51 weeks | 1.5-4 (est.) |
| GPU 3090 | 4 | stage-2 perturbations for C (frozen chosen GCN config, inference only) after step 2 produces the 20% config | 2-5 (est.) |
| GPU 3090/4080 | 5 | toxicity 20%: GPU if faster than the CPU run (CPU run is at week 12 of 51 and resumes at C: > 25 GB) | 1.5-4 (est.) |
| GPU both | 6 | LLM self-consistency (about 2,000 pairs each, needs the model servers; the servers need the whole card, so it runs between GPU jobs) | 1 (est.) |
| CPU PC 3090 host + 4080 host | a | A3-signed B 20% reliability + summary (point scores finished) | 1.5 (est.) |
| CPU | b | spec curve: A, then C, then B 5%, then B 20% (no 04:50 cut; to Sat 18:00) | 10-20 (est.) |
| CPU | c | stage-2 perturbations B 20% | 8-12 (est.) |
| CPU | d | GCN A3-signs arm, then synthetic signed-SBM check | 3-6 (est.) |
Hard stop Sat 18:00; final freeze about 20:00. If a lane will not finish, its tail is listed as "not run", cut in the order agreed (repeats first, then the 30% and 70% dropout levels, never whole families).

## ASSIGNMENT as run (Fri 4 Dec 02:30; supersedes the tables above where they differ)
Cutoff verified per machine: 4080 A stopped cleanly 00:50 (week 2016-06-20, vLLM down, GPU idle, disk ok); 3090 B stopped cleanly 01:56 (week 2016-01-04, quick_check ok, vLLM down, GPU idle). completed_at_cutoff.csv written manually 02:2x (B full 28 weeks, A 20% 53 weeks, A full 1 week); the 04:57 task will rewrite it identically.
| job | machine | state | est. hours |
|---|---|---|---|
| GCN 20% round 1 (60 cells, 3 folds x 1 seed) | 4080 CPU, 28 workers | done 01:24 | 0.9 (measured) |
| GCN 20% round 2 (12 cells, 5 folds x 2 seeds), choose | 4080 CPU | done 02:23; chosen h32 l2 d0.3 soft, label trick on (AUC 0.692) | 1.0 (measured) |
| GCN 20% chosen 5x5 + variants + sensitivity | 4080 CPU | running | about 2-3 |
| RoBERTa soft 20% (2.74 M replies) | 3090 GPU (`run_roberta20.sh`, model reloads per chunk) | running, about 565 replies/s inside a chunk | about 2.5-3 |
| toxicity 20% | CPU chain (3090 PC), 13 of 53 weeks | running; move to GPU when 3090 is free | 2-4 |
| the GCN did NOT go on the GPUs: CPU workers are fast enough (round 1 took 52 min), no port needed | | | |
Next: GCN GT evaluation at 20%, spec curve (4080 CPU), A3-signed B 20% split-half (3090 CPU), monthly 20%, B-full + A-20% join check, perturbations stage 2 (after the above). 4080 GPU is idle until a job whose data it holds is ready.
