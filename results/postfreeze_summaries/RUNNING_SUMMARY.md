# Running summary, Pipeline C v2 and follow-up analyses (post-freeze). Newest entry last.

## Wed 2 Dec ~16:35
- Archive move check: 318 of 326 deletions match the 4080 copy; 8 differ in line endings only (CRLF/LF). Deletions NOT committed.
- Ground-truth roles applied to all existing scores: `gt_layout/LAYOUT.md` (committed). Primary vote GT: A 5% +0.50, A 20% (43 wk) +0.55,
  B LLM 5% -0.05, B LLM 20% +0.32, W3 C +0.52. Every B score has reliability far below 0.5: exploratory.
- Vote ground-truth fairness audit: `gt_fairness/REPORT.md` (committed). The raw level test favours composition-tracking scores; on the
  composition-residual GT no pipeline shows a detectable association.
- GCN v2 (`W3b_gcn_c_v2/`, design PROVISIONAL): 5% grid running on the 4080 since 15:55; 752 of 3060 cell-week files at ~16:26.
  GT evaluation not started (waits for RULES_final.md); `gcn_eval.py` not yet written.
- Running: B full week 2016-03-28 (ETA ~18:30); A 20% 44/53 weeks (ETA ~Thu 15:00); 2016-09-12 100% density rescore on the 4080
  (started ~15:40, rc not yet seen); sentiment-B 5% scoring 102/266 of this stage at 16:22 (stage ETA ~18:30), then toxicity 5%.
- Not started: specification curve, synthetic signed SBM, real-graph perturbations, GPU_PLAN_FRI.md (due Thu 20:00).

## Wed 2 Dec ~20:10
- GCN v2 5% AUC table done (`W3b_gcn_c_v2/results_5pct/AUC_5pct.md`). Held-out AUC for A's side: signed .622 [.591,.645], no graph .540,
  unsigned .576, shuffled signs .561, old leaky design .664. Signed minus no graph +.082 [+.060,+.099]. Side accuracy .653 vs majority class .643.
- 20% not started (5% took more than 2 h); Friday GPU item (a) or on request. Ground-truth evaluation not yet run.
- Table step had failed on a missing import (fixed, rerun; chosen.json and RULES_final.md unchanged).

## Fri 5 Dec ~15:30 (Josh)
- Early stops done and verified: A (4080) stopped cleanly 4 Dec 00:50 after week 2016-06-20; B (3090) 01:56 after week 2016-01-04 (store quick_check ok); both vLLM down, GPUs idle. Completed at cutoff: B full 28 weeks, A 20% 53, A full 1 (`results/postfreeze_exploratory/completed_at_cutoff.csv`).
- GCN 20% (4080 CPU, 28 workers; no GPU port was needed): successive halving round 1 (60 cells, 3 folds x 1 seed) 52 min, round 2 (12 cells, 5 x 2) 1 h, chosen run + variants 52 min. Chosen: hidden 32, 2 layers, dropout 0.3, soft weights, label trick on; round-2 AUC .692. Final 51 weeks AUC: signed .700 [.672,.720], unsigned .656, shuffled .633, no graph .561. Files: `W3b_gcn_c_v2/gt_eval_20pct/`.
- GCN 20% vs vote GT: C_signed S1 rho +.59 [+.29,+.73]; no-graph +.57; unsigned +.56; A 20% +.50; P_B 20% +.32. Graph does not separate the variants on the ground truth. Reliability with the side map refit per half (5 folds x 1 model seed per half): signed .927, no-graph .921 (5 seeds); the earlier .965 was not refit. 20% GCN series are in the exploratory event family.
- GCN monthly 20% (12 months, pooled replies, weekly-chosen config, no new grid): AUC signed .745 [.719,.765], unsigned .705, shuffled .686, no graph .578; rho with monthly vote GT +.57 [-.41,+.87] for signed/unsigned/shuffled (n = 12, suggestive, block-2 bootstrap). Monthly split-half reliability not run.
- A3-signed B 20% (soft): rho +.11 [-.22,+.36], residual -.03; split-half .165 (3 seeds). Unusable on its own.
- RoBERTa 20% and toxicity 20% inference done on the 3090 GPU (fp32, `GPU_FRI/`); scoring finished on CPU by the sentiment chain (cutoff moved to Sat 17:30, thread cap 12); leftovers 1,257/1,326 at 15:20. Sentiment-B 20% evaluation after it finishes.
- Spec curve: targets T0-T3 built and checked (recomputed GT vs package rho .996; fixed panel = 4,399 users active in >= 26 weeks, min 6,082 replies/week; post-stratified weights .712/.288). The A, C and B specifications were NOT run: per-pipeline reply re-weighting code not written. Listed as not run.
- Not run (reason: time / drop order): spec curve specifications, C stage-2 perturbations, B 20% stage-2 perturbations, GCN A3 arm, self-consistency, synthetic SBM check, "B full + A 20%" GCN (user-ID join not checked), monthly B-A3 rescoring. Human-label recomputation waits on the returned sheets.

