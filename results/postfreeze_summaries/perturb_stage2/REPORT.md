# RQ II perturbations, stage 2 (B 20%; C 5% retrained; C stored-map arm 5% and 20%). POST-FREEZE, EXPLORATORY. Sun 6 Dec 2026
Rules (written before any score was compared with GT): ../perturb/RULES_stage2.md. Tables: perturb_table_{B20,C5,Cs5,Cs20}.csv (mean/min/max Spearman over repeats, raw vote GT and residual, `d_*_vs_none` = shift vs the unperturbed run at the same R, `base_corr_mean` = Spearman of the perturbed weekly series with the unperturbed series), per repeat: perturb_by_rep_*.csv, figures fig_*.png (dashed = unperturbed). Code: code/. Raw scores: D:\SNA_final\perturb_stage2\scores_*.
## What ran (file counts verified, 0 error files, 0 NaN scores)
- B 20%: 14 settings x 5 repeats x 51 weeks (windows 25 / 12 blocks) = 3,500 of 3,500 tasks, R=5, 3 restarts, 18.4 CPU-h. No cuts.
- C 5% retrained: 13 settings (no window) x 1 repeat, plus a second repeat for the 9 random settings = 1,122 tasks, 3.0 CPU-h. Identity: "none" reproduces the stored weekly S1 for all 51 weeks (max abs diff 0.0).
- C stored-map arm (fixed stored side map, S1 on the perturbed graph; no retraining): 5% and 20%, 13 settings, 5 repeats for random settings, 2,499 tasks each; identity 51/51 weeks exact.
- NOT run: C 20% retrained (5.7 worker-h per setting-repeat, about 75 for the 13 settings, over the 4 h limit; stored weights do not exist so inference-only is impossible); C window 2/4 weeks (pooled A-label tables cannot be rebuilt from the weekly caches).
## B 20% (what is readable)
Baseline: R=20 series rho +0.32 (vote GT), residual +0.24; weekly split-half reliability .18 (5 seeds, gt_layout). The same graphs at R=5/3 restarts ("none", 5 repeats): rho +0.23 (range +0.20 to +0.29), residual +0.19; the R=5 series correlates .75 with the R=20 series, so .75 is the noise ceiling for "how much of the series survives". Reference for effect sizes = the R=5 "none" repeats.
| setting | rho vote GT mean [min,max] | shift vs none | corr with unperturbed series |
|---|---|---|---|
| none (R=5) | .23 [.20,.29] | 0 | .75 |
| dropout 10 / 30 / 50 | .09 / .07 / .11 | -.13 / -.16 / -.12 | .41 / .44 / .32 |
| dropout 70 / 90 | .01 / -.02 | -.22 / -.25 | .07 / -.06 |
| rewire (full) | -.04 | -.27 | -.06 |
| cluster -50 / +50 | .21 / .08 | -.02 / -.15 | .36 / .24 |
| sign shuffle | -.15 [-.33,-.02] | -.38 | -.15 |
| flip within-side | .47 [.46,.47] | +.24 | .47 |
| top 1% hubs / top 1% threads | .15 / .11 | -.08 / -.11 | .34 / .33 |
| window 2 weeks (25 blocks) | .45 | +.22 | .71 |
| window 4 weeks (12 blocks) | .76 | +.53 | .96 |
Reading: degradation is visible, unlike stage 1. Every random structural perturbation (any dropout, rewiring, sign shuffle, hub/thread removal) pushes rho below the range of the unperturbed repeats (all outside the none range except cluster -50) and drops the series correlation with the unperturbed series well under the .75 ceiling; the order is sign shuffle (destroys the signal, rho negative) > full rewiring (zero) > dropout 70-90% (about zero) > dropout 10-50% (about +.1, i.e. half of the baseline signal lost already at 10%) > hub / thread removal (-.08 to -.11) > cluster rewiring (cluster -50 about no effect, +50 -.15). So the B 20% signal depends on the exact pair graph and its signs, not on coarse structure; clustering at -50% is the only structural change it tolerates. Not readable: dropout levels against each other (10 to 50% are within noise; ranges overlap, 5 repeats, reliability .18); sizes of effects below about .1.
Opposite direction (rho goes UP): flip within-side (+.24) is label-informed (A's side labels decide which negatives are flipped, and the vote GT is related to the sides), so it is not a robustness test; windows 2 and 4 weeks raise rho (+.22, +.53) because pooling reduces noise and the number of units falls (25 and 12 blocks; the 4-week value rests on 12 points and is suggestive only, not comparable with the weekly rho). Residual results (columns res_*) are smaller and noisier; see table.
## C
C 5% retrained (baseline rho +0.49, residual 0.00, graph does not help beyond no-graph, see W3b): dropout up to 70% and hub/thread removal change little (rho .48 to .52, series corr .91 to .99); dropout 90% drops to .16 (corr .32); rewiring .12, sign shuffle .03 (2 repeats, ranges .07-.18 and -.07 to +.13); cluster -50 .51, +50 .43; flip within-side .37 (1 draw). Interpretation: C's weekly score is carried mostly by node features and the stored labels (label trick), so it is robust to edge dropout and removals and only falls when the graph is replaced (rewiring, shuffled signs, 90% dropout). This agrees with the GT result that the graph does not separate variants. The second repeat of the random settings was the pre-declared optional extension, run after B finished.
C stored-map arm (fixed map): 5% rho .49 baseline; dropout 10-70% .45 to .50, 90% .18; rewire 0.00 (range -.24 to +.19); shuffle .06; cluster ±50 .49/.51; flip .44; hubs .49; threads .51. 20% (baseline .59, residual +.15): dropout .57 to .59 at every level, rewire .08, shuffle .22, cluster .58/.59, flip .56, hubs .58, threads .57. This arm measures only graph -> S1 aggregation with a fixed side map, not the GCN. The map was fit on the unperturbed graph, so at 20% the score is nearly insensitive to dropout; rewiring and shuffling hit it because the pair weights then no longer line up with the map.
## Deviations and caveats (for docs/slide_notes.md)
1. C could not be run "inference only": the per-model weights were never stored; the retrained arm re-fits side maps per perturbed week (chosen config, 25 models); log degree recomputed on the perturbed graph, other node features and labels unchanged; removed nodes stay as isolated labelled nodes (B drops them). The stored-map arm is the no-refit version.
2. B "flip within-side" uses A-side labels from the C node cache (label_final) for 20% (stage 1 used the A edge parquet at 5%); same definition. For C and B this perturbation uses labels the score/GT relate to, so a rise is not robustness.
3. B 20% baseline reliability is low (.18); the stage-2 scale for "readable" is the R=5 none repeats (+-.05 rho) and the .75 series-correlation ceiling.
4. C random settings have 2 draws only (1 for deterministic settings): no meaningful CI; effect sizes only.
5. Window rho on 25 / 12 blocks is not comparable with weekly rho.
6. All numbers post-freeze, exploratory, effect sizes only (no p-values).
