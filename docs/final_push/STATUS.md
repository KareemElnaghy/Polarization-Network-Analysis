# Status, final push (rewritten 2026-11-18)

Folder: `docs/final_push/` (spec text that says `final_push/` is the same folder). Branch `llm_implementation`, 7 commits ahead of origin (not pushed; see Needs a human). Agent models used: Sonnet 5.5 for Phase 0/1 compute and this rewrite; Opus 5.5 standing in for Fable on gates and checkpoints (CP1, G-ENC, CP2); no Fable usage.

**One-line state.** Phases 0, 1 and 2 are done. H1 (the density ladder) fails as pre-registered, and the reading is "confounded by subreddit composition", not "no effect". Phase 3 (2017 replication) is undecided. Phase 4 (write-up) is not started. Claim rung 2 by the CLAIMS.md table.

## Now running
Nothing. No background jobs, no queued scripts.

## Done

### Phase 0: safety and freeze
| Task | Result | File |
|---|---|---|
| P0.1 backup | `extractions.sqlite` sha256 `79f327ab17f0f274fd3cab658e14f3f7d6d225fb17c1d36d965660d0474e7ab8`, 617,041 rows; copy hashes match. Pilot folder copied, per-file hashes identical. **Same disk as the source, not off-machine.** | `C:\Users\admin\SNA_backups\20261111\` |
| P0.2 commit | Full-5% results, interim results, `watch_5pct.py`, INDEX rows, handbook committed. | commit `f56e579` (now `d16b880`, see SHA note) |
| P0.3 pre-register | D-E5 and D-E6 in `docs/llm_decisions.md`; proposal at `docs/proposal.pdf`. | tag `prereg-final-v1` (on origin) |
| P0.4 ops scripts | `ops/UBU/setup.sh`, `ops/MAC/setup.sh` (syntax-checked only, never run). | `ops/` |

SHA note (2026-11-11): local commits were rewritten before the first push (author set to KareemElnaghy). Old `f56e579` is now `d16b880`; old `533eb2d` (tag `prereg-final-v1`) is now `ec83d8c`. `docs/llm_decisions.md` D-E5/D-E6 still print the old SHA; it is frozen text and this note is the mapping.

### Phase 1: close RQ1 on the 5% LLM sample (all LLM-based; report `docs/reports/final_phase1_interim.md`, CP1 done 2026-11-13)
| Task | Headline result | File |
|---|---|---|
| P1.1 spec completion | Holm: 0 of 4 family-A tests significant (min adj p 0.226). `share_politics` alone has rho -0.72 (GT#1) / -0.76 (GT#2), larger than rho_A or rho_B; partial rho_A(GT#2 given share) +0.07. 06-27 split: before, all CIs include 0; after, rho_B(GT#2) +0.42 [0.06, 0.70], rho_A(GT#1) -0.47 [-0.75, -0.09] (exploratory). | `results/llm/final/rq1_spec_completion/` |
| P1.2 noise ceilings (H-NC) | Split-half reliability P_A 0.56 [0.44, 0.69]; P_B -0.08 [-0.46, 0.25], so rel_B < 0.3: observed rho_B is bounded by noise. | `results/llm/final/noise_ceiling/` |
| P1.3 alignment (H-AL, confirmatory) | **Passes.** Delta-w (cross - same) -0.092 [-0.106, -0.080], 139,015 labelled-both edges, 6,312 threads; small effect (about 0.16 SD). LLM signs more aligned than VADER (-0.154 binary, -0.057 VADER). | `results/llm/final/alignment/` |
| P1.4 why A is negative (H-AN, confirmatory) | **Partially supported.** (i) rho(s_t, GT#1) -0.66, Holm p 0.13 (not significant); (ii) \|rho_A\| - \|partial\| +0.27 [+0.04, +0.43], Holm p 0.03. Edge-type mix explains 3% of P_A variance. A's negative sign is mostly venue composition. | `results/llm/final/a_negative/` (second run folder is canonical) |
| P1.5 / G1.7 Pipeline C | C1 and C2 do not beat B (C1 GT#1 delta +0.10 [-0.08, +0.31], Holm p 0.55; C2 GT#2 +0.20 [-0.21, +0.47]); both beat A (Holm p <= 0.003; composition caveat applies). C2 head OOF R2 0.29, pilot acc 74.6% vs LLM 73.2%. | `results/llm/final/pipeline_c/`, `data/llm/c2/c2_quality.json` |
| P1.6 RQ3 sign quality | Ladder of sign sources (exploratory) is flat: no rung beats B (all Holm p = 1.0) although pilot accuracy runs 48% (VADER) to 79% (continuous LLM). **H3 noise curve passes** (10 seeds): camp recovery 0.518 -> 0.511 and rho_B(GT#2) 0.177 -> 0.059, strictly decreasing, small effects. | `results/llm/final/rq3/`, `rq3_rq2_jobs/` |
| P1.7 RQ2 conditions (exploratory) | Rolling 4-week windows rho_B +0.09 [-0.33, 0.50] (GT#1), +0.17 [-0.24, 0.50] (GT#2). 2-week windows rho_B(GT#2) +0.40 [+0.15, +0.62], perm p 0.10 (strongest B association in Phase 1, not significant). Thinning to 25% / 50% of threads: no density gain. | `results/llm/final/rq2/`, `rq3_rq2_jobs/` |
| P1.8 RQ4 forecasting | No model beats persistence (30 one-step forecasts). MAE GT#1: persistence 0.0170, A 0.0176, B 0.0173; A significantly worse than persistence on GT#2 (DM p 0.036). | `results/llm/final/rq4/` |
| CP1 verdict | Noise explanation favoured; signs disfavoured; mechanism rejected in its strong form (alignment exists but is small). Venue composition explains A's negative association. Rung 2. | `docs/reports/final_phase1_interim.md` |

### Encoder and gate G-ENC (Opus standing in for Fable)
- G1.1 distillation export: 616,891 rows (train 567,585 / val 26,416 / test 22,890; 53 weeks). `data/llm/distill/distill_v1.parquet` (git-ignored; `scripts/final/export_distill.py`).
- E1 deberta-v3-base val 0.763 / Guo 0.796; E2 ModernBERT-base 0.767 / 0.803; **E3 deberta-v3-large val 0.793 / Guo 0.844 (selected on val only)**. transformers 4.48.3.
- **G-ENC FAILED on E3**: check 1 edge-level agreement 0.797 < 0.85; check 5 throughput 196.5 < 200 (measured under CPU contention). Passed: Guo Spearman 0.841, pilot 3-class 0.78 (LLM 0.72), weekly P_A Spearman 0.995. `results/llm/final/encoder/gate.json`.
- **D-E6a (2026-11-13): declared deviation.** E3 frozen (sha256 `42829001895a2c2e325edf9751355e206cfff862c2c1f42e2d716c70d9df622f`, `data/llm/encoder/E3/best.pt`) and used anyway because the 3.5-day LLM fallback does not fit. Every encoder result is labelled "deviation: encoder failed G-ENC check 1 (D-E6a)".

### Phase 2: density ladder (encoder-based; report `docs/reports/final_density_ladder.md`, CP2 done and reframed 2026-11-18)
| Task | Headline result | File |
|---|---|---|
| P2.1 / P2.2 full-venue encoding | 53 weeks encoded with E3 (4.6M new pairs in the rest pass, 20 h wall; 0 failures); tiers 1% / 5% / 20% are independent samples. | `data/llm/encoder_outputs.sqlite` (git-ignored) |
| P2.3 ladder at 1 / 5 / 20 / 100% | A, B, B_bin, C1 on all 53 weeks. Mean degree of B's giant component 2.8 / 3.3 / 5.0 / 10.9. A coverage guard (commit `fffaf3c`) skips weeks under 99% encoder coverage. | `runs/final_ladder/d*/`, `scripts/final/density_ladder.py` |
| P2.4 H1 tests (confirmatory, 53 weeks) | **H1a fails**: rho_B GT#1 0.00 / +0.10 / -0.28 / -0.56, GT#2 +0.18 / +0.21 / -0.36 / -0.62 (rises 1% to 5%, then falls; Spearman -0.8). **H1b fails**: rho_B(100%) -0.56 / -0.62, Holm p 0.26 / 0.26. **H1c fails**: B - A (GT#2) -0.27 [-0.79, +0.03]. The 27-odd-week fallback gives the same verdict. | `results/llm/final/ladder/h1_tests.json`, `levels.csv`, `odd_weeks/` |
| Camps and balance | Camp recovery 0.615 at 100% (0.52-0.55 below); 51 of 53 weeks above the permutation null (B); P_B 0.19 at 100%. The graph gets real structure, but its weekly series does not follow the truths. | `coverage_degree_camps.csv` |
| Composition reading (exploratory) | Partial rho given `share_politics` at 100%: B -0.19 [-0.56, -0.05] (GT#1), -0.26 [-0.63, 0.00] (GT#2), against raw -0.56 / -0.62. P_B correlates +0.64 with the share at 100% (-0.15 at 5%). Reading: the density trend is largely a composition confound; no clear structural signal once controlled. The share is also collinear with time (+0.84 with week number). | `levels.csv`, `fig_ladder_partial_share_politics.png` |
| P2.5 anchor (encoder vs LLM at 5%, 53 weeks) | A 0.995, B 0.64, B_bin 0.56, C1 0.63 (B 0.37 on the odd weeks). Every B and C1 result inherits this uncertainty. | `anchor_5pct_encoder_vs_llm.csv` |
| Heuristic spread at full density (exploratory, run 2026-11-18, 32 min) | 11 seeds x 53 weeks, seed 0 reproduces the logged F_obs exactly. F_obs sd 0.29% (median 0.08%, worst 1.4%); P_B seed sd 0.0025 vs between-week sd 0.055; weekly series agree at Spearman >= 0.994; rho_B(100%) over seeds -0.548 to -0.571 (GT#1), -0.606 to -0.624 (GT#2). **Stable across seeds; global optimality still unverified** (common spectral start, null side not varied). | `results/llm/final/ladder/heuristic_spread/`, `scripts/final/heuristic_spread.py`, `heuristic_spread_stats.py` |
| Figure (A8.7) | Ladder with 95% block-bootstrap CIs, two panels, 5% LLM points as hollow markers; plus a composition-controlled variant. | `results/llm/final/ladder/fig_ladder.png` (and `_partial_share_politics`), `scripts/final/ladder_figure.py` |
| CP2 | `docs/reports/final_density_ladder.md`: verdict reframed as confounded-not-null; the anchor and G-ENC caveats are in a flagged Limitations paragraph; heuristic spread folded in. | commits `b6242be`, `4c110fd`, and this session's commit |

### Housekeeping
- Tests: `.venv/Scripts/python.exe -m pytest -q --ignore=tests/test_real_modules.py` gives 120 passed, 1 failed (known Windows `termios` failure in `test_label_tool_resume_back_skip`). **`tests/test_real_modules.py` no longer collects** (ImportError: `direction_of_change_agreement`): commit `a66c446` (P1.1) replaced `src/algorithms/eval/metrics.py` and dropped the old `spearman`, `pearson`, `mae`, `direction_of_change_agreement`. Not fixed; either restore those functions or retire that test file.
- Provenance gap: `density_ladder.py`, `ladder_stats.py` and `heuristic_spread.py` write their own output folders but do not write a `runs/llm/<timestamp>_<name>/manifest.json` or an INDEX row (PROMPT.md rule 6).
- Uncommitted from before this session and not mine: `results/llm/INDEX.md`, `results/llm/index.csv`, a tracked `.pyc`.

## Needs a human
(Stated, not decided.)
- [ ] **Deadline.** `docs/final_push/PROJECT_FACTS.md` records "Monday 2026-11-16" (stated 2026-11-14) and everything else in that file is still `TODO` (presentation date, hard stop for new experiments, UBU/MAC specs). The machine date is now 2026-11-18. What is the current deadline and hard stop? The Phase 3 / Phase 4 plan depends on it.
- [ ] **Push to origin.** Not done. Local `llm_implementation` is 7 commits ahead of `origin/llm_implementation`. The tag `prereg-final-v1` is already on origin. UBU/MAC setup scripts clone from origin, so they need the push first.
- [ ] **Second off-disk backup of `extractions.sqlite`.** The only copy is on the same disk as the original (`C:\Users\admin\SNA_backups\20261111\`). Needs an external SSD or UBU.
- [ ] **Phase 3 (2017 replication, then 2015): run or skip.** The gate says at least 6 days left before the hard stop. It cannot rescue H1 as pre-registered; it could check whether the composition-controlled picture replicates.
- [ ] **CP2 claim wording.** By the CLAIMS.md table the rung is 2, but its sentence ("never worse than direct scoring ... neither measure demonstrably tracks") does not fit: B is not better than A at 100% and the raw association is not null. `CLAIMS.md` is unedited. Choose the paper wording; the report proposes "confounded by composition".
- [ ] (UBU) after push: `bash ops/UBU/setup.sh`. (MAC) after push: `bash ops/MAC/setup.sh`.

## Blocked
Nothing in-lane. Phase 3 is waiting on the decision above.

## Gates
- `prereg-final-v1`: done (tag on origin).
- G-ENC: **failed**; Phase 2 ran under D-E6a (declared deviation).
- Phase 3 gate: not evaluated (needs the deadline and the run/skip decision).

## Next
1. Phase 4 write-up, pending the answer on Phase 3: P4.1 `docs/reports/final_results.md` (every confirmatory verdict, exploratory separate); P4.2 figures; P4.3 handbook sections 21+; P4.4 `docs/final_push/paper_sections.md` using CLAIMS.md wording (with the rung decision above); P4.5 `docs/final_push/slide_numbers.md`. Not started.
2. If Phase 3 is chosen: P3.0 feasibility check (can the data jobs run for 2017 by config only; dry-run `parse_comments` on 2017-01), then P3.1 with everything frozen.
3. Optional clean-ups: restore or retire `tests/test_real_modules.py`; add provenance rows for the Phase 2 runs.