## Sun 6 Dec ~22:30 (Josh)
- Final ground-truth layout rerun with every 20% series (GCN v2 20%, RoBERTa and toxicity 20%, A3-signed B 20%): `gt_layout/final_all_20pct/LAYOUT.md` (main event family 18 complete scores, exploratory 23). RoBERTa soft 20% vs vote GT rho -0.29 [-0.51,-0.04], reliability -0.47 (uninterpretable, B-type reliability far below 0.5).
- Items completed by a parallel session (see git log): spec curve A, C, B 5%/20%; self-consistency; synthetic SBM; B full + A 20% GCN; monthly 20% and monthly GCN split-half; perturbation stage 2 for B 20%, C 5%, C 20%. Sentiment chain finished 19:07 (28 leftover tasks done). GCN A3 arm: code only, no result committed at 22:30.
- 4080: ssh on port 2222 (port 22 filtered by the network); GPU driver fixed by reboot 12:55. Handoff: `docs/handoff_josh_0612.md`.

## Sun 6 Dec - Mon 7 Dec 00:30 (Josh, 2nd session; all post-freeze, exploratory)
- Deadline: results until Mon 7 Dec 23:59 (paper deadline is the user's, Wed 05:00). Spec-curve RULES amended 6 Dec before any spec was scored.
- Done and committed: spec curve A 5%/20% (gate exact), C 5%/20%, B 5%/20% (24 specs x 4 targets each; `speccurve_*`); LLM self-consistency 2,000 pairs on both GPUs (`selfcons/`); synthetic signed SBM (`sbm/`: no cell reached the preset criterion); B full + A 20% GCN scores (user join 100%; GT correlations NOT in the layout, 28 weeks only); GCN A3 arm 20% (`gcn_a3arm/`); monthly 20% for A and 5 B variants + monthly GCN split-half (`monthly20/`); perturbation stage 2: B 20%, C 5% retrained, C stored-map arms, C 20% retrained rep 0 (`perturb_stage2/`); human-sheet recompute script (`human_val/`, sheets not yet returned).
- Final GT layout with every 20% series (51 weeks RoBERTa/toxicity/VADER 20% now complete; sentiment chain finished 6 Dec 19:07): `gt_layout/final_all20/LAYOUT.md`. Vote GT: C2 A3arm signed S1 20% +.50 [+.12,+.72] (reliability .93) vs C2 signed S1 20% +.59, no-graph +.57, A 20% +.50; B RoBERTa soft 20% -.29, B toxicity hard 20% -.42 (sign wrong).
- Still running: C 20% retrained perturbations, repeats 1-2 for the 9 random settings (4080, 22 workers); monthly B-arm split-half raised to 5 seeds (3090 PC).
- Not run: C window (2/4 week) perturbations (pooled-week A labels not rebuildable from weekly caches); GCN A3 arm split-half reliability; B full + A 20% GT correlation/reliability; human-label recomputation (sheets not returned).

## Mon 7 Dec ~13:50 (Josh)
- C 20% retrained perturbations now 3 draws for random settings. A3-arm split-half (S1 .846) and B full + A 20% split-half (S1 .944) done. B full + A 20% vote GT +.56 [+.11,+.75] (28 weeks). Correction: the 00:30 entry said B full + A 20% was not in the GT layout; it IS (`gt_layout/final_all20/scores_by_gt.csv`).
- No jobs running. Not run: C window (2/4 week) perturbations (pooled-week A labels not rebuildable from weekly caches); human-label recomputation (sheets not returned; run `D:\SNA_final\human_val\recompute.py` when they are).
