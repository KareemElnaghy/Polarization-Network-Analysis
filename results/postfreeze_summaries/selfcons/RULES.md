# Self-consistency of the LLM labels: RULES (written Sun 6 Dec 2026 ~13:40, before any repeat call is made or any metric computed)
Post-freeze, exploratory. Fixed here; nothing is tuned; every number the harness produces is reported (no best-arm selection).

## Existing design in the repo
`results/ops/GPU_PLAN_FRI.md`: "about 2,000 stratified pairs, new seed and paraphrased prompt, A on the 4080 (fp8) and B on the 3090 (bf16)".
No metric definitions exist, so they are fixed below. Josh's brief adds: re-label with the production prompts at production settings.
Both are run, as separate arms, and both are reported.

## Servers (production launch scripts, same model/quantization/max length)
- A: `scripts/quant_check/serve_fp8_4080.sh` (qwen3.5-9b, fp8, bf16 dtype, max-model-len 4096, KV 2 GiB, 64 seqs, seed 0), port 8100 on the 4080.
  Only change: `--gpu-memory-utilization 0.85` added (the default 0.92 failed the startup check because a desktop session holds ~1 GiB).
  The 250 W / clock-lock mitigation could not be reapplied (sudo refused by the permission system); the card runs at its 320 W default for this short job.
- B: `~/pna/scripts/llm/wsl/serve_vllm.sh` unchanged, `KV_MEM=2684354560 MAX_SEQS=64` (as watch_b.sh), bf16, port 8000 on the 3090 (WSL).

## Sample
- Universe: 20% tier reply pairs (role=edge in `worklist_A_20pct`) that have an ok A1 and ok A3 label in the A store AND an ok B label (v2, bf16) in the B stores
  (same comment_id; B pair = (parent, reply) of `load_shared(0.2)`). A2 required where A1 stance is a side.
- Draw: a seeded random permutation (Python `random.Random(20261206).shuffle` of the edge items in worklist order) is walked in order and the first pairs that satisfy the universe conditions are kept (equivalent to a uniform random draw without replacement from the universe), N = 2,000 pairs (simple random, not stratified by week or label; the
  GPU plan's word "stratified" is not followed because no strata were defined; class counts are reported). The sample file is written once and never redrawn.
- Pairs whose prompt would exceed 4096 tokens (too_long) are dropped from the sample before the first repeat call, and counted.

## Arms (all with the production prompts, parsing and constrained decoding of `run_a.py` / `VLLMBackend`, thinking settings as in production)
- P (production settings): temperature 0, seed 0, R = 3 repeats. Each repeat submits the pairs in a different shuffled order and a different concurrency
  (A: 64, 48, 32; B: 64, 48, 32) so batch compositions differ from production and from each other. Measures serving noise only.
- S (sampling): temperature 0.7, seeds 101, 102, 103 (one per repeat), otherwise as production. Measures how stable a label is under sampling.
- Q (paraphrased prompt): all four system prompts reworded by hand (same label sets, same rules, same examples' answers), temperature 0, seed 1, R = 1.
  Paraphrases are in `code/paraphrase.py`, written before any Q call, not edited after. A sensitivity probe, not a replicate.
Order of runs: P, S, Q. If time runs out, later arms are listed as not run.

## Stored labels
"Stored" = the production label already in the A store (A1, A2, A3) / B 20% or main store (bf16, v2, seed 0). Final A stance = A2 where it exists, else A1
(as in production). A2 is re-run in a repeat only for pairs whose REPEATED A1 stance is a side (as production), so A2 coverage differs between repeats.

## Metrics (fixed)
Fields: A stance_final, A1 stance, A2 stance, A affect, A agreement (A3); B agreement (agree/neutral/disagree), emotional_charge, hostility, personal_attack.
1. Per-label repeat agreement: share of pairs whose label is identical across all 3 repeats; mean pairwise agreement among the 3 repeats; per class (pairs whose stored label is that class).
2. Fleiss kappa across the 3 repeats (arms P, S), and mean pairwise Cohen kappa; 95% CI by pair bootstrap (1,000 resamples, seed 1). Kappa is undefined when every rating is one category (reported as n/a).
3. Agreement of the repeat-majority (>=2 of 3 equal; otherwise "no majority", counted as a mismatch and counted separately) with the stored label, plus Cohen kappa of repeat vs stored for each repeat.
4. A3-vs-B: map A3 yes/no/dont_know to B agree/disagree/neutral. Report the match rate and Cohen kappa for stored A3 vs stored B, and for repeat r of A3 vs repeat r of B
   (same r), and: of pairs where stored A3 != stored B, the share where repeat A3 == repeat B ("disagreement that flips to agreement"); of pairs where they matched, the share that
   no longer match. Also the share of pairs whose match status is not constant across stored + 3 repeats.
5. Invalid/unparseable outputs per arm and call, and request errors.
Arm Q: items 1-2 not applicable (R=1); items 3-4 use the single repeat against stored.
Nothing is excluded after the fact except pairs with a failed (invalid) call in a given arm for that field, which are dropped for that field only and counted.
