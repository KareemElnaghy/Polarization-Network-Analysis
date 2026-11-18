# LLM decisions log

Every methodological choice, at the moment it is made. Status: `open` (revisit), `frozen` (pre-registered), `final`.
`TODO(verify)` marks a point where the cited method is ambiguous and must be checked against the paper.

| ID | Date | Decision | Alternatives | Justification | Status |
|---|---|---|---|---|---|
| D-S1 | 2026-10-30 | One shared LLM call per edge returns the Pipeline A attributes and the agreement label for B. A and B differ only in aggregation. | Separate prompts per pipeline | Halves cost; isolates "is the network worth building?" from prompt differences (the controlled-comparison gap in the proposal). **Cost:** A and B are not independent replications of Chowdhury et al. 2026 and Guo et al. 2026. A robustness check with separate prompts on a small subset is planned. | frozen |
| D-S2 | 2026-10-30 | Scope: shared-venue edges (`politics`, `PoliticalDiscussion`, per `config/gt_runs.yaml` venue `shared`) from the sampled files. No conflict with Yasmina's "same sampled edges" decision: the sampled files are the input, filtered to the venue where GT is measured. All-subreddit run is secondary, if time allows. | All sampled edges | GT is defined in the shared venue; about halves the cost (51-57% of sampled edges are shared-venue). | frozen |
| D-S3 | 2026-10-30 | LLM input is `parent_body_clean` and `body_clean`, truncated to 1200 chars each (rate logged per run). No usernames, subreddits, labels or GT fields. Short replies kept. | Raw `body` | Cleaned columns are what Yasmina's pipeline uses; raw has HTML entities and markdown. | open (check truncation rate) |
| D-S4 | 2026-10-30 | Drop edges with `reply_removed` or `parent_removed`, and empty cleaned text, before the LLM. | Keep and let the model see "[removed]" | No information in the text; wasted calls. Affects P_A and P_B n per week; the same filter applies to both. | frozen |
| D-S5 | 2026-10-30 | Samples are **not nested** (570 of 10,356 1% threads are in the 5% sample; checked on sampled edge `link_id`s). Each rate is processed on its own, weeks interleaved; the extraction cache dedups identical text pairs across rates. | Tiered 1% then 5% remainder | Nested tiering is impossible with independent draws. Hand-off item: ask Yasmina whether independence is intended. | open |
| D-S6 | 2026-10-30 | Camp labels (`data/processed/labels`) are provisional (rule not locked). They enter only the camp-recovery evaluation, never a pipeline. Labelled-user population for camp recovery is the 100,108 dem+rep users of the `main` set, not the 107,705 of `results/label_versions` (that figure includes 7,597 neither-side users). | | Per Yasmina's hand-off and recon check. | open |
| D-M1 | 2026-10-30 | Primary model selection rule (pre-specified before any GT correlation is computed): best agreement with human consensus labels on the 150-edge pilot, subject to first-try JSON validity >= 99% and a throughput budget (5% shared tier in <= 24 h). Never chosen or swapped on agreement with GT. Two robustness models from two other families; same prompt, schema, sample, weeks and code. | Choose by GT correlation | Avoids forking paths. | frozen |
| D-M2 | 2026-10-30 | Thinking/extended reasoning disabled (`think: false` in the Ollama request); reasoning-style models (e.g. `gpt-oss`) are skipped for the main run. | | Thinking traces distort throughput and complicate logprobs. | frozen |
| D-M3 | 2026-10-30 | Candidates: `llama3.1:8b` (anchor to Chowdhury et al., who used Llama-3.1-70B), `qwen3:8b`, `gemma3:12b`. Tags verified by successful `ollama pull` on Ollama 0.40.11. Upper-bound reference (`qwen3:30b-a3b-instruct-2507`, ~18 GB) only on a small subsample, if memory allows. | qwen3:14b, gemma4 | 24 GB unified memory; weights <= ~16 GB. Newer tags (Qwen 3.5+/Gemma 4) not checked yet. | open |
| D-P1 | 2026-10-30 | Agreement probabilities: token logprobs of the first value token of `agreement` under constrained decoding, normalised over the three labels (prefix match: "dis"->disagree, "ag"->agree, "neu"->neutral). Validated against k=10 samples at T=0.7 on 100 pilot edges (`scripts/llm/validate_probs.py`); fallback is k samples for `agreement` only (`prob_method: samples`). | k-sample frequencies | One call instead of k. Result recorded in the Phase 1 report. | open (pending validation) |
| D-E1 | 2026-10-30 | Extraction store is SQLite, keyed by (pair_hash, model, quantization, prompt_version, temperature, seed) rather than comment_id; edges map to rows through the pair hash of the visible (truncated) text. Identical pairs share one call. | Key by comment_id | Dedup is free; comment-level results are a join. Append-only (INSERT OR IGNORE), exported to Parquet shards with a sha256 manifest. | frozen |
| D-E2 | 2026-10-30 | Attribute set: agreement, emotional_charge, hostility, personal_attack. `TODO(verify)` against Chowdhury et al. (stance, affective tone, agreement) and justify deviations. | | | open |
| D-R1 | 2026-10-30 | Environment: `.venv` (Python 3.14.2), `uv` not installed; `pytest` collects 85 existing tests cleanly. Imports use the `src.` prefix like existing tests. `.gitignore` gets `!results/llm/` so small result files can be committed. | | | final |
| D-M4 | 2026-10-30 | **Fallback rule (pre-registered, git tag `fallback-rule-v1`).** If fewer than two candidate models are *available* by **2026-11-02** (available = pulled in Ollama and returning >= 99% valid JSON on the pilot slice), `llama3.1:8b` is the primary model (literature anchor to Chowdhury et al., who used Llama-3.1-70B). Any other candidates that arrive later become robustness runs. Otherwise D-M1 applies (pilot agreement with consensus, JSON validity, throughput). Neither branch may use agreement with GT. | Wait indefinitely; pick by GT | Downloads on this network are about 0.3 MB/s; a fixed date stops the choice drifting. | frozen |
| D-M5 | 2026-10-30 | Download queue: only `llama3.1:8b` is downloading; `qwen3:8b` and `gemma3:12b` pulls paused (not started). Nothing pulled beyond that without approval. | | Network bandwidth. | open |

