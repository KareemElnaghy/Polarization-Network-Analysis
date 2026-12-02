# W6 Timescale — RULES (post-freeze, exploratory; not part of the frozen results). Written 2026-12-02 ~02:10 BEFORE any window score was computed.
GT package sha256 e298552ea126 (D:\analysis_v3\rq124_5pct\gt_cache\e298552ea126\gt_table.csv, normalised copy of D:\SNA_gt\final). Frozen results untouched (read only).

Question: does P_B improve with more data per window (4x per month), and are monthly changes still noise? Biweekly and monthly windows.

Inputs (read only):
- Replies with B labels: 5% = D:\analysis_v3\rq3_5pct\edges\replies.parquet (vLLM bf16 store behind the P_B 5% results), 20% = D:\analysis_v3\rq3_20pct\edges\replies.parquet.
- A edge scores (5% final A snapshot af90107326d8, rq124 a_adapter UNCHANGED): exported once from the 4080 (read-only, nice 19, single thread) to C:\Users\admin\sna_final_scratch\A_edges_final_5pct.parquet (617,567 rows; 86,488 scored).
- Weekly reference values: rq3_5pct / rq3_20pct results/E3_weekly_scores_wide.csv (P_B[llm_cont]); P_A weekly from the A edge table with the same chowdhury.weekly call.
Windows (full weeks only = the 51 non-partial weeks of the package): biweekly = consecutive non-overlapping pairs from 2016-01-04 -> 25 windows (the 51st week is dropped; the brief's "26" would need a partial week); monthly = calendar month of the week's Monday start, 12 windows (Jan..Dec 2016; weeks per month 4 or 5).
Scores recomputed FROM THE REPLY LEVEL (pool the replies of the window, then apply the formula; no averaging of weekly scores):
- P_A: chowdhury.weekly (unchanged) on the A edge table with `week` replaced by the window; a conversation = thread x window.
- P_B (llm_cont arm, the pre-registered P_B): rq3.core topology / arm_signs / pair_weights / score_signed unchanged, R=20 shuffles, restarts=10, solver seed 0, null seed = stable_seed("null", window, "llm_cont"). Same annealer settings as the weekly runs (the solver is unconverged on bigger graphs: say so). P_w (paper score) NOT computed.
- Sizes: P_A 5%, P_B 5%, P_B 20%. If the timing test says a cell overruns, cut R (20 -> 10) and log it; never cut windows silently.
GT: windows value = EQUAL-WEIGHT mean of the weekly GT values (primary gt2_vote_polarization; secondary gt1_excess); sensitivity: weighted by the number of 5% replies in the week. The GT engines are not rerun on pooled windows (not feasible tonight): stated as an approximation.
Evaluation: Spearman level correlation with GT per window length (weekly reference included), moving-block bootstrap CI (block 4 weekly, 2 biweekly, 2 monthly; 5000 draws), circular-shift p (rq eval metrics.circ_p); split-half reliability: threads (link_id) of each window split by hash parity (seed 0), score both halves, Spearman across windows, Spearman-Brown; for P_A and P_B 5% (P_B 20% only if time allows).
Forecast: one-step, rolling origin, persistence (GT_t) vs "A" (GT_t + beta*dA_t) vs "A+B" (add dB_t), beta fitted on the expanding past (min 8 origins for biweekly, 6 for monthly), MAE ratio vs persistence, DM-HLN only if at least 10 forecast origins, else "not estimable". Monthly n=12 -> 6 origins at most: descriptive only.
Decision wording (fixed now): "B improves with window size" only if rho(P_B, GT primary) rises weekly -> biweekly -> monthly AND the monthly block-bootstrap CI excludes 0; otherwise "no clear improvement". With n=12 no association is called evidence if |rho| < 0.58 (5% two-sided critical value n=12). Primary GT first; all variants reported incl. failures.
Resources: Windows host, BELOW_NORMAL, 2 worker processes, memory under 4 GB, detached, heartbeat, resumable per window, hard stop Fri 4 Dec 04:50. Output only small files in D:\SNA_final\timescale\.
