MACHINE = "3090"

# Quantisation check: fp8 copy of the 9B labelling model vs the 16-bit original (main PC, RTX 3090)

Written for: the team deciding whether to label Pipeline A in fp8 on both GPUs.

**Verdict under the agreed rule: FAIL.** Two of eight fields miss: A2 by 8.8 points and B agreement by 1.4 points, plus B hostility by 0.7 points. **Accuracy against the model-drafted reference labels is unchanged or slightly better on every field.** The FAIL comes from fp8 producing *different* labels from 16-bit, not *worse* ones.

## What ran

| Step | Status |
|---|---|
| Frozen evaluation set (`eval_set.jsonl`, 3,591 items, seed 2026) | done |
| 16-bit reference on port 8000, concurrency 8, first 300 random items of each call run twice | done |
| fp8 run: same weights, `--quantization fp8`, port 8100, same server settings otherwise | done, at concurrency 64 |
| Original 16-bit server restored with its recorded command; answers on port 8000 | done |
| 16-bit speed check at concurrency 64 (300 per call) | stopped by the user partway, so not used |
| 4080 run | not part of this machine's run |

**Eval set:** the 100 comments with a model-drafted reference label of the random-200 set (labels drafted by Claude; agreement and affect are labelled on 70 of them), 1,000 random comments for A1 (300 of them also for A2), 1,000 reply pairs for A3, and 1,000 for B. All from the 5% sample, spread evenly over 10 weeks.

**Prompts:** read verbatim from `results/llm/prompt_drafts/PROMPTS_IN_USE.md` (A1, A2, A3) and `schema.PROMPTS["v2"]` (B; checked identical). Temperature 0, seed 0.

**fp8 on the 3090:** the card has no native FP8 arithmetic, so vLLM ran **weight-only FP8** (Marlin kernel). Weights are stored in FP8 and the arithmetic is 16-bit. The 4080 (Ada) has native FP8 and will likely use a different kernel, so the 3090 and 4080 fp8 labels must be compared directly.

## Results (`compare.csv`)

| Call / field | fp8 = 16-bit | 16-bit = 16-bit (noise floor) | accuracy against the model-drafted reference, 16-bit → fp8 | Parse failures |
|---|---|---|---|---|
| A1 stance | 95.6% (κ 0.91) | 98.7% | 63% → 65% (7 of 100 items differ) | 0 / 0 |
| A1 affect | 97.7% | 99.7% | 88.6% → 90.0% | 0 / 0 |
| A2 stance (thinking) | **83.3%** (κ 0.73) | 92.0% | 61% → 63% (17 differ) | 0 / 0 |
| A3 agreement | 95.7% (κ 0.89) | 99.3% | 68.2% → 72.7% (3 differ) | 0 / 0 |
| B agreement | 93.6% (κ 0.89) | 100% | (no model-drafted reference labels) | 0 / 0 |
| B emotional_charge | 96.7% | 100% | | 0 / 0 |
| B hostility | 94.3% | 100% | | 0 / 0 |
| B personal_attack | 98.8% | 100% | | 0 / 0 |

**Caveats on these numbers:**
- **Different concurrency.** The noise floor was measured at concurrency 8 and fp8 ran at 64. Concurrency alone changes about 1% of labels (D-M9: 98.9–99.1% agreement between 32, 64 and 128). So part of the fp8 gap is concurrency, not precision.
- **Thinking amplifies small differences.** A2's thinking pass turns tiny numerical differences into different reasoning, which explains its low agreement, even 16-bit against itself (92%).
- **Small model-drafted reference sample.** The model-drafted reference sample is small (±6–9 points), so "fp8 slightly better" means "no worse".

## Speed and memory

| Call | 16-bit, production (conc 64) | 16-bit here (conc 8) | **fp8 (conc 64)** |
|---|---|---|---|
| A1 stance + affect | 8.8 /s | 6.9 /s | **12.4 /s** (1.4×) |
| A2 stance thinking | 1.83 /s | 0.91 /s | **2.25 /s** (1.2×) |
| A3 agreement | 15.3 /s | 18.6 /s | **30.3 /s** (2.0×) |
| B Guo v2 | 14.4 /s | 6.7 /s | **17.2 /s** (1.2×) |

**Memory:** the fp8 weights take 10.27 GiB. Peak GPU use was 18.6 GB for fp8 against 24.2 GB for 16-bit, both counting the Windows desktop and the 3.5 GiB reserved cache.

**For the 4080 (16 GB):** it should fit with the cache reserve lowered to about 2 GiB and max-num-seqs to about 32–64. That has not been tested here.

## Recommendation

**Use fp8 for Pipeline A on both machines. Keep Pipeline B in 16-bit.**
- **Pipeline A:** it has no labels yet, so there is no 16-bit set to stay consistent with. fp8 is as accurate on the model-drafted reference labels and 1.2–2× faster. It also lets the 4080 take part, but only if the 3090 and 4080 fp8 runs agree at 97% or more (still to run).
- **Pipeline B:** its 5% labels were made in 16-bit, and fp8 would change about 6% of B's agreement labels. Any further B work, such as the 20% tier, should stay 16-bit on the 3090.
- **What to watch:**
  - Run the 4080 check on the same eval set before mixing machines.
  - Never mix fp8 and 16-bit labels within one pipeline and tier.
  - Record the precision in the cache key: vLLM's cache key must distinguish fp8 rows from bf16 rows.
  - The thinking pass is the least stable call under any change.

**Caveat:** Pipeline B's 5% labels are 16-bit, and Pipeline A would be fp8. Pipeline C combines both, so it mixes precisions. Report this as a limitation.