### Candidate tag survey (ollama.com/library/<model>/tags, 2026-10-30; sizes are Ollama's, Q4_K_M unless noted)
Memory budget: weights <= ~14-16 GB. Thinking must be off (D-M2); newer families may think by default, so each needs a `think:false` smoke test before use.

| Family | Tag | Size | Note |
|---|---|---|---|
| Llama | `llama3.1:8b` | 4.9 GB | primary anchor; downloading |
| Qwen3 | `qwen3:8b` | 5.2 GB | hybrid thinking model; `think:false` |
| Qwen3 | `qwen3:14b` | 9.3 GB | same |
| Qwen3 | `qwen3:4b-instruct-2507-q4_K_M` | 2.5 GB | non-thinking instruct (cheapest Qwen option) |
| Qwen3 | `qwen3:30b-a3b-instruct-2507-q4_K_M` | 19 GB | MoE, ~3B active; **over budget**, small-subsample reference only |
| Qwen3.5 | `qwen3.5:9b-q4_K_M` (`qwen3.5:latest` is 6.6 GB) | 6.6 GB | newer; also `qwen3.5:4b` 3.3 GB, `qwen3.5:27b` 17 GB (tight) |
| Qwen3.6 | `qwen3.6:27b` | 18 GB | no small tag listed (27b/35b-a3b only); over budget |
| Gemma3 | `gemma3:12b` | 8.2 GB | |
| Gemma3 | `gemma3:27b` | 17 GB | tight, subsample reference |
| Gemma4 | `gemma4:12b` | 7.7 GB | newer |
| Gemma4 | `gemma4:e4b-it-q4_K_M` | 6.6 GB | (`gemma4:latest` 6.6 GB) |
| Gemma4 | `gemma4:26b` (MoE `26b-a4b`) | 16 GB | tight |

