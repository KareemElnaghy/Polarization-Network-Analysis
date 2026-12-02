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
