# Slide notes: read this before saying or writing anything about the slides

Any chat asked about slides, results or claims: read this file, then `docs/final_milestone_summary.md`. Newest facts win. Add a line when you find a detail a slide must carry. Last update: Sun 2026-11-29 ~11:00.

## Must be said
- **Pipeline B's score is not the paper's score.** Guo et al.: P_w = 1 - F_w / C_w (C_w = total weight minus maximum spanning forest). Ours: 1 - F_obs / mean F_null (shuffled signs). The paper's score is being computed; report it beside the pre-registered one, as a correction toward the paper, never as a replacement picked because it looks better.
- **The frustration search was not converged** (found 29 Nov). All B scores so far are preliminary. The full-data density curve is not usable. The pre-registered search is 5-12% off; a hotter schedule (80k sweeps, best of 3) is within about 1% and is used for the paper-score check.
- Other differences from Guo: general LLM (about 69-72% sign accuracy on model-drafted reference labels) vs their fine-tuned model (84.5%); weekly vs monthly windows.
- B is unreliable: split-half 0.085 (5%), 0.18 (20%), bar 0.5. A is reliable (0.87).
- Pipeline A runs in fp8 on the 4080, B in 16-bit on the 3090.
- A's apparent advantage over B is mostly shared left/right composition and vanishes in first differences.
- 20% results, RQ V, Pipeline C and anything run after 28 Nov are exploratory.
- Ground truth: frozen on 29 Nov, after the first results were scored (table unchanged since 28 Nov 02:24). Not blind. model-drafted reference sets are small, single rater.