Proposed robustness pair if both arrive (two different families, one newer each, under 9 GB): `qwen3.5:9b-q4_K_M` (or `qwen3:8b`) and `gemma4:12b` (or `gemma3:12b`). Not decided; D-M3 stays open.
| D-T1 | 2026-10-30 | Throughput, not model quality, is the binding constraint: at 0.77 edges/s the 5% shared tier needs ~223 h. Run plan options are in the Phase 1 report; nothing is launched. | | Measured on llama3.1:8b, clean single-server baseline. | open |
| D-P2 | 2026-10-30 | **Prompt v1 fails on the pilot** (Kareem's labels only; Yasmina's pending): llama3.1:8b accuracy 0.587, kappa 0.205; 35 of 55 human-"agree" items predicted "disagree" (human disagree: 73/83 right; neutral 3/12). Inspection of errors: the model treats negativity toward a third party (e.g. Trump) as disagreement with the parent. Plan: prompt v2 clarifying that agreement is about the parent's position, not sentiment toward topics. To avoid overfitting, prompt edits use only the **dev half** (75 items, `data/llm/pilot/pilot_split.csv`, seeded split fixed before any change); the other 75 are scored once on the final prompt. Prompts are never tuned on GT. Prompt version is part of the cache key. | tune on all 150; few-shot examples drawn from data | Keeps a held-out accuracy number for the limitations slide. | open |
| D-P3 | 2026-10-30 | Labels in `pilot_labelling.md` are Kareem's and Yasmina's **agreed consensus** set (per Kareem); no inter-rater kappa exists, so it is not reported (limitation). Class mix: 83 disagree, 55 agree, 12 neutral. | Independent labelling + kappa | Kareem's decision. | final |
| D-P4 | 2026-10-30 | Prompt v2 (versioned prompts in `schema.PROMPTS`, v1 kept reproducible): agreement defined as siding with the parent's point, third-party hostility does not imply disagreement, 3 invented examples, compact one-line JSON requested. **Dev split (75), llama3.1:8b:** v1 acc 0.587 / kappa 0.234; v2 acc 0.627 / kappa 0.307; output tokens 35.9 -> 29.5 per edge, throughput +11% (0.84 -> 0.93 edges/s, n=75, noisy). Agree-vs-disagree AUC of the Guo weight is 0.76 (v1) and 0.75 (v2): the 8B model separates the classes only moderately whatever the wording. Held-out split not yet scored. `configs/llm/llm.yaml` now uses v2. No further prompt edits on dev without a new idea, to avoid overfitting 75 items. | v3 with data-derived few-shot examples (rejected: leakage into dev) | Wording alone does not fix the model's bias toward "disagree" (15 of 27 human-agree dev items). Model choice by pilot accuracy (D-M1) is the next lever. | open |
| D-M6 | 2026-10-30 | **Model comparison on the dev split (75), prompt v2, pilot labels only, no GT:** llama3.1:8b acc 0.627 / kappa 0.307 / AUC 0.75 / 0.93 edges/s; **qwen3.5:9b-q4_K_M acc 0.733 / kappa 0.548 / AUC 0.87**, mean max p 0.73 (llama 0.90), 100% valid JSON, logprobs present, 100% GPU, 4.8 GB loaded, 0.81 edges/s, 23.6 output tokens per edge. Tag verified by `ollama pull` on 0.40.11; `think:false` accepted. Held-out not yet scored. Candidate for primary under D-M1; gemma3:12b / qwen3:8b not yet tested. | | Pre-registered rule D-M1: best pilot agreement, validity >= 99%, throughput budget. Throughput is still the open issue (5% tier ~220 h at 0.8 edges/s). | open |
| D-M7 | 2026-10-30 | **Primary model: `qwen3.5:9b-q4_K_M`, prompt v2, frozen.** Selected under D-M1 on pilot dev (acc 0.733, kappa 0.548) and throughput, not GT. **Held-out (75, scored once): acc 0.707, kappa 0.439**, 100% valid JSON; combined 150: 108/150 correct (0.72). Dev/held-out gap is within noise for n=75. No further prompt edits; any change is a new prompt version and a new cache key. Robustness models (two other families) are added later per the multi-model plan; D-M4 fallback to llama3.1:8b is moot because the primary is chosen on merit. | llama3.1:8b (acc 0.63 dev) | Per D-M6. | frozen |
| D-A1 | 2026-10-30 | Pipeline A edge score = additive points, clipped to 0-10: agreement (disagree +1), emotional_charge (low 0, medium 1, high 2), hostility (none 0, mild 3, strong 6), personal_attack (+1). Table in `configs/llm/pipeline_a_rules.yaml` (version A-rules-v1); total over all 54 attribute combinations (tested), min 0, max 10. `TODO(verify)` against Chowdhury et al. 2026: this is an additive reading of their description, not their exact table. | Lookup table with hand-set values for all 54 combinations | Transparent and easy to change; any change is a new rules version. | open |
| D-A2 | 2026-10-30 | Weekly P_A = mean edge score over the week's extracted edges (duplicates counted per edge, not per pair); also median, share >= 7, n, and variants A_disagree (disagree fraction) and A_hostility (hostility only, 0/5/10). Weeks with n < 30 are flagged `low_n` but kept. Computed only from stored extractions (no LLM calls) by `scripts/llm/run_pipeline_a.py`; partial extraction runs report per-week `coverage`. | | Matches the plan; the n flag keeps thin weeks visible. | final |
| D-B1 | 2026-10-30 | Sign sources behind one interface (`pipeline_b/sign_inference.py`), all reading the cached extraction: `continuous_llm` w=(p_agree-p_disagree)(1-p_neutral); `binary_llm` argmax to +/-1, neutral dropped; `sentiment` = VADER compound of the reply only (no LLM, no parent context); `unsigned` all +1 (degenerate control: P_B=0 by construction); `noise_injection` wrapper (sign flips) for later. | | Per plan. VADER sees only the reply, so it is a weak, context-free baseline. | final |
| D-B2 | 2026-10-30 | Graph: per week, undirected, user-pair weight = mean of the pair's interaction weights (`TODO(verify)` vs Guo et al.; `pair_aggregation` configurable), count kept, self-loops dropped, zero-weight pairs dropped. Headline = giant component; full-graph P_B recorded. Weeks with < 40 pairs (or giant component < 20 nodes) are NaN with a reason. | | Per plan. | open |
| D-B3 | 2026-10-30 | Frustration F = sum of |w| over edges violated by a two-camp partition. Heuristic: spectral start, plus 9 simulated-annealing starts (work budget ~2e6 node-visits per restart, so 100-5000 sweeps), each polished by greedy single-node flips; best of 10 restarts. Validated against an exact ILP (scipy HiGHS) on 16 random-sign graphs of 36-77 nodes (hardest, null-like case): optimal in 14/16 (88%), mean relative gap 0.08%, max 1.2%; the heuristic never beats a proved optimum (tested). Gap at 40k+ nodes is NOT verified (ILP cannot solve those). An earlier annealing budget (100 sweeps) gave 38% optimal and a 5% mean gap, so the budget was raised before use. | greedy-only (gap ~5%) | Same heuristic scores observed and null graphs, so residual gap partly cancels in P_B but not exactly; revisit if a gap at scale matters. | open |
| D-B4 | 2026-10-30 | P_B = 1 - F_obs / F_null; F_null = mean frustration over R sign-shuffled copies of the same topology (edge weights permuted among edges). P_B = 0 when F_null = 0 (e.g. all-positive; tree-like graphs have no cycles to frustrate). Secondary null: signed-degree-preserving rewiring (double edge swaps inside positive and negative edge sets separately; 10 swaps per edge), reported as P_B_rewire. R: 50 sign-shuffle draws and 10 rewires for continuous_llm, 20 and 0 for the other sources. `TODO(verify)` the exact normalisation in Guo et al. Raw F, F_null mean/sd and total weight A are stored. | | Per plan. Cost is small (see Phase 3 report). | open |
| D-B5 | 2026-10-30 | Camp assignments per week (giant component) saved to `camp_assignments.parquet`. `eval/camp_recovery.py` is the only code that reads labels (balanced accuracy of the better side orientation among labelled users, vs 200 label shuffles; weeks with < 5 labelled per side skipped). A test fails if any pipeline_a, pipeline_b or llm module references labels or the eval module. | | Keeps labels out of the pipelines. | final |
| D-B3a | 2026-10-31 | **Amendment to D-B3 (annealing budget).** Synthetic run 1 and `synth_diag_scale.py` showed the heuristic under-converged on weakly polarized graphs above ~4k nodes. New rule: 5000 SA sweeps up to 15k nodes, then a ~7.5e7 node-visit budget with a floor of 1000. Null draws run in a 6-process pool (identical results, ~2.4x faster). Cost is about 1.8 s per frustration run at 3.3k nodes. Residual non-convergence at weak signal is a limitation. | fixed 100-1000 sweeps | See `docs/reports/phase_4_report.md`. | open |
| D-M8 | 2026-10-31 | Stronger model for the larger machine: `qwen3.5:27b-q4_K_M` (17 GB). Not installed in the Mac model store; pulled to the portable SSD only. Not run on the 24 GB Mac (does not fit beside other work). To be tested on the same pilot dev/held-out split and prompt v2 before any use; primary stays qwen3.5:9b until then (D-M7). | pulling to ~/.ollama | Memory. | open |
| D-E3 | 2026-10-31 | **Clarification of the eval-spec-v1 decision rule, logged BEFORE any 5% comparison number exists:** B wins only if the delta (rho_B - rho_A) CI on GT#2 excludes 0 AND rho_B itself is positive; "less negative than A" is never a win. For partial runs the full-week GT columns (`gt1_excess`, `gt2`) are PRIMARY; the 5%-matched columns (`*_0.05`) are secondary and labelled, because they were computed on all 5% threads, not on the processed thread prefix. Spec otherwise unchanged. `scripts/llm/rq1_compare.py` implements this. | 5%-matched as primary | Matched columns do not match a partial prefix. | frozen |
| D-T2 | 2026-10-31 | Windows 3090 throughput: OLLAMA_NUM_PARALLEL 4/8/16 all gave 1.30 edges/s (200-edge benchmark, peak VRAM ~10 GB); server log shows every request on `slot id 0` (3,772/3,772), so qwen3.5:9b is served single-slot in Ollama 0.40.13 (cause unconfirmed; likely the hybrid architecture is not batched). Real run: ~2.9 pairs/s (about 59 h for the full 5%). Server fixed at 4 slots (equal speed, least VRAM, matches config). Server env: MAX_LOADED_MODELS=1, FLASH_ATTENTION=1, CONTEXT_LENGTH=4096, KEEP_ALIVE=30m (`scripts/llm/start_ollama.ps1`). Not pursued: llama.cpp `llama-server` for the primary (would change the serving engine and require pilot re-scoring) and qwen3.5:27b (slowest, needs its own pilot). gemma3:12b is expected to batch (standard transformer); its speed will be measured at Step 7. | llama-server side test; 27b | Serving-engine change risks shifting outputs; GPU is shared with the running extraction. | open |
| D-O1 | 2026-11-01 | Overnight plan (user asleep, deadline close; no cutoff given): `scripts/llm/overnight.py` supervises the 5% extraction. **Default cutoff 07:30 local 2026-11-01 (chosen conservatively; ~8 h, roughly 80k pairs), logged here before any 5% result.** First checkpoint evaluation at 30,000 pairs, then every 2 h (A, B, camp recovery, rq1_compare; CPU only); restarts the extraction if it dies; at the cutoff touches STOP, runs the final evaluation, scores `gemma3:12b` on the pilot (prompt v2, dev + held-out), writes a draft `docs/reports/rq1_5pct_report.md`, commits and pushes. The 5% gemma robustness run is NOT started automatically. AC sleep/hibernate/monitor timeouts set to never (powercfg) so the PC stays awake. | Run until the user wakes; no automation | Partial results must exist by tomorrow. Spec, prompt, model and thresholds unchanged. | open |
| D-O2 | 2026-11-01 | Amends D-O1: the 07:30 cutoff is removed at the user's request. The 5% extraction runs until the user is back; the supervisor only logs and runs CPU-only checkpoint evaluations (first at 30k pairs, then every 2 h) and refreshes the draft report after each. Final stop, robustness-model pilot scoring and the full report are done on the user's return (creating `logs_llm/FINISH` triggers the supervisor's wrap-up; the hard fallback stop is 23:59 on 2026-11-01). | Fixed 07:30 stop | The user prefers maximum coverage; nothing is lost by running longer. | open |
| D-E4 | 2026-11-01 | **Final 5%-prefix result and how it is reported.** 135,678 edges (22% of the tier, thread-prefix, 53 weeks, B scored in 53/53). Under the eval-spec-v1 rule plus D-E3, the primary comparison (full-week GT#2) is met literally: delta rho_B - rho_A = +0.44, 95% CI [0.06, 0.70], rho_B = +0.07. We report it with the caveats that rho_B is indistinguishable from 0 (p 0.75), the delta is driven by A's negative correlation (-0.38 GT#2, -0.44 GT#1), the sample-matched secondary columns give no winner, the CI crossed 0 at the 77k and 102k cuts, and no Holm correction was applied. The rule is NOT tightened after seeing numbers. Two exploratory checks (bootstrap seed stability, partial-week sensitivity) are labelled as such. | Calling it a clear B win; calling it "no winner" because the margin is thin | Honest report of both the rule outcome and the weakness of the evidence. | final |


---

# Final-milestone pre-registration (tag `prereg-final-v1`)

Added 2026-11-11, before any new correlation with ground truth was computed. Frozen entries are never edited; later changes get a new dated entry (D-E7, ...). Source draft: `docs/final_push/PREREG.md`.

## D-E5: How the full-5% RQ1 result is reported (final)

**Date:** 2026-11-10. **Status:** final. **Applies to:** `results/llm/rq1_5pct/rq1_5pct_full_*` (A `20261107T121812_pipeA_5pct_full`, B `20261107T121822_pipeB_5pct_full`, git `022dba0`).

1. The full-5% result is **the** pre-registered RQ1 result under eval-spec-v1 and D-E3. It is reported as: *"The pre-registered decision rule is met on both the primary and the secondary truth (delta rho on GT#2 full = +0.65, 95% block-bootstrap CI [0.21, 0.94]). However, rho_B is not distinguishable from zero (+0.17, circular-shift p = 0.38), and the difference comes mainly from Pipeline A being negatively associated with both truths."*
2. It is never reported as "B tracks polarization" or "network structure is better" without the qualification in point 1.
3. The items eval-spec-v1 listed as not done (Holm, composition baselines, the 06-27 split, noise ceilings) are now computed (D-E6 §A) and reported beside it, whatever they show.
4. Seed stability (`rq1_bootstrap_stability.py`, 5 seeds × 10,000 draws) and the partial-week check (`rq1_partial_week_sensitivity.py`) are run on the full-5% runs and reported as robustness checks.

---

## D-E6: Final-milestone analyses (confirmatory unless marked otherwise)

**Date:** 2026-11-10. **Git SHA at freeze:** `f56e579` (code state; the freezing commit is the one tagged `prereg-final-v1`, which cannot contain its own hash). **Tag:** `prereg-final-v1`.

### General rules
- **Truths.** Primary: full-week `gt1_excess` and `gt2` from `results/ground_truth/ground_truth_weekly.csv`. Rate-matched truths are secondary where they exist.
- **Statistics.** These are unchanged from eval-spec-v1: Spearman rho on levels, circular-shift permutation p, 4-week moving-block bootstrap (2,000 draws, seed 0) for every delta and every CI.
- **Holm correction.** Applied within each family listed below, at α = 0.05. A "significant" claim requires the Holm-adjusted p.
- **"B tracks a truth"** means: rho_B > 0 and Holm-adjusted circular-shift p < 0.05 on that truth.
- **"Pipeline X beats Y"** keeps the D-E3 form: the delta CI excludes 0, and rho_X > 0, on the truth that leans against X. For B and C that truth is GT#2. For A it is GT#1.
- **Variants.** Each pipeline has one headline variant per density, listed below. Every other variant is a robustness check and never a headline.

### §A Completion of eval-spec-v1 on the full 5% (family A: 4 tests = {A, B} × {GT#1, GT#2})
- A1. Holm-adjusted p for rho_A and rho_B on the two primary truths.
- A2. Composition-only baselines: weekly r/politics share, rep/dem labelled-user ratio, new-user share (from `results/gt1_drivers/drivers_weekly.csv`, or recomputed per `SPEC_ANALYSES.md` A1 if that file lacks a column). Each baseline's rho with each truth is reported beside rho_A and rho_B. We also report partial rho_A and partial rho_B, controlling for each baseline.
- A3. Before/after 2016-06-27: rho_A and rho_B computed separately within each segment (descriptive, with bootstrap CIs; no win rule).

### §B Mechanism tests on the existing cache
- **H-NC (noise ceiling, descriptive).** Split-half reliability (Spearman-Brown) of P_A and P_B, computed as in SPEC_ANALYSES A2. Disattenuated rho = rho / sqrt(rel_pipeline × rel_GT), using rel_GT1 = 0.93 from the handbook, and rel_GT2 from its sample stability as a lower bound. These are reported with no decision rule.
- **H-AL (alignment, confirmatory).** On edges with both endpoints labelled (main labels, dem/rep), the continuous_llm sign source has a lower mean Guo weight on cross-camp than on same-camp edges: Δw = mean w(cross) − mean w(same) < 0, with a 95% CI from a thread-cluster bootstrap (1,000 draws, seed 0) that excludes 0. Secondary outcomes, reported with no rule: P(disagree), hostility and personal attack, and the same Δ for the binary_llm and VADER sources. Family H-AL contains this one test.
- **H-AN (why A runs negative, confirmatory).** (i) The weekly cross-camp share s_t (among labelled-both edges in the 5% extraction) is negatively associated with GT#1 (rho < 0). (ii) Controlling for s_t moves rho_A(GT#1) toward 0: |partial rho_A| < |rho_A|, with a bootstrap CI on the difference that excludes 0. Family H-AN: 2 tests.

### §C Pipeline C (SPEC_PIPELINE_C.md)
- **Variants (both confirmatory, fixed in SPEC_PIPELINE_C.md):** C1 is the intensity-weighted Guo sign, w_C1 = w_B · (1 + h + a + 0.5e). C2 is a frozen `bge-base-en-v1.5` pair embedding with a ridge head trained on w_C1, using out-of-fold predictions on the 5% tier. Both use the giant component, P_C = 1 − F/F_null, and R = 50. The headline C at each density is C1. C2 is reported beside it, and as a rung of the RQ3 ladder. C3 is exploratory.
- **Decision rules.** "C beats B" requires delta (rho_C − rho_B) CI > 0 **on GT#1**, and rho_C > 0. GT#1 is used here because GT#2 is a language-based truth, and text features could improve rho on GT#2 without any structural gain (circularity). "C beats A" uses the D-E3 form on GT#2. Family C: 2 truths × 2 comparisons = 4 tests.

### §D Density ladder (H1, the main new confirmatory test)
- **Sign source:** the encoder selected under SPEC_ENCODER (frozen at gate G-ENC; its checksum is recorded in an addendum D-E6a written *before* any encoder-based GT comparison).
- **Densities:** 1%, 5%, 20% thread samples (the existing independent draws) and 100% (all cleaned shared-venue edges). Mean degree per density is recorded from the giant components.
- **H1a (trend).** Across the four densities, rho_B(GT#2 full) increases with density: the Spearman correlation between density rank and rho_B is +1 (monotone), **or** rho_B(100%) − rho_B(5%) > 0 with a bootstrap CI excluding 0. The same test is run on GT#1. Family D-trend: 2 tests.
- **H1b (tracking at full density).** At 100%, B tracks GT#2 and/or GT#1 (definition above, Holm over the 2 truths).
- **H1c (head-to-head at full density).** The D-E3 rule (B vs A on GT#2), with A and B both computed from the encoder at 100%.
- **Fallback.** If full-density B cannot finish for all weeks, the weeks are the 27 odd-numbered ISO weeks of 2016 (fixed now), and every test is reported on those weeks at all densities.

### §E RQ3: sign quality (H3)
- Sign-quality ladder: unsigned, VADER, C2 (embedding), distilled encoder, binary_llm, continuous_llm. Each rung is placed on the x-axis by its *measured* pilot accuracy, not by an assumed order. Each rung's accuracy is measured on the 150-item human pilot (accuracy of agree vs disagree, excluding neutral). For VADER the threshold is fixed at compound > 0.05 = agree, < −0.05 = disagree.
- **H3 (confirmatory).** On continuous_llm weights at 5%, P_B's camp recovery and rho_B(GT#2) both decrease as the noise-injection rate p ∈ {0, 0.05, 0.1, 0.2, 0.4} increases (Spearman over p ≤ −0.9, 10 seeds per p, averaged). Family: 2 tests.

### §F RQ2: conditions (all descriptive; no win rules)
Rolling 2- and 4-week windows, calendar months, thinning to 50% and 25% of threads, high- vs low-GT quartile weeks, and the discordant-ally share (negative edges within a camp) against the per-week A−B divergence. Results are reported as tables and figures with bootstrap CIs.

### §G RQ4: forecasting
- **Target:** ΔGT_t = GT_t − GT_{t−1} (GT#1 and GT#2 separately).
- **Models:** persistence (ΔGT = 0); A (ΔGT_t ~ ΔP_A_{t−1}); B (ΔGT_t ~ ΔP_B_{t−1}); A+B. All are OLS refit at each origin, with rolling origins t = 24 … 53, one step ahead.
- **Metric:** MAE. Diebold–Mariano test against persistence (two-sided, HAC variance), reported with the caveat about the small sample.
- **Expectation stated in advance:** no model beats persistence (the first-difference rho is about 0 in §12.6). A null result is reported as a finding.

### §H Confirmatory replication on 2017 (only if Phase 3 runs)
Every rule, threshold, the encoder checkpoint, the label rule (the 58 supporter subreddits; any subreddit absent in 2017 is noted, not replaced) and the GT code are frozen as of the D-E6a addendum. The H1b, H1c, H-AL and C tests are repeated on 2017 at full density. A 2017 result counts as a replication only if it has the same sign and is significant under the same rule. Pooled 2016+2017 (106 weeks) is reported as secondary.

### What is exploratory (every output is labelled `exploratory`)
- C3 (edge-embedding coherence), the per-venue split, PolitiSky24, SRQ, `gemma3:12b`, and 2015.
- Any analysis not listed in this entry.

## D-E6a. Encoder freeze after a failed G-ENC gate (deviation from PREREG, 2026-11-13)

**Gate result: G-ENC FAILED** under SPEC_ENCODER §5–7, after the one permitted retry. Selection (validation only, recorded in `results/llm/final/encoder/gate.json` before any test/pilot read): E3 `microsoft/deberta-v3-large` (val agreement 0.7926) over E2 ModernBERT-base (0.7675) and E1 deberta-v3-base (0.7629).

Selected checkpoint: `data/llm/encoder/E3/best.pt`, sha256 `42829001895a2c2e325edf9751355e206cfff862c2c1f42e2d716c70d9df622f`, store model `enc-deberta-v3-large-distill-v1` / `fp16` / `enc-v1`.

| Check | Value | Threshold | Result |
|---|---|---|---|
| 1. Test agreement accuracy vs LLM (n = 22,890) | 0.797 | ≥ 0.85 | **fail** |
| 2. Test Guo-weight Spearman | 0.841 | ≥ 0.80 | pass |
| 3. Pilot 3-class accuracy vs human consensus (n = 150) | 0.780 (LLM on the same items: 0.720) | ≥ 0.65 | pass |
| 4. Weekly P_A Spearman, encoder vs LLM, 5% tier (53 weeks) | 0.995 (Pearson 0.996) | ≥ 0.90 | pass |
| 5. Throughput | 196.5 pairs/s in the gate run | ≥ 200 | **fail as recorded** |

Check 5 was measured while the 12-worker CPU job queue was running and starving tokenization. Re-measured on the idle machine (same 3090, 8,000 val pairs): 376–390 pairs/s. The recorded gate value is not changed; the re-measurement is reported next to it.

**Deviation.** The pre-registered fallback (LLM on the 20% tier for 12 weeks, about 3.5 days) does not fit the project timeline, which needs Phase 2 results immediately for the remaining RQs. Phase 2 therefore uses the E3 encoder anyway. Every encoder-based result is labelled *"deviation: encoder failed G-ENC check 1 (edge-level agreement 0.80 < 0.85)"*. Reasoning recorded now, before any encoder-based GT comparison: the failed check is edge-level imitation of the LLM's argmax, where most errors are agree↔disagree confusions near the neutral boundary; the pipeline-level fidelity check (4) passes at 0.995, and the encoder agrees with human labels more often than the LLM does (check 3). The P2.5 anchor check (encoder vs LLM A/B/C at 5% on the same edges) is mandatory and reported next to every ladder result. The fallback design (LLM, 20% tier, ISO weeks 2, 6, …, 46) remains available as a robustness run if time allows.

**Freeze.** As of this entry the E3 checkpoint above, the store context, and all pipeline rules (D-E6) are frozen for Phase 2 and Phase 3. No further encoder training or selection.

### D-T3 (2026-11-18): Ollama parallelism re-test on the 3090 (Ollama 0.40.16; `scripts/llm/par_test.sh`; 150 pilot-slice edges, fresh stores under `data/llm/bench/`)
| Model | OLLAMA_NUM_PARALLEL | edges/s | tokens/s | note |
|---|---|---|---|---|
| qwen3.5:9b-q4_K_M | 1 | 2.13 | 50 | no "does not support parallel requests" warning (it was logged under 0.40.13, D-T2) |
| qwen3.5:9b-q4_K_M | 8 | 2.85 | 67 | +34% over 1 slot |
| gemma3:12b | 1 / 4 / 8 | 1.29 / 1.91 / 2.07 | 36 / 54 / 58 | +61% at 8 slots |

Reading: Ollama now batches both models, but sub-linearly (1.3-1.6x at 8 slots, far from 8x), and single-slot qwen3.5 is faster than the 1.30 edges/s of D-T2 (cause not isolated: Ollama version or benchmark conditions). At about 2.9 edges/s the 20%-tier 12-week fallback (about 620k edges) would still take about 60 h. Next: benchmark a true continuous-batching server (llama.cpp `llama-server`, or vLLM under WSL2). Not a model or prompt change; no ground truth used.

D-T3 addendum (2026-11-18), where the time goes for one qwen3.5:9b edge on the 3090 (Ollama 0.40.16, keep-alive session as in production, 24 edges): prompt 512 tokens (411 are the fixed instruction, mean reply text 482 chars), prefill about 150 ms with the instruction prefix cached (about 320 ms when each request opens a fresh connection and misses the cache), decode about 218 ms for 23.5 output tokens (about 108 tok/s), total about 380 ms. The JSON constraint and the token probabilities cost only about 14% of decode (257 vs 216 ms), so CPU-side constrained decoding is not the bottleneck. Decode is memory-bound and should batch almost for free; prefill is compute-bound and does not. With perfect decode batching the 3090 ceiling is about 1 / 0.15 s = 6-7 edges/s unless prefill per edge is also reduced; Ollama reaches 2.85 at 8 slots, so its batching is also incomplete.

### D-T4 (2026-11-18): llama.cpp `llama-server` benchmark on the 3090 (qwen3.5:9b-q4_K_M, the same GGUF blob Ollama uses; release b12503, CUDA 12.4, sha256-verified; `scripts/llm/bench_llamaserver.py`)
Launch: `llama-server.exe -m <gguf> -ngl 99 -np N -c N*2048 -fa on --port 8081`; request = same system prompt v2, JSON-schema grammar, temperature 0, top-10 logprobs, thinking off. Binaries live in `C:\Users\admin\llama_cpp\b12503\bin` (outside the repo).
| Setup (150-400 pilot / random 5%-tier edges) | edges/s |
|---|---|
| Ollama 0.40.16, 8 slots (D-T3) | 2.85 |
| llama-server, 1 client | 2.92 |
| llama-server, 8 clients (np 8) | **5.02** |
| llama-server, 16 clients (np 16, -ub 1024) | 5.22 |
| llama-server, 8 clients, no logprobs, no grammar | 6.04 |
| two llama-server processes on the same GPU, 8 clients each | **6.3 combined** (3.17 each) |
| llama-server, gemma3:12b (dense; diagnostic only, no grammar) | 1.64 (1 client) / 2.64 (16 clients) |
Parity with the Ollama run on the 150 pilot edges: 0 invalid, field agreement 97.3% (agreement) / 98.0% (emotional_charge) / 97.3% (hostility) / 99.3% (personal_attack), mean |delta p_agree| 0.009 (max 0.123). The instruction prefix is cached (389 of about 515 prompt tokens reused; 126 new tokens in 86 ms).
Not the bottleneck (no gain): the JSON grammar (4.84 vs 5.02 edges/s), a greedy-only sampler chain, top_logprobs 3 instead of 10, more slots, larger batch sizes. Logprobs cost about 25% (6.04 vs 4.84). Batched decoding only reaches about 150-200 aggregate tok/s (single stream about 100); GPU utilization averages about 60% at about 250 W, and a second process adds only 21%, so about 6 edges/s is the practical llama.cpp ceiling for this model and prompt on this GPU. The limit is not specific to the hybrid architecture (gemma3 is slower).
At about 6 edges/s: the 20%-tier 12-week fallback (about 620k edges) is about 29 h; the whole 20% tier (about 2.7M) about 127 h. Next levers: shorter output (23.6 tokens now, a compact format could be about 9), fewer uncached prompt tokens, vLLM under WSL2, a faster (40-series) GPU, a second GPU.

D-T4 addendum (2026-11-18), where the llama-server ceiling comes from. One server process, 16 clients: GPU utilization 53% on average (min 7, max 99), power 241 W, and the server's main thread runs at 93% of one core while the other 15 cores idle, so a single process is CPU-bound on its scheduling thread. Two processes (np 8 each): 6.3 edges/s combined. Three processes (np 4 each, 4 clients each): GPU utilization 93%, power 325 W (of 350), but only 5.4 edges/s combined (1.8 each): once the GPU is saturated, extra processes only time-slice it. So the practical ceiling is the GPU itself, at about 160 ms of GPU time per edge (about 126 uncached prompt tokens plus about 24 output tokens), not the CPU. WSL2 sees the RTX 3090 (31 GB RAM, 949 GB disk, python 3.12). Levers that cut GPU time per edge: fewer output tokens, fewer uncached prompt tokens (truncate long replies), a faster engine or GPU, a second GPU.
