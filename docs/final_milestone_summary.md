# Final milestone: full project summary (context pack for building the presentation)

**Project:** *Is the Network Worth Building? LLM Scores vs. LLM-Signed Networks for Measuring Polarization*
**Course:** CSCE 5265 Social Networks Analysis & Mining (AUC). **Team:** Yasmina Mahdy (data, user labels, ground truths) and Kareem Elnaghy (LLM labelling engine, Pipelines A/B/C, evaluation).
**Snapshot:** Sunday 2026-11-29, about 04:50 local time. Compiled from the repo (`docs/`, `results/`, `archive/`) and the analysis folders on `D:\analysis_v3\` and `D:\SNA_gt\`.

> **The current write-up is `docs/rq_writeup.md` (Sunday afternoon). It replaces this file wherever they differ:** headline network score, Pipeline B and C descriptions, RQ6 and the slide list.
>
> **Read `docs/slide_notes.md` first:** it lists what the slides must say and must not claim.

> **To the Claude chat reading this:** this document is the single source of truth for the final presentation. Use only the numbers here (every one has a source file in section 13). Do not claim that the network (Pipeline B) wins, and do not call a correlation a measure of polarization unless it says so. Section 12 has a suggested slide storyline. Section 11 lists the caveats every results slide must carry. The ground-truth (GT) package is **FROZEN** (declared 29 Nov, version 2026-11-28T02:24:07, unchanged since assembly). The 5% results are the confirmatory ones; everything at 20%, RQ V and Pipeline C is **exploratory**.

---

## 0. The answer in one minute

- We compared two ways of turning the same Reddit reply text into a weekly polarization score, using the same LLM (Qwen3.5-9B):
  - **Pipeline A (text scoring):** a faithful implementation of Chowdhury et al. (2026). The LLM labels stance, affect and agreement, and heuristic rules turn each exchange into a score from 0 to 10.
  - **Pipeline B (signed network):** our implementation of Guo et al. (2026). The LLM signs each reply edge (agree/disagree), we build a weekly signed user graph, and we measure normalised frustration against a sign-shuffled null.
- We scored both against **LLM-free ground truths** built from user sides inferred from posting in partisan supporter subreddits. The primary GT is the **cross-side vote penalty** (`gt2_vote_polarization`); the structural GT is **thread segregation** (`gt1_excess`).
- **RQ I (does B beat A?): No.** A tracks the primary GT better (ρ 0.50 vs −0.05; Δρ −0.55, 95% CI [−0.93, −0.11]), but the pre-registered circular-shift test does not reject (p 0.28). A's advantage disappears in first differences and once the weekly left/right user mix is held fixed. So it is mostly shared composition, not measured polarization.
- **Reliability is the core finding.** P_A is internally reliable (split-half 0.87). **P_B is not (0.09 to 0.13).** At a 5% thread sample, the weekly signed graph is too sparse and noisy for frustration to give a stable weekly series.
- **RQ II (when does structure help?):** under none of the pre-specified conditions (sign discordance, sparsity sweep, 2- and 4-week windows).
- **RQ III (do better signs give better measurement?):** LLM signs are much more accurate than VADER sentiment signs (held-out 69% vs 48%), but this gives **no gain** in GT tracking (Δρ −0.10, p 0.78). Adding sign noise changes the graph's score series but not its (null) relation to the GTs.
- **RQ IV (forecasting):** adding B does not improve one-week-ahead forecasts of GT change (DM-HLN p 0.81), and **no model beats persistence**.
- **At 20% (exploratory):** P_B becomes more reliable but stays below the 0.5 bar (0.09 at 5% -> 0.18 with all 5 seeds). RQ I still does not favour B (delta rho -0.18, p 0.57) and RQ IV is still null. **RQ III differs on the primary GT:** LLM signs beat VADER signs (delta rho +0.42, 95% CI [0.02, 0.70], one-sided p 0.020), but the underlying 20% sign-arm scores are unreliable (split-half about 0.10), it is absent in first differences (p 0.18) and it reverses on the structural GT (-0.28). Report it as an exploratory signal, not as support for H1.
- **Honest framing:** *in this setting, building the signed network did not add measurable value over direct LLM text scoring, and we can show why: unreliable sparse graphs, weak partisan alignment of disagreement, and composition confounds that also drive the ground truths.*

---

## 1. Research questions (from the proposal)

| RQ | Question | Status in the final milestone |
|---|---|---|
| **RQ I** | Does routing through a signed network (B) beat direct LLM measurement (A) at tracking ground-truth polarization? | Answered (5% tier, pre-registered) |
| **RQ II** | When does structure add value (window size, graph density/sparsity, level of polarization, sign discordance)? | Answered (5% tier, pre-registered H2a/H2b + descriptives) |
| **RQ III** | How much does edge-sign accuracy matter (sentiment vs binary LLM vs continuous LLM signs vs unsigned)? | Answered (5% tier, separate frozen plan); 20% exploratory point results in, robustness running |
| **RQ IV** | Does the structural score improve forecasts of change in polarization over content-only and persistence baselines? | Answered (5% tier, pre-registered) |
| RQ V | Drivers of change (exploratory) | Run as exploratory on 29 Nov (section 8.7). PolitiSky24, SRQ and Conflict-Bias-Eval stay cut. |

Main dataset: **Reddit Politosphere, all of 2016** (the proposal's other datasets were cut).

---

## 2. Project timeline (how we got here)

| Phase | Dates | What happened |
|---|---|---|
| Data and scope | Oct 2026 | Politosphere 2016 parsed; reply-edge graph; weekly windows; cleaning rules; user side labels; GT#1 and GT#2 designed (Yasmina). |
| **Midway** | ~1 Nov | Working A/B pipelines on Ollama `qwen3.5:9b-q4_K_M`, prompt v2. Synthetic validation passed 6 of 8 checks. Preliminary RQ1 at 5% (22% of the tier): "no clear winner". Pipeline A was then a mean hostility score, not yet Chowdhury. |
| Final push, round 1 | 11–18 Nov | Pre-registration (tag `prereg-final-v1`, D-E5/D-E6). Phase 1 closed RQ1 on the full 5% (Ollama): noise ceilings, alignment test, why A ran negative, Pipeline C, RQ3 ladder, RQ4. Distilled encoder (deberta-v3-large) **failed its gate**; density ladder 1/5/20/100% ran under a declared deviation; **H1 (structure helps with density) failed**, confounded by composition. |
| **Restart, LLM-first** | 18 Nov | Decision: drop the encoder; the priority is making real LLM labelling work at scale. Earlier results kept as history only. |
| Engine work | 18–24 Nov | Ollama 2.85 edges/s → llama-server 5–6 → **vLLM 15.65 edges/s** (D-M9). Full 5% B relabelled on vLLM bf16 (D-M10). |
| Pipeline A redesign | 26 Nov | A rebuilt to follow **Chowdhury et al. 2026** faithfully. The first stance run was **stopped**: ~30% of "republican" labels were comments attacking Trump (it labelled the party discussed, not the side taken). New stance rules, gold sets, prompts, a thinking pass and a quantisation check followed. |
| Ground-truth rebuild | 24–28 Nov | GT2 rebuilt (v3, then v4) as cross-side **reply-reception** measures; events check; GT1 review; cross-side, modularity and sentiment baselines; final GT package (28 Nov 02:24). |
| Final labelling | 26–28 Nov | **Two GPUs**: A on an RTX 4080 (fp8), B on an RTX 3090 (bf16). A 5% complete (one-shot + thinking). B 20% complete. A 20% running (4 of 53 weeks). |
| Final analyses | 27–28 Nov | Frozen plans for RQ I/II/IV and RQ III, run on the 5% tier against the GT package. |

---

## 3. Data

### 3.1 Source and scope
- **Reddit Politosphere** (comment dumps plus subreddit and user metadata), **2015-12-28 to 2016-12-26**.
- **Measurement venue ("shared"):** r/politics + r/PoliticalDiscussion. These are neutral venues where both sides meet. The special subreddits (AskTrumpSupporters, enoughsandersspam, RepublicansForSanders, AskDemocrats, AskThe_Donald) are kept in the data but not used for labelling.
- **Windows:** weekly, Monday 00:00 UTC, 53 weeks. The first (2015-12-28) and last (2016-12-26) weeks are partial, so **the 51 full weeks are the primary unit of analysis**. Monthly windows were an early check only.

### 3.2 Cleaning (decided 21 and 28 Oct)
- Comments: 2016 range, US political subreddits, author not `[deleted]`, not a bot or AutoModerator, language `en` or undetermined.
- **Edges:** comment-to-comment replies only, directed from the replier to the parent's author. Self-replies and replies to dropped parents are removed.
- Minimum activity **k = 3** (sent + received ≥ 3 in the full week, computed before sampling).
- **Heavy posters** (more than 500 replies sent in a week) are excluded, together with the replies sent to them.
- `[removed]`/`[deleted]` and privacy-script texts are skipped.

### 3.3 Thread sampling (tiers)
- Whole threads, stratified by size and subreddit, at a fixed **rate per week** (1%, 5%, 20%), so weekly activity trends survive. Each tier is an independent draw.
- **5% tier (primary for every RQ):** 11,160 threads, **617,568 reply edges = 617,041 unique (reply, parent) pairs**. Pipeline A also labels 74,313 thread-starting comments (691,354 A items in total).
- **20% tier:** 2,736,711 edges = 2,733,767 unique pairs. Exploratory only (decision D-M10).
- Per full week at 5%: reply pairs min/median/max **4,464 / 11,973 / 25,345**. The election week (2016-11-07) is the largest.

### 3.4 User side labels (the basis of every ground truth)
- **Posting-based rule (`main`):** count a user's comments with score ≥ 1 in 58 party-tagged supporter subreddits. A user is labelled if they have at least 10 such comments and at least 75% fall on one side. Sanders supporters count as Democrats.
- **Leave-the-venue-out:** a user's side for a venue is computed without that venue's own comments.
- **Result:** **100,108 labelled users (64,864 rep + 35,244 dem)**. Another 7,597 eligible users are "mixed" and unlabelled. Labels agree with self-declared votes about 80% of the time. `gold` = self-declared voters, used as a check.
- **Caution on "left share":** it depends on the base. Labelled users in the file are 35% left, distinct active labelled authors over the year are 42% left, and replies written are 67% left. Always say which base.

---

## 4. Ground truths (LLM-free reference series)

**Final package:** `D:\SNA_gt\final\` (`GROUND_TRUTHS.md`, `ground_truth_final_weekly.csv`, version **2026-11-28T02:24:07**, csv sha256 `e298552e…`, validation **314/314 checks passed**).

Every series is an **excess**: the real weekly value minus the same calculation with left/right labels shuffled among users, so 0 means "no more than chance". Pipelines are scored on the **weekly ordering (Spearman)** across the 51 full weeks, not on raw values.

### 4.1 The two primary series
| Series | Family | What it measures | Reliability | Events |
|---|---|---|---|---|
| **`gt2_vote_polarization`** (PRIMARY) | event-responsive | **Cross-side reception:** how much lower replies to the other side are voted than replies to one's own side, beyond chance. Vote score = reply score / distinct active authors that week in that subreddit (visibility-corrected). Higher = more polarized. | split-half **0.954**; full vs 20% **0.518** | The only GT that **reacts to tier-1 events**, by going **down** (the cross-side penalty weakens): the raw `vote_excess`, with the opposite sign, jumps +0.60 SD (p 0.0003, BH q 0.0045; 8 of 11 events); holds without election week |
| **`gt1_excess`** (PRIMARY, structure) | structure | **Thread segregation:** Duncan dissimilarity index of how labelled Democrats and Republicans spread over the week's threads (each user once per thread, threads weighted by labelled users) | split-half 0.993; full vs 20% 0.916 | Does **not** react to events; mostly slow trend and composition; drops at 2016-06-27 |

### 4.2 Secondary, robustness and optional series
| Series | Role | Note |
|---|---|---|
| `gt2_vote_abs_excess` | secondary | absolute vote asymmetry; ≈ −1 × the signed gap (ρ 0.96) |
| `gt2_dict_abs_excess`, `gt2_dict_excess`, `gt2_dict_within_thread_excess` | secondary | Simchon et al. polarization-dictionary word rate, cross- vs same-side. About 58% of the gap is *which threads* people reply in; a few topic words carry most of the rest. The abs version reacts the week after events. |
| `gt2_contro_abs_excess` | robustness | Reddit controversiality flag; the signed version cancels out; least reliable |
| `gt1_equal_weight_excess`, `gt1_sqrt_weight_excess` | robustness | GT1 with other thread weights (ρ 0.77 / 0.89 with GT1) |
| `modularity_m1_excess` (label-free), `modularity_m2_excess` (labelled) | robustness | Louvain Q minus a degree-preserving rewired null |
| `crossside_assortativity_excess`, `crossside_regression_residual` | optional | Assortativity is confounded by the left/right mix (ρ +0.89 with left share); the residual is mix-free but loses GT1's trend |

### 4.3 Key ground-truth findings (results in their own right)
- **Cross-side reception penalty exists:** in full data, replies to the other side are voted lower than replies to one's own side in **46 of 53 weeks** (beyond the shuffled null; 0 weeks the other way).
- **Only the vote series is event-responsive (polarization falls in event weeks).** Across 182 structural tests (GT1 variants, cross-side, modularity; weekly and daily), **no structural series reacts to tier-1 events** after a global BH correction (smallest q 0.25; 0.84 without election day). The closest was labelled modularity M2 (−0.91 SD in event weeks, p 0.007), which is not significant after correction.
- **Composition drives the structural series:** GT1, assortativity and modularity move with the weekly left share of active labelled users (+0.63 to +0.92). This matters for RQ I (section 6.4).
- **GT history:** GT#2 went through four designs: a phrase leave-out estimator (biased by very active users), a transfer phrase model (midway), then v3/v4 cross-side reply measures (dictionary, controversy, vote). The event check and sample-stability tests made **vote the primary**.

### 4.4 Event calendar
11 tier-1 event weeks (12 events): Iowa, Scalia's death, Super Tuesday, Indiana, Orlando, RNC/WikiLeaks, DNC, Debate 1, Access Hollywood, Comey letter, Election. There are also 13 tier-2 weeks.

---

## 5. The pipelines

### 5.1 Shared LLM setup
- **Model:** Qwen3.5-9B (hybrid Gated-DeltaNet/attention), served with **vLLM 0.34**. Temperature 0, seed 0. Comments are cut to 1,200 characters, and the server enforces the output format (structured outputs), so every answer parses.
- **Pipeline B: bf16 on the RTX 3090** (Windows PC, WSL2). **Pipeline A: fp8 on the RTX 4080** (Ubuntu PC). The two are **never mixed** (D-M11): the two cards' fp8 kernels disagree on about 8% of stance labels.
- **Speed work (D-T3, D-T4, D-M9):**

  | Engine | Throughput |
  |---|---|
  | Ollama | 2.85 edges/s |
  | llama-server | 5–6 edges/s |
  | vLLM, fp32 Mamba state | 7.3 edges/s |
  | **vLLM, bf16 Mamba state** | **15.65 edges/s** |

  The bf16 state shrinks the cache block to 320 tokens, which lets the 401-token system prompt be prefix-cached (62% hit rate). Accuracy was unchanged.
- **Non-determinism:** even at temperature 0, batching changes about 1% of labels (98.9–99.1% agreement across concurrency levels). This is recorded in every run manifest.

### 5.2 Pipeline A: Chowdhury et al. (2026), text scoring
Three LLM calls per item (prompts in `results/llm/prompt_drafts/PROMPTS_IN_USE.md`):

| Call | On | Output |
|---|---|---|
| **A1** stance + affect | every comment (replies and thread starters) | `stance=democratic/republican/dont_know affect=yes/no/dont_know` |
| **A2** stance second look | comments that A1 put on a side (~30%) | budget-forced thinking (≤ 256 tokens, prefilled "The author of Comment1"), then the stance |
| **A3** agreement | every reply pair | `agreement=yes/no/dont_know` |

- **Wording:** Chowdhury's affect and agreement definitions are used **verbatim**. The stance rules are ours (`docs/stance_rules.md`):
  - Default is **no side**.
  - Support decides.
  - Criticism within a party keeps the author's party (a Sanders fan attacking Clinton is Democratic).
  - Clearly attacking one side counts as the other side.
  - **Mentioning a party is not a stance.**
  - Nine invented examples are included.
- **Final stance** = the A2 answer where it exists, otherwise A1.
- **Scoring** (`src/algorithms/pipeline_a/chowdhury.py`, Chowdhury Table 1):
  - Each reply edge gets a score **0 (constructive dialogue) to 10 (polarizing echo chamber)** from the two authors' stances (same or opposite side), affect (yes if either author is affective) and agreement.
  - Edges with unknown stance, affect or agreement are **not scored, never imputed**.
  - **P_A** = the mean over conversations (thread × week) of the mean edge score. Higher = more polarized.
  - Secondary scores: P_A_extreme (share of conversations > 7) and P_A_simple.
- **Coverage is the weak point:** final stance is "no side" for about **74–75%** of comments, so only **86,488 of 617,567 edges (14%)** can be scored. Per full week that is a median of **1,662 scored edges** (min 376).

### 5.3 Pipeline B: Guo et al. (2026), signed network
- **One LLM call per reply pair** (prompt v2, unchanged since the midway; "Guo v2"): agreement (agree/disagree/neutral), emotional_charge, hostility and personal_attack, with token probabilities.
- **Edge sign (primary arm `llm_cont`):** w = (p_agree − p_disagree) × (1 − p_neutral) per reply. The binary arm `llm_bin` is +1/0/−1. A user-pair weight is the mean over that pair's replies.
- **Graph:** one signed user graph per week. The topology is fixed from all labelled reply pairs, the giant component is fixed once per week, and zero-weight pairs are kept. The 5% graphs are **sparse**: about 4,170 users and 6,980 pairs per week, and about 0.11 cycles per node.
- **Score:** frustration F is minimised heuristically (spectral start + local search). **P_B = 1 − F_obs / mean(F_null)**, where the null shuffles all pair weights over the same topology (20 draws). Higher = closer to two antagonistic camps than chance.
- **Also computed:** Eigensign polarity, unsigned RWC/modularity, and baselines (negative share, n_edges, n_users).

### 5.4 Pipeline C (earlier phase only)
- C1 (hostility/intensity on edges) and C2 (text embedding + ridge head) were built in round 1 of the final push. **Neither beat B**, though both beat A on the old ground truths.
- C was **not re-run** after the restart, so it is not part of the final results.

---

## 6. Label quality (how good are the LLM labels?)

### 6.1 Pipeline B (agreement signs)
- Pilot model-drafted reference labels, 150 reply pairs, single rater:

  | Split | Accuracy | κ |
  |---|---|---|
  | Dev (n=75) | 0.747 | 0.554 |
  | **Held-out (n=75, scored once)** | **0.693** | **0.405** |

- Sign accuracy on held-out non-neutral items:

  | Sign source | Sign accuracy |
  |---|---|
  | llm_bin | **0.718** |
  | llm_cont | 0.732 |
  | VADER | **0.493** (about chance) |

- VADER vs LLM signs on all 617,567 replies: 3-class agreement 43%, **κ 0.105**. Sentiment tone is not agreement.
- 5% label mix: **disagree 54.8%, agree 32.6%, neutral 12.5%**. Emotional charge low/medium/high 43/41/16%; hostility none/mild/strong 61/23/16%; personal attack 7.5%. The 20% mix is nearly identical (54.0 / 33.3 / 12.7%).
- vLLM bf16 vs the old Ollama q4 labels: 85.9% agreement (Ollama is a robustness check only).

### 6.2 Pipeline A (stance, affect, agreement)
- **Why A was rebuilt:** the first faithful-Chowdhury stance run labelled the *party discussed*, not the *side taken*. About 30% of "republican" labels were anti-Trump comments. The run was stopped and its rows discarded.
- **Gold sets:**
  - a hard-case set of 150 (`stance_gold_v2.csv`, including the user's 25 blind labels; the user agreed with the draft on 18 of 25);
  - a random set of 200 with agreement and affect labelled on 140.
- **accuracy against the model-drafted reference (latest quality check):**

  | Field | accuracy against the model-drafted reference | Agreement with the quantisation-check run |
  |---|---|---|
  | Stance, one-shot | ~62–66% | 96% |
  | Affect | ~90–94% | 98% |
  | Agreement (A3) | ~70% | 98% |

  The thinking pass raised stance from **63% to 74%** on a 100-item test. One-shot stance leans Democratic.
- **Validity against user sides** (comments by side-labelled users, A2-complete weeks): final stance agrees **68.0%** with the author's posting-based side. That is no better than always guessing "dem" (**69.4%**); balanced accuracy is 67.2%.
  - A1 alone: 91.8% for dem authors but only 20.6% for rep authors (balanced 56.2%). A2 balances the classes.
  - On items that A2 flipped, A1 was right 53.7% of the time and A2 46.3%.
- **5% label mix:**

  | Labels | Democratic | Republican | No side |
  |---|---|---|---|
  | A1 stance | 25.1% | 3.3% | 71.6% |
  | Final stance (37 weeks with A2 complete) | 15.2% | 9.4% | 75.4% |

  - A2 changed the side on **29.7%** of the sided items it re-checked.
  - Affect yes: 12.2%. A3 agreement: yes 21.3%, no 75.0%, don't know 3.7%.

### 6.3 Quantisation check (fp8 vs 16-bit)
- **Verdict: FAIL on agreement** (A2 stance 83% fp8 = 16-bit vs a 92% noise floor; cross-machine fp8 stance 91.7%).
- **Accuracy against the model-drafted reference labels is unchanged or slightly better in fp8.** fp8 gives *different* labels, not *worse* ones.
- That is why each pipeline stays on one machine, and why "A fp8 on the 4080 vs B bf16 on the 3090" is a stated caveat.

---

## 7. Evaluation design (common to all RQs)

- **Plans frozen before any GT correlation:** RQ III plan (27 Nov 03:35), RQ I/II/IV plan (27 Nov 20:32). The analyst had seen earlier exploratory results, so the analysis is **not blind**, and the report says so.
- **Rule kept throughout:** no setting (prompt, model, threshold) was ever chosen by correlation with a ground truth. Only pilot and model-drafted reference agreement were used.
- **Unit:** 51 full weeks. Spearman correlations on weekly levels are primary; first differences are the robustness check.
- **Inference for autocorrelated series:**
  - **circular-shift p-value:** shift the GT against both series; 51 shifts, so the minimum p is about 0.02;
  - **paired moving-block bootstrap** (block 4, 5,000 resamples) for confidence intervals.
- **Reliability gate first:** split-half by thread (5 seeds), with the Spearman–Brown correction. A score below 0.5 is flagged **UNRELIABLE** everywhere, never dropped.
- **Holm correction** within each pre-registered family.

---

## 8. Results by research question (5% tier, final Pipeline A, frozen GT package 2026-11-28T02:24:07)

### 8.1 Reliability gate (read before any GT result)
| Score | Split-half (Spearman–Brown) | Flag |
|---|---|---|
| **P_A** (final) | **0.874** | reliable |
| P_A_simple | 0.316 | UNRELIABLE |
| **P_B [llm_cont]** | **0.085** | UNRELIABLE |
| **P_B [llm_bin]** | **0.126** | UNRELIABLE |
| P_B with VADER signs, Eigensign, unsigned RWC/modularity (RQ III, 1 seed) | all < 0.4 | UNRELIABLE |

**Reading:** two random halves of a week's threads give P_A values that rank the weeks alike, but P_B values that do not. At 5% density the weekly frustration score is mostly noise. This is the main reason B cannot track anything at the weekly level.

### 8.2 RQ I: Does B beat A?
**Primary test:** Δρ = ρ(P_B[llm_cont], GT) − ρ(P_A, GT), with GT = `gt2_vote_polarization`, levels, 51 weeks, two-sided.

| | ρ(P_B, GT) | ρ(P_A, GT) | **Δρ** | 95% block-bootstrap CI | circular-shift p |
|---|---|---|---|---|---|
| **Primary** | −0.052 | **0.498** | **−0.550** | [−0.930, −0.108] | **0.275** |
| Frozen-plan GT (GT#2 v3 −vote_gap) | | 0.506 | −0.570 | | 0.216 |

**Robustness of Δρ:**
| Variant | ρ_B | ρ_A | Δρ | CI | p |
|---|---|---|---|---|---|
| 53 weeks (partial weeks included) | −0.09 | 0.51 | −0.60 | [−0.91, −0.13] | 0.19 |
| GT at the 20% sample | 0.06 | 0.26 | −0.20 | [−0.53, 0.17] | 0.53 |
| GT at the 5% sample | 0.09 | 0.08 | +0.01 | [−0.36, 0.42] | 0.96 |
| **First differences** | 0.11 | 0.08 | **+0.04** | [−0.29, 0.41] | 0.84 |
| A one-shot only (no thinking pass) | −0.05 | 0.46 | −0.52 | [−0.94, −0.11] | 0.37 |
| B = llm_bin | −0.08 | 0.50 | −0.58 | [−0.89, −0.16] | 0.22 |

**Verdict:** B does **not** beat A. A looks better in levels (the bootstrap CI excludes 0), but the pre-registered circular-shift test does not reject, and the advantage vanishes in first differences and with sample-matched GTs.

**Why A correlates (composition):**
- P_A moves almost one-for-one with the weekly **left share** of labelled users (**ρ −0.89**), and so does the primary GT (−0.63).
- Holding the left share fixed, ρ(P_A, primary GT) falls from **0.50 to −0.18** [−0.46, 0.11].
- So the levels correlation is mostly **shared composition, not measured polarization**.

**Against the structural GTs:** P_A is *negatively* correlated with gt1_excess (−0.63), the GT1 variants (−0.79 / −0.85), assortativity (−0.88) and label-free modularity (−0.83). The signs are aligned (higher = more polarized for all of these), so the negatives are also composition:
- The structural series *rise* with the left share (+0.63 to +0.92) while P_A *falls*.
- Controlling for left share and reply volume, P_A vs gt1_excess goes **−0.63 → −0.03** [−0.37, 0.21], and assortativity −0.88 → −0.26 (CI includes 0).
- **One unresolved exception:** label-free modularity_m1 stays negative (−0.39 [−0.63, −0.13]).
- P_B is near 0 against every structural series, with or without controls.

**The A2 thinking pass** changes little at the weekly level (P_A_final vs P_A_oneshot ρ **0.95**) and changes no conclusion. Interim (A1 only) → final: Δρ −0.536 → −0.570, p 0.33 → 0.22.

### 8.3 RQ II: When does structure help?
| Test (pre-registered, Holm across H2a and H2b) | Result |
|---|---|
| **H2a:** weeks with more *within-side* disagreement (discordance) should hurt B more. OLS of the error gap on discordance, cycles per node, log edges and GT level, with Newey–West SEs | β = −0.53 (SE 0.65), one-sided p 0.21, **Holm p 0.42: not supported**. Side labels cover only ~24% of negative replies. |
| **H2b:** thinning threads (f = 1.0, 0.5, 0.25, 0.10; 3 seeds) should change Δρ | Δρ = −0.55 / −0.51 / −0.54 / −0.47: **flat, A ahead at every density**. Δρ(1.0) − Δρ(0.10) = −0.08 [−0.41, 0.21], **p 0.75** |
| 2- and 4-week windows (descriptive) | A still ahead: Δρ −0.42 (2-week, n 25) and −0.50 (4-week, n 12); ρ_A 0.55 / 0.85, ρ_B 0.12 / 0.34 |
| Gap by GT tertile (descriptive) | B is not better in high-polarization weeks (mean gap +0.18 [0.01, 0.34] in the top tertile; positive = A better) |

**Verdict:** under none of the pre-specified conditions does structure help.
**Earlier context (round 1, Ollama labels + distilled encoder, superseded):** the density ladder up to the **full** (100%) venue also failed H1. Camp recovery rose to 0.615 at full density, so the graph does gain real structure, but its weekly series did not follow the GTs once subreddit composition was controlled.

### 8.4 RQ III: Do better edge signs give better measurement? (Pipeline B only; topology fixed, only signs vary)
**Arms:** llm_bin, llm_cont, VADER (3-class and continuous), unsigned. Sensitivity arms llm_bin_sum and llm_bin_npos; noise arms add 5/10/20/30/50% sign flips.

**Primary test:** Δρ = ρ(P_B[llm_bin], GT) − ρ(P_B[VADER], GT), levels, one-sided (H1: Δρ > 0).

| GT series | ρ llm_bin | ρ VADER | Δρ (levels) | 95% CI | p | Δρ (first diff.) | p |
|---|---|---|---|---|---|---|---|
| **gt2_vote_polarization** | −0.081 | 0.019 | **−0.100** | [−0.51, 0.26] | **0.78** | −0.39 | 0.96 |
| **gt1_excess** | 0.157 | 0.134 | **+0.022** | [−0.30, 0.37] | **0.39** | −0.26 | 0.88 |
| Others (12 series) | | | −0.22 to +0.10 | all CIs include 0 | all ≥ 0.24 | | |

**Supporting results:**
- **E1, sign quality:** LLM signs are clearly better than VADER on the model-drafted reference labels (held-out accuracy 0.69 vs 0.48; κ 0.41 vs 0.11). The accuracy gap is real; the measurement gain is not.
- **E4, noise dose-response:** adding flips makes the P_B series diverge from the clean one (ρ with clean 0.63 at 5% flips, 0.44 at 10%), so the signs *do* shape the score. But ρ with the GT stays near 0 at every noise level (−0.08 to +0.10 on the primary GT). Sign errors move P_B, yet P_B was not tracking the GT to begin with.
- **E5, camp recovery:** partitions recover posting-based sides only barely above chance. Balanced accuracy is 0.517–0.525 against a null of ~0.510 for every arm; the unsigned arm is as good as the signed ones.
- **E6:** VADER and LLM signs barely agree (κ 0.105).
- **Reliability:** every P_B arm is UNRELIABLE (split-half < 0.4).

**Verdict:** H1 is not supported. Better signs do not translate into better weekly polarization measurement in sparse 5% graphs.
**Earlier context (round 1):** an exploratory sign-source ladder was flat (pilot accuracy 48% to 79% across rungs, no rung beat B). An H3 noise curve with 10 seeds passed weakly, with small effects.

### 8.5 RQ IV: Does the network help forecast change?
**Setup:**
- Target: y_t = GT_t − GT_{t−1} (50 differences).
- Features: P_A and/or P_B and their changes at t−1.
- Model: expanding-window OLS with 20 training targets, refit at each step, one-step-ahead; **29 forecasts**.
- Test: Diebold–Mariano with the Harvey–Leybourne–Newbold correction (DM-HLN).

| Model | MAE ×1e5 | MAE / persistence |
|---|---|---|
| persistence | 2.306 | 1.000 |
| AR(1) | 2.315 | 1.004 |
| A-only | 2.335 | 1.012 |
| combined (A + B) | 2.437 | 1.057 |
| B-only | 2.583 | 1.120 |

- **Primary (combined vs A-only):** DM-HLN 0.89, one-sided **p 0.81**. Frozen GT: p 0.80.
- **No model beats persistence.** B-only is significantly *worse* than persistence on MAE (CI [0.03, 0.43]).
- Robustness checks (ridge, initial windows 15/25, s20 GT, llm_bin, A one-shot) all agree: p 0.55–0.90.
- **Verdict: no forecasting value from the network.** This matches the round-1 result and Guo et al.'s own finding of "little evidence that language in one month predicts polarization in the next".

### 8.6 Baselines and side analyses (exploratory)
- **Sentiment baselines** (VADER, RoBERTa sentiment, toxicity; `D:\SNA_gt\sentiment_suite\`, run on 30% of replies for the transformer models):
  - Weekly *levels* of tone are very reliable (split-half 0.90–0.98).
  - Their *cross-side gap* versions are unreliable (about −0.6 to 0.4) and do not track the primary GT (VADER polarization ρ 0.08).
  - Not added to the GT package.
- **Edge-level alignment test (round 1, Ollama labels, confirmatory then):**
  - Cross-camp replies have a lower agreement weight than same-camp replies: Δw −0.092 [−0.106, −0.080], 139k edges.
  - This is the condition structural balance needs, but the effect is **small (~0.16 SD)**.
  - It explains near-chance camp recovery: disagreement is only weakly aligned with the partisan boundary.
- **Earlier RQ1 snapshots (superseded, for the "how the answer evolved" slide):**
  - Midway (5% tier, 22% done, old A = mean hostility): Δρ (B − A) on old GT#2 **+0.44**, CI [0.06, 0.70]. B itself was about 0 and A ran negative.
  - Full 5% on Ollama: +0.65 [0.21, 0.94].
  - Both "B wins" readings came from *A going the wrong way*, not from B tracking anything. With the faithful Chowdhury A and the new GTs, the sign of A flipped and the comparison favours A in levels.

---

### 8.7 RQ V: what moves with week-to-week change? (exploratory, frozen plan, 47 weeks)
Source: `D:\analysis_v3\rq5\REPORT.md`, `PLAIN_ANSWERS.md`.

| Driver of change in the primary GT | beta (95% CI) | circular p | Holm (4 drivers) |
|---|---|---|---|
| change in Democratic share of active side-labelled users | -0.39 (-0.64, -0.13) | 0.02 | 0.08 |
| tier-1 event week | -0.27 (-0.59, +0.05) | 0.04 | 0.12 |
| newcomer share | -0.03 (-0.26, +0.20) | 0.17 | 0.34 |
| bridging share | -0.06 (-0.19, +0.06) | 0.78 | 0.78 |

- No driver survives the pre-stated multiple-test correction. The left-share link is robust to dropping the election week and to all 53 weeks, and is partly mechanical (same side labels).
- Change in P_A moves with none of the four drivers; the difference from the GT is not statistically clear.
- Nothing precedes: no one-week-lagged driver reaches p < 0.05.
- Figures: `D:\analysis_v3\rq5\figures\` (`coef_forest.png`, `drivers_timeseries.png`, `event_study.png`).

### 8.8 Pipeline C rerun (post-freeze, exploratory, 5%)
C = Pipeline A weighted by B's agreement. Source: `D:\analysis_v3\rq124_5pct\results\pipeline_c_e298552ea126\`.
- Reliable (split-half SB 0.79 to 0.84) and nearly identical to A (rho 0.96 to 0.98).
- Primary GT: rho C_soft 0.48 vs A 0.50 (delta -0.02, CI [-0.08, 0.05]). No gain over A; no forecasting gain (one-sided p 0.28 to 0.73 for A+C vs A).

---

## 9. 20% tier results (exploratory, state at about 02:50 Sun)

| Item | State |
|---|---|
| B 20% labels (3090) | Complete, 53/53 weeks |
| A 20% labels (4080) | 9 of 53 weeks at 11:45 (event weeks first); full run about Thu 3 Dec or later |
| RQ III 20% | Complete (29 Nov 08:34): point, split-half, noise, solver, sensitivity |
| 5% vs 20% comparison | Run 5 done 12:05 (9 A weeks, 5 B seeds) |
| Size/luck subsample test | Done, 10 of 10 draws (section 9.5) |

### 9.1 Is 5% enough? (`D:\analysis_v3\tier_compare\` on the 4080, mirrored on D:)
- **Labels:** B's six label shares are equivalent (differences under 1 point). A: 10 of 11 equivalent (one-shot Democratic share inconclusive).
- **Weekly A scores:** equivalent but with a real small gap. With 9 event weeks, primary P_A is 0.144 lower at 20% (90% CI -0.265 to -0.032; margin 0.284): equivalent at the pre-set margin, not equivalent at the strict half margin. The verdict changed between earlier runs (6, 7, 8 weeks), so do not call it settled.
- **B:** split-half reliability 0.085 at 5% vs **0.18 at 20% (all 5 seeds; UNRELIABLE)**; earlier 0.39 (1 seed), 0.28 and 0.34 are superseded. 5% and 20% weekly P_B are uncorrelated (rho -0.003). The pre-set rule still says 5% is not canonical for B, but now only because the levels are not shown equivalent (+0.004, CI -0.007 to +0.016); the reliability gain (about 0.09) is under the 0.20 threshold and about what less sampling noise alone would give. P_B is unreliable at both sizes.

### 9.2 RQ I and II with B at 20% (A at 5%, 51 weeks)
| | B 5% | B 20% |
|---|---|---|
| rho(B, primary GT) | -0.05 | +0.32 |
| delta rho B - A [95% CI] | -0.55 [-0.93, -0.11] | -0.18 [-0.51, +0.14] |
| circular-shift p | 0.275 | 0.569 |
| RQ II H2a p (one-sided) | 0.21 | 0.92 |
| RQ IV DM p (A+B vs A) | 0.81 | 0.96 |

H2b at 20% (thinning sweep, scored 29 Nov about 08:00): the B20 minus A5 gap goes from -0.18 (all threads) to -0.41 (10% of threads); statistic +0.23 [-0.16, 0.50], one-sided p 0.136. Direction as hypothesised, **not significant**. Exploratory; unconverged solver (section 11).

### 9.3 RQ III at 20% (point results; `D:\analysis_v3\rq3_20pct\results_gt_pkg_e298552ea126_point_only\`)
| GT | rho llm_bin | rho VADER | delta (levels) [95% CI] | p | delta (first diff.) | p |
|---|---|---|---|---|---|---|
| gt2_vote_polarization | 0.298 | -0.118 | **+0.416** [+0.02, +0.70] | **0.020** | +0.170 | 0.18 |
| gt1_excess | -0.116 | 0.159 | -0.275 [-0.62, +0.17] | 0.94 | +0.019 | 0.44 |

Read with care: exploratory, one positive result among 14 series with no multiple-test correction, absent in first differences, and the sign flips on other series. Do not present it as H1 confirmed.

**RQ III 20% chain complete (29 Nov 08:34):** the headline is unchanged. The positive correlation on the primary GT is fragile: adding 5% random sign flips takes rho(llm_bin) from 0.298 to -0.012. Details: `results_gt_pkg_e298552ea126\` (noise curve, robustness variants).

**Reliability at 20% (RQ III, split-half, Spearman-Brown):** P_B llm_bin 0.10, VADER 0.09 (both UNRELIABLE; the 5% RQ III values were 0.30 and -0.16). The negative-reply share is reliable (0.71 / 0.88).

### 9.4 RQ IV with B at 20% (separate run, A at 5%; `D:\analysis_v3\rq4_20pct\`)
| Comparison (29 one-step forecasts) | Result |
|---|---|
| A5 + B20 vs A5 only | worse: MAE 2.64 vs 2.34 (x1e-5), DM-HLN 1.77, one-sided p 0.956, Holm p 1.00 |
| B20 only vs persistence | worse: MAE ratio 1.17 [1.03, 1.39] |
| B20 only vs B5 only | no better (ratio 1.12; p 0.69) |
| Any model vs persistence | none beats it |
Same picture for gt1_excess and in 5 robustness variants. The 5% result reproduces exactly. The run used reliability 0.28 (2 seeds); the final 5-seed value is 0.18. A at 20% not tested.

### 9.5 Is the RQ III difference sample size or draw luck? (`D:\analysis_v3\rq3_sub\FIRST_SUMMARY.md`; 10 of 10 draws)
Random 5%-sized subsamples of the 20% threads; delta = rho(llm_bin) - rho(VADER), levels.
| GT | median delta | min to max | share > 0 | real 5% | real 20% |
|---|---|---|---|---|---|
| gt2_vote_polarization | +0.119 | -0.037 to +0.244 | 0.90 | -0.100 | +0.416 |
| gt1_excess | -0.193 | -0.478 to +0.173 | 0.20 | +0.022 | -0.275 |
On the primary GT every subsample lies below the real 20% value and above the real 5% value; in first differences the median is about 0 (-0.07). So size may account for part of the difference, but this does not establish it: the draws share threads, and the scores are unreliable.

### 9.6 RQ IV monthly (descriptive only; added after the 05:00 cutoff; `D:/analysis_v3/rq4_monthly/`)
Calendar-month averages of the weekly scores (not a monthly network score), 12 months, no forecast test. No monthly rank correlation of P_A (5%) or P_B (20%) with the change in ground truth reaches the pre-set |rho| 0.63 (primary GT: all |rho| <= 0.25; gt1_excess: largest 0.53). Reliability of monthly scores unchecked. Figure in that folder.

### 9.7 The paper's own network score (correction toward Guo et al.; post hoc, exploratory)
- Paper P_w (better search) was chosen over our P_B for later runs. Post hoc, informed by ground-truth results; **both are unreliable** (split-half: 5% 0.16 vs 0.09; 20% 0.39 vs 0.18; bar 0.5). Show both.
- rho with primary GT (51 weeks): 5% P_w -0.02, P_B -0.05; 20% P_w 0.40, P_B 0.32; A (5%) 0.50.
- RQ I at 20% (P_w minus A at 5%): levels -0.10 [-0.38, 0.17] p 0.61; first differences -0.34 [-0.81, 0.14] p 0.08. Network does not beat text scoring.
- RQ IV at 20%: no forecasting gain (P_w p 0.90, P_B 0.96). RQ II H2a: not supported (P_w p 0.48, P_B 0.72).
- Caveats: at 20% P_w depends more on graph size (|rho| with log edges 0.47 vs 0.17) and is negative against several other GTs (gt1_excess -0.46, modularity_m1 -0.57, assortativity -0.48).
- P_w results on data scored after the choice are exploratory.

---

## 10. Engineering and process (the "how" slides)

### 10.1 Scale and infrastructure
- **Labels produced for the final milestone:**
  - B 5%: 617,040 pairs.
  - B 20%: about 2.73M pairs.
  - A 5%: 691,353 A1 + 617,040 A3 + 196,427 A2 thinking calls.
  - A 20%: in progress (about 4.9M calls left).
- **Two GPUs, two machines:** RTX 3090 (Windows + WSL2, bf16, about 15 calls/s for B) and RTX 4080 (Ubuntu over SSH, fp8, about 2.9 calls/s for A2 thinking and about 9 calls/s for A1).
- **Robustness tooling:**
  - per-week completion markers;
  - watchers that relaunch on crash and restart the server when its health check fails;
  - STOP files and graceful Ctrl-C;
  - one SQLite writer thread with batched commits;
  - cache keys by model and quantisation;
  - run manifests with weight hashes;
  - hourly quality checks against model-drafted reference labels ("canaries").
- **Incidents handled:**
  - Two GPU crashes on the 4080 (Xid 79, card fell off the PCIe bus). Fixed with a 250 W power cap, locked clocks and persistence mode; no errors since.
  - A >4096-token "zalgo" comment crashed A three times; such items are now recorded as `too_long`.
  - A stale vLLM process held 64 stalled requests after a restart.
  - Disk-space guards (C: below 7% free) moved the GT jobs to D:.

### 10.2 Research hygiene
- Pre-registration tag `prereg-final-v1`. Frozen plans with sha256-pinned configs. A decision log (`docs/llm_decisions.md`, D-M9…D-M11; older D-* entries in the archive). Deviation logs (D1…D19).
- Ground-truth package with a loader that refuses a file whose hash does not match; 314 validation checks.
- "Prior exposure" statements in every report (not blind).
- Confirmatory and exploratory results are always kept separate.

### 10.3 Still open
- A 20% labelling; full-data B labelling of 3 weeks (density check). Daily RQ IV is not done.
- The unexplained negative of label-free modularity M1 vs P_A after controls.
- Small, single-rater model-drafted reference sets (150 B pairs; 100 to 200 A comments).
- Nothing since commit `0f1bdb1` is committed.

---

## 11. Caveats that must appear on the results slides

00. **Pipeline B's score differs from the cited paper (found 29 Nov, late morning).** Guo et al. normalise frustration by cycle capacity (P_w = 1 - F_w / C_w; C_w = total weight minus the maximum spanning forest). This project uses 1 - F_obs / mean F_null (sign-shuffled copies). The paper's score has been computed as a correction toward the paper (section 9.7), reported beside the pre-registered one. Other differences: general LLM (not fine-tuned), weekly (not monthly) windows.
0. **Frustration solver not converged (found 29 Nov, about 06:00; affects every Pipeline B score).** Longer searches find about 5% less frustration on 5% graphs (still falling at 80k sweeps). On 6 test weeks P_B at 5% moved little (mean +0.009, max 0.02; weekly sd 0.031) because observed and null fall together; whether the 51-week ranking changes is **unclear**. 20% graphs are more exposed but untested; on the full-data election week the effect was large (P_B +0.012 to about +0.09), so the full-data density curve is not usable. No score has been replaced. Treat B results as preliminary. Details: `D:/analysis_v3/rq124_5pct/results/solvercheck/` and `jumpcheck/`.
1. **Different hardware and precision:** Pipeline A ran in fp8 on the 4080 and Pipeline B in bf16 on the 3090. The fp8 vs 16-bit agreement check failed, although accuracy on the model-drafted reference labels was unchanged.
2. **A's stance is weak:** about 75% of comments get no side, and stance agrees with user sides no better than the majority baseline. Only about 14% of edges are scored.
3. **Shared construct:** A's stance and the ground truths both relate to user sides. A correlation is partly composition, not independent validation.
4. **n = 51 autocorrelated weeks:** the minimum circular-shift p is about 0.02. Block-bootstrap CIs can look tighter than the circular-shift test when both series trend.
5. **P_B is unreliable at 5%** (split-half ≈ 0.1). A near-zero correlation for B is bounded by noise, so it is not evidence that structure is irrelevant at higher density.
6. **The GT was frozen on 29 Nov, after the first results were scored** (the package itself is unchanged since 28 Nov 02:24). The vote GT may partly reflect audience and attention: call it *cross-side reception*, not hostility.
7. **Not blind:** earlier exploratory results had been seen before the plans were frozen.
8. **Single-rater model-drafted reference labels**, small sets; the B held-out set has only 4 neutral items.
9. **Window GT for 2- and 4-week windows** is an approximation (reply-weighted mean of weekly GT).
10. **Earlier-phase numbers** (midway, density ladder, encoder, Pipeline C, alignment) used Ollama q4 labels and older GTs. Label them as such.

---

## 12. Suggested presentation storyline (about 18–22 slides)

1. **Title:** *Is the Network Worth Building?* Team and roles.
2. **Motivation:** two families of polarization measurement (content vs structure). LLMs can now sign edges at scale. Is the extra structure worth the cost?
3. **Research questions I–IV** (confirmatory at 5%) and RQ V (exploratory).
4. **Data:** Politosphere 2016, shared venue, 53 weeks / 51 full, thread sampling tiers, cleaning. Numbers: 617,568 edges at 5%, 2.74M at 20%, 100,108 side-labelled users.
5. **Ground truths:** user sides from supporter-sub posting with leave-venue-out; excess over a shuffled null; primary = cross-side vote reception (event-responsive), structure = thread segregation. Figure: GT weekly series with event markers (`D:\SNA_gt\gt2_v4\gap_vote.png`, `D:\SNA_gt\crossside_v2\weekly_series.png`).
6. **GT validation:** the vote series reacts to tier-1 events (the cross-side penalty weakens; q 0.0045); no structural series reacts (182 tests); composition caveat.
7. **Pipeline A** (Chowdhury): A1/A2/A3 calls, Table 1 scoring 0–10, our stance rules. Show the "mentioning a party is not a stance" failure and fix.
8. **Pipeline B** (Guo): edge signs → weekly signed graph → normalised frustration vs null. Diagram.
9. **Engineering at scale:** Ollama → vLLM (2.85 → 15.65 edges/s), two GPUs, fp8 check, millions of labels, crash handling.
10. **Label quality:** B held-out 69% (VADER 48%); A stance 62% → 74% with thinking; 75% no side; stance vs user side 68% vs majority 69%.
11. **Evaluation design:** frozen plans, 51 weeks, Spearman, circular shift + block bootstrap, reliability gate.
12. **Reliability:** P_A 0.87 vs P_B 0.09–0.13. The key slide.
13. **RQ I result:** ρ_A 0.50 vs ρ_B −0.05; Δρ −0.55, CI [−0.93, −0.11], p 0.28. Figure `rq124_5pct/figures/final_gt_e298552ea126/series_rank.png`.
14. **RQ I explained:** composition (left share ρ −0.89 with P_A); the partial correlation drops to −0.18; first differences ≈ 0.
15. **RQ II:** discordance and sparsity sweep flat; windows. Figures `rq2_sweep.png`, `rq2_gap_scatter.png`.
16. **RQ III:** LLM signs more accurate than VADER, yet no measurement gain; noise curve. Figure `rq3_5pct/figures/E4_noise_gt_free.png`.
17. **RQ IV:** no model beats persistence; DM p 0.81.
18. **What changes with more data (exploratory):** 5% vs 20% (section 9), and RQ V drivers (8.7).
19. **How the answer evolved:** midway "B ahead" (A ran wrong-way) → final "A ahead in levels, but composition". Lesson about baselines and confounds.
20. **Limitations** (section 11).
21. **Conclusion:** *in this setting the signed network did not add value over direct LLM scoring*, because of sparse unreliable graphs, weak partisan alignment of disagreement and composition confounds. When might it help? Denser graphs, longer windows, venues where disagreement aligns with camps.
22. **Future work:** finish A 20%; full 20% replication of RQ I–IV; human-labelled stance; a second year or platform; better-aligned venues.

**Colour convention used so far:** Pipeline A = orange, Pipeline B = blue, ground truths = neutral ink.

---

## 13. Source files (for checking any number)

| Topic | File |
|---|---|
| RQ I/II/IV plan, report, plain answers, CSVs | `D:\analysis_v3\rq124_5pct\PLAN_FROZEN_RQ124.md`, `REPORT.md`, `results\PLAIN_ANSWERS.md`, `results\final_gt_e298552ea126\*.csv`, `figures\final_gt_e298552ea126\` |
| RQ III plan, report, GT headline | `D:\analysis_v3\rq3_5pct\PLAN_FROZEN.md`, `REPORT.md`, `results_gt_pkg_e298552ea126\HEADLINE.md`, `NOTES_FOR_USER.md`, `figures\` |
| RQ III 20% (exploratory) | `D:\analysis_v3\rq3_20pct\LOG.md` |
| 5% vs 20% comparison | `D:\analysis_v3\rq124_5pct\results\compare_5v20\NOTES_SECTION.md` |
| Label statistics, stance validity | `D:\analysis_v3\discovery_20261127.md` |
| Ground-truth package | `D:\SNA_gt\final\GROUND_TRUTHS.md`, `validation_report.md`, `ground_truth_final_weekly.csv` |
| GT component reports | `D:\SNA_gt\gt2_v4\REPORT.md`, `crossside_v2\REPORT.md`, `modularity\RESULTS.md`, `gt1_review\REPORT.md`, `sentiment_suite\` ; repo `results/gt2_v3/REPORT.md`, `results/event_check/REPORT.md`, `results/gt1_review/GT1_EXPLAINED.md` |
| Prompts, stance rules | `results/llm/prompt_drafts/PROMPTS_IN_USE.md`, `docs/stance_rules.md` |
| Engine and machine decisions | `docs/llm_decisions.md` (D-M9, D-M10, D-M11); older entries `archive/docs/llm_decisions.md` |
| 20% and exploratory results | `D:\analysis_v3\tier_compare\REPORT.md`, `rq124_5pct\results\compare_5v20\`, `rq3_sub\SIZE_TEST.md`, `rq5\` |
| Quantisation check | `results/quant_check/REPORT_3090.md`, `REPORT_4080.md` |
| Labelling run state | `docs/handoff_labelling.md`, `results/labelling_v3/` |
| Round-1 final-push results (superseded) | `archive/docs/final_push/STATUS.md`, `CLAIMS.md`, `archive/docs/reports/final_phase1_interim.md`, `final_density_ladder.md` |
| Midway materials | `archive/presentation_context/` (00_START_HERE, findings report, numbers registry, Q&A) |
| Proposal and reference papers | `archive/docs/proposal.pdf`; `2601.00927v1.pdf` (Chowdhury et al. 2026, LLM + heuristic rules); `2605.12814v2.pdf` (Guo et al. 2026, signed-network frustration measures) |

---

## 14. Glossary

- **Excess:** observed value minus the mean of the same statistic with side labels shuffled among users; 0 = chance.
- **Cross-side reception (vote GT):** how much lower replies to the other camp are voted, relative to same-camp replies, beyond chance.
- **Duncan dissimilarity (GT1):** how unevenly the two camps spread over threads; 0 = same mix everywhere, 1 = never in the same thread.
- **Frustration:** in a signed graph split into two groups, the weight of edges that violate balance (negative edges inside a group, positive edges across groups). Low frustration relative to a null = two antagonistic camps.
- **P_B = 1 − F_obs / mean F_null:** normalised frustration; higher = more polarized than sign-shuffled chance.
- **Chowdhury Table 1 score:** a 0–10 rule score per exchange from stance alignment, affect and agreement; P_A is its weekly conversation mean.
- **Spearman–Brown split-half reliability:** correlation of a score computed on two random halves of the week's threads, corrected to full length; below 0.5 = unreliable.
- **Circular-shift test:** a permutation test that keeps autocorrelation by rotating one series in time.
- **DM-HLN:** the Diebold–Mariano forecast-comparison test with the small-sample correction of Harvey, Leybourne and Newbold.
- **Tier-1/tier-2 events:** major campaign events (debates, conventions, election, Comey letter …) used to check event responsiveness.