- Which B score continues onto the larger runs (paper's or ours) was chosen **after seeing ground-truth results** (user decision, for time). Show both wherever both exist, say how the choice was made, and call the chosen score's ground-truth results exploratory.

- First paper-score results at 5% (11:36): conclusions unchanged. rho with primary GT: P_w -0.02, ours -0.05, A +0.50; RQ I delta P_w - A = -0.52 [-0.87, -0.07], p 0.12; RQ IV no gain with any score. Longer-search re-score of our score: RQ I delta -0.55 -> -0.42 (p 0.43), unchanged conclusion, week order old vs new rho 0.81. Reliability at 5% (12:09): paper P_w 0.16 (better search; -0.02 old search), paper count P_c -0.34, ours 0.09; all below 0.5, so every B score is unreliable at 5%.

## Paper score result (decided 13:13; files `D:/analysis_v3/rq124_5pct/results/paperscore/`)
- Paper P_w (better search) was chosen over our P_B for later runs. Post hoc, informed by ground-truth results; **both are unreliable** (split-half: 5% 0.16 vs 0.09; 20% 0.39 vs 0.18; bar 0.5). Show both.
- rho with primary GT (51 weeks): 5% P_w -0.02, P_B -0.05; 20% P_w 0.40, P_B 0.32; A (5%) 0.50.
- RQ I at 20% (P_w minus A at 5%): levels -0.10 [-0.38, 0.17] p 0.61; first differences -0.34 [-0.81, 0.14] p 0.08. Network does not beat text scoring.
- RQ IV at 20%: no forecasting gain (P_w p 0.90, P_B 0.96). RQ II H2a: not supported (P_w p 0.48, P_B 0.72).
- Caveats: at 20% P_w depends more on graph size (|rho| with log edges 0.47 vs 0.17) and is negative against several other GTs (gt1_excess -0.46, modularity_m1 -0.57, assortativity -0.48).
- P_w results on data scored after the choice are exploratory.

- Any "best available" series (full or 20% B where done, 20% A where done, else lower tiers) mixes sampling densities across weeks: exploratory, post hoc, and graph-size effects must be reported with it.

## Full weeks and mixed series (13:42; exploratory, post hoc; `D:/analysis_v3/rq124_5pct/results/compare_5v20/mixed/`)
- Mixed "best available" series (B full where complete else 20%; A 20% where done else 5%), RQ I primary: P_B 0.17 vs A 0.51, diff -0.34 [-0.68, -0.03], circular p 0.16. RQ IV: combined never beats A-only. RQ II H2a not supported. No full-data P_w yet.
- P_B full weeks jump (about -0.008 at 20% to 0.09-0.11), so the mixed series moves with density, not only with the week (rho with is-full-week 0.32). Do not present the mixed series without this.
- 9 A-20% weeks, rho with primary GT, 5% -> 20%: A .53->.62, P_B .27->.73, P_w .45->.65. n = 9, descriptive only; do not headline.
- Negative-reply share is reliable (LLM .51/.68, VADER .70/.87) but the LLM share has the wrong sign vs the vote GT (-.21/-.17). VADER share: +.34/+.39 with the vote GT, -.64/-.65 with gt1; rho with A .72/.68.

## Paper score vs ours at 20%, composition check (14:00)
- Partial Spearman with the vote GT, 51 weeks, levels, controlling left share: paper P_w (better search) 0.40 -> **0.08** [-0.42, 0.38]; P_w (old search) 0.18; ours 0.32 -> 0.24 [-0.22, 0.46]; A 0.50 -> -0.18. All CIs include 0. So the paper score's higher 0.40 is mostly composition.
- P_w (better search) follows left share (rho -0.55) and graph size (0.47); ours -0.22 / 0.17.
- P_w keeps a reliability edge (0.39 vs 0.18, both below 0.5); the edge partly survives controls (20% split-half, plain / left share / left+log edges: P_w better search .39/.29/.27; P_w old search .35/.36/.35; ours .18/.17/.16). Do not present the switch as an improvement in validity.

## Agreed with the user so far (about 14:15; finalising RQ by RQ)
- RQ I: paper score P_w for B (pre-registered P_B footnoted), 5% and 20%; also score whatever 20% A weeks exist and the 50/75/100% B weeks.
- RQ II: our score belongs here (paper vs ours, old vs better search), pre-set conditions at each size, data density incl. 50/75/100, score dependence on graph size, and what A depends on / how the network affects A.
- Monthly will be fitted into a later RQ.
- Slides do not dwell on weaknesses; those go to docs/next_week.md. Anything that would make a claim wrong if left out still goes on the slide.
- RQ III: paper score (faster), including 50/75/100% full weeks; ours shown as the caveat.
- Pipeline C becomes its own research question (call it RQ6; present it earlier in the deck).
- Left/right mix: belongs fully to RQ V (drivers). RQ I says the scores 'track' the ground truth, not that they 'measure polarization'.
- Slides say '9 event weeks' for the A-20% comparison, no further selection detail (kept here: tier-1 event weeks, labelled first by design).
- Any 3-full-week correlation is n=3 (Spearman can only be +-1 or +-0.5): note only, not evidence.
- After all RQs are settled: write each RQ (what is measured, results/expectations, explanation) and a "what goes on the slides" section.

## New 14:22 (`results/compare_5v20/mixed/`; exploratory)
- RQ III 20% with the paper score: LLM minus VADER on the vote GT +0.19 [-0.11, 0.40] p 0.26 (ours +0.42 p 0.02). gt1: P_B -0.28, P_w -0.31. So the 20% positive does not survive the paper's formula: do not headline it.
- Pipeline C 5%, vote GT: C 0.48-0.49 vs A 0.50, none beats A; reliability 0.79-0.84 vs A 0.87; with left share + volume controlled all go to about -0.2, as A does.
- GT tertiles: at 5% both network scores are worse than A in the high-GT third; at 20% and mixed no CI excludes 0.

## Direction of the event response (checked 15:35)
- The vote ground truth responds to major events by going DOWN: the cross-side penalty weakens in event weeks (gt2_vote_polarization z -0.29 in event weeks vs +0.08 otherwise). The event check's '+0.60 SD jump' is on the raw `vote_excess`, whose sign is opposite. Never say polarization 'jumps up' at events.

## Update 18:36 Sun: our score with the better search at 20% (read before any "paper score is better" claim)
| Vote ground truth, 20%, levels | correlation | week-to-week changes | thread segregation | left share held fixed |
|---|---|---|---|---|
| Ours, old search | 0.32 | 0.04 | -0.31 | 0.24 |
| Ours, better search | 0.42 [0.06, 0.59] | -0.20 | -0.50 | 0.07 [-0.35, 0.32] |
| Paper score, old search | 0.18 | -0.00 | -0.23 | 0.18 |
| Paper score, better search | 0.40 | -0.26 | -0.46 | 0.08 |
- The higher 20% correlation came from the **better search**, not from the paper's formula, and it is mostly the left/right mix (ours improved follows it -0.60, paper improved -0.55). The mix check on our improved score was run after seeing the plain value (post hoc).
- **Do not claim the paper score is better than ours** at tracking the ground truth. With the same search ours does at least as well.
- Still valid: with the **same old search**, reliability is 0.35 (paper) vs 0.18 (ours). Reliability of our improved-search score is not known yet (running).
- Conclusions unchanged with our improved score: RQ I B - A = -0.08 [-0.31, 0.14] p 0.63 (changes -0.28, p 0.22); RQ II disagreement test p 0.78; RQ IV no gain (p 0.97).

## Week-queue results, Tue 1 Dec ~04:40 (exploratory, post hoc; 4080 `~/analysis_v3/rq124_5pct/weekqueue/results/`)
- **Reliability with the better search (split-half, 5 seeds):** ours 0.11 (5%), **0.42 (20%)**; paper score 0.16, 0.39. So with the same search **the paper formula is NOT more reliable** than ours at 20%. The earlier 0.35 vs 0.18 held only for the old search. All below 0.5.
- RQ II thinning, ours better search: 5% effect -0.02 [-0.38, 0.30]; 20% +0.32 [-0.02, 0.51] (interval includes 0; predicted direction).
- RQ6 backups, vote ground truth: A weighted to camp-consistent replies 0.47 vs A 0.50 (difference -0.02 [-0.09, 0.04]), reliability 0.87; average of A and network score 0.32 vs 0.50 (-0.18 [-0.46, 0.11]), reliability 0.62. Neither improves on A. On thread segregation the average is "closer" than A only because A is strongly negative there.
- RQ III arm reliability with the paper score is from 1 seed only: too noisy to quote.

## Sample-size test complete, Tue 1 Dec 07:11 (exploratory; our score, old search; `D:/analysis_v3/rq3_sub/SIZE_TEST.md`)
- LLM binary minus sentiment, vote ground truth, levels: 30 samples of 5% size, mean +0.09 (5-95% -0.14 to +0.30, 70% above 0); 15 samples of 10% size, mean +0.16 (-0.06 to +0.41, 80% above 0); the full 20% run +0.42, reached by 0% of the small and 7% of the half-size samples.
- Reading: the average advantage grows with sample size, but the 20% value stays near the top of what smaller samples give. Week-to-week changes: about 0 at both sizes. Thread segregation: negative at both.

## Sentiment-B (started Wed 2 Dec 00:50; post-freeze, exploratory; `results/sentiment_B_e298552ea126/`)
- Pipeline B with only the reply labels swapped for sentiment: RoBERTa soft (PRIMARY), VADER, toxicity. Mapping fixed before any result (PLAN.md). It reproduces the RQ III P_B exactly when given B's own labels.
- Sentiment is not agreement: this is a "B without an LLM" baseline, not a measure of agreement.
- The 28 Nov suite scores covered only 30% of replies per week (5%) and 1.3% (20%, full), so every week was recomputed to 100% coverage before scoring. No partial weeks are averaged.
- No quantization (int8 failed: 62-64% class agreement). New scores are fp32 with text cut to 128 tokens (99.6% class agreement with 512); reused suite scores use 512 tokens.
- CPU only until Fri 05:00: RoBERTa at 20% covers only the weeks that fit (priority: A-20% weeks first), and every RoBERTa-20% comparison must name its weeks. Full weeks: VADER only (RoBERTa/toxicity need the GPU after the cutoff and user confirmation).

## Do not claim
- "The network wins", or "network structure never helps".
- RQ III "better signs help": the 20% positive (+0.42, p 0.02) sits on unreliable scores, vanishes with 5% random sign flips and in first differences.
- "20% fixes B" or "5% was just too sparse".
- "A at 5% equals A at 20%": equivalent within the pre-set margin but with a real small gap (0.14 lower at 20%, 10 event weeks); the verdict changed between early runs and has held for the last three.
- Monthly RQ IV as a test (descriptive, 12 points). H2b at 20% as support (p 0.136).

## Numbers that went stale (use the right one)
- B reliability at 20%: **0.18** (not 0.39, 0.28, 0.34, 0.21).
- A 20% weeks: 9 of 53 (11:45 Sunday).

## Spec curve A (6 Dec, post-freeze, exploratory; `results/postfreeze_summaries/speccurve_A/`)
- 32 specs x 4 targets x {5%, 20%}; baseline reproduces the existing P_A series exactly. T0/T1 are flat across specs (rho moves ~0.1 at most); T0 median +.52 (5%) / +.53 (20%), T1 residual ~0 for all specs. No headline from the best spec.
- F1 for A omits the stance confidences (A2 rows store none): weight = product of p_chosen of reply affect, parent affect, agreement only. F1 shifts rho by <= .01.
- T2 (fixed panel) is noisy for A: median 104 (5%) / 485 (20%) scored edges per week, 46 weeks under 200 at 5%. Under the stricter floor reading 5% T2 would be dropped.
- T3 (post-stratified) is higher than T0 (+.60); no check on why yet, do not interpret.

## Self-consistency (6 Dec, post-freeze, exploratory; `results/postfreeze_summaries/selfcons/`)
- 2,000 random (not stratified) 20%-tier pairs; arm P = production prompts, temp 0, 3 repeats (serving noise only: kappas .98-.99 mean reproducible, NOT valid); arm S = temp 0.7; arm Q = our own paraphrased prompts, 1 repeat, no CI.
- Only unstable piece at temp 0: A2 thinking-pass stance (kappa .69, repeat = stored 86% Dem / 80% Rep). A is prompt-sensitive (paraphrase keeps stored Dem/Rep stance only 46% / 31%); B is robust.
- A3-vs-B match .644-.646 across repeats (stored .647), kappa ~.31; under paraphrase kappa .24: the disagreement is not serving noise.
- 4080 ran at default 320 W (power cap not reapplied, sudo refused) and gpu-memory-utilization 0.85.

## Synthetic SBM, B full + A 20% GCN, human-sheet script (6 Dec, post-freeze, exploratory)
- Synthetic signed SBM (`results/postfreeze_summaries/sbm/`): no cell reached the preset criterion (rho >= .9, monotone). At B's sign accuracy (.73) P_B is nearly flat in planted polarization at 5% density (rho .29 at 5%, .67 at 20% across replicates but absolute change in score ~0-.15); at A3's (.70) rho -.01 / .34. C's S1 ordering comes from the noisy labels (no-graph control matches); the GCN did not recover the true block (AUC .50-.60 vs .67-.78 for a signed neighbour vote); weakness under sparse noisy labels vs adapter bug not separated.
- B full + A 20% GCN (`gcn_bfull_a20/`): joins 100% (A 20% comments all in B full; B labels cover 96.4% of full-week replies across the two stores). Only 14-15% of users carry an A2 side. AUC signed .693 vs no-graph .555; S1 depends on graph size (rho .59 with log users). GT and reliability: see the 7 Dec entry below.
- Human-sheet script: the key's Ollama q4 B labels differ from production B on 25% of items (production B is primary); the model-drafted reference has zero overlap with the 270 sheet items, so human-vs-reference agreement is not computable.

## Spec curve C and B (6 Dec, post-freeze, exploratory; `speccurve_C/`, `speccurve_B5/`, `speccurve_B20/`)
- 24 specs x 4 targets per pipeline, all run; baseline reproduces the existing series (diff 0.0). Do not quote the best spec.
- C: T0/T3 sign stable across all choices (20%: 100% of CIs exclude 0; T0 median +.59, T3 +.66); T1 (residual on left share and volume) no CI excludes 0 at either size; T2 at 20% none excludes 0. Side maps are held fixed: measures aggregation sensitivity only. In the figure the C F1_level2 dot means the neutral factor is ON (opposite to B).
- B (reliability < .5): specs scatter around 0 with wide CIs and flip sign on T0 (5%) and T3 (both); share of CIs excl. 0 only .05 (5%) / .10 (20%). R=5/3 restarts shifts baseline rho by about -.06 (5%) / -.04 (20%).
- p_neutral was recoverable by positional join, so F1 is defined for B and C. Thread trimming uses sample thread sizes.

## Monthly 20% (6 Dec, post-freeze, exploratory, n = 12 months; `results/postfreeze_summaries/monthly20/`)
- rho vs monthly vote GT: A +.48 [-.41,+.86]; B-LLM +.75 [+.05,+.93]; B+A3 signs +.46 [-.51,+.92]; B-VADER +.34; B-RoBERTa +.08. Only B-LLM's CI excludes 0 (lower bound ~0; 1 of 7 arms, no multiplicity correction): suggestive only.
- Reliability: A .989 (5 seeds); B arms only 2 seeds at R=5 (B-LLM .74, B+A3 .89, VADER .68, RoBERTa .54): noisy. Monthly GCN S1 split-half (side map refit per half, 5 split seeds): signed .958, no-graph .956, shuffled .952: the graph does not add reliability.
- Monthly series and vote GT both trend upward over the year, which can inflate rho and reliability; read the residual column. Monthly GT is pooled and approximate.

## Perturbation stage 2 (6 Dec, post-freeze, exploratory; `results/postfreeze_summaries/perturb_stage2/`)
- B 20% (R=5, 3,500 tasks): unlike stage 1 degradation is visible. Baseline reliability is only .18 and the R=5 series correlates .75 with the R=20 series (ceiling); effects under ~.1 are not readable. Even 10% dropout cuts series correlation to ~.41; sign shuffle makes rho -.15, rewiring ~0: the signal depends on the exact pair graph and signs. "Flip within-side" and the 2/4-week windows go UP: not robustness results (labels tied to GT; window rho rests on 25/12 blocks).
- C: score carried mostly by node features and stored labels: survives dropout up to 70% and hub/thread removal, falls only when graph is replaced (rewiring, shuffled signs, 90% dropout). Consistent with the graph not separating C variants on GT. Only 2 draws for random settings; C retrained per perturbed week (side maps refit); stored-map arm only measures graph -> S1 with a fixed map. C window settings not run (pooled-week A labels not rebuildable).
- C 20% retrained perturbations (1 draw per setting, no spread): survives up to 90% dropout (rho .59 -> .59), hubs/threads/cluster; falls only with rewiring (.08) or shuffled signs (.20). At 5% 90% dropout cut rho to .16 (20% graph keeps enough edges). Window settings not run.
- Monthly 20% update (7 Dec): B-arm split-half now 5 seeds: B-LLM .79, B+A3 signs .81 (per seed .43-.93), VADER .57, RoBERTa .54 (per seed -.06 to .64); A .99. Replaces the 2-seed values above; seed-to-seed spread is large.

## B full + A 20% and A3-arm reliability (7 Dec, post-freeze, exploratory)
- B full + A 20% (28 early-stopped, non-random weeks): signed S1 vote rho +.56 [+.11,+.75], residual +.06 [-.38,+.32]; split-half .944 (no-graph .924). Not distinguishable from the 20% run on the same weeks (-.04 [-.22,+.18]). Its GT script ran once before its rules addendum was written (values match the layout run exactly). No-graph halves use hidden 32 while the scored no-graph series uses hidden 64.
- A3-arm S1 split-half .846 vs .927 with B signs (S1b .924, S3 .969). A3 shares model error with the A labels. High reliability does not show the graph adds anything.
