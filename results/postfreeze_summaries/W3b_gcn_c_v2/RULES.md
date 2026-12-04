# Pipeline C v2 (signed GCN). POST-FREEZE, EXPLORATORY, NOT PART OF THE FROZEN RESULTS. DESIGN PROVISIONAL.

Written Wed 2 Dec 2026, before any v2 model was fitted. GT package e298552ea126 (read-only). Yasmina is still reviewing the design and may pause
it or change settings: everything is driven by `configs/gcn_v2_*.yaml`, re-read between tasks. 4080, CPU only, folder `~/sna_final/gcn_c_v2/`,
small outputs mirrored to `D:\SNA_final\gcn_c_v2\`.

## Inputs
- A 5%: frozen final snapshot `pipelineA_5pct_final_20261128_024702.sqlite` (sha af9010...). A 20%: newest `pipelineA_20pct_partial_*.sqlite`
  backup, only weeks whose A 20% marker predates it. A weeks already prepared are not rebuilt.
- B: `rq3_5pct` / `rq3_20pct` `edges/replies.parquet` (p_agree, p_disagree). 51 full weeks; the two partial edge weeks are left out.

## Graph and features
- Node = user in a week; edge = reply. Pair weight = sum over the pair's replies (both directions) of w = p_agree - p_disagree (`hard`: sign(w)
  per reply first). A+ holds positive pair sums plus self-loops, A- the negative ones, each symmetric-normalised with its own degrees.
- Features (4), none is the user's own A side: share of the user-week comments with A1 affect = yes; share of the user's replies with A3
  agreement = yes; log(1 + comments); log(1 + degree). A missing share is set to the training mean. Standardised on training nodes of the fold.
- `C_leaky` (reference only) keeps the old W3 feature list (A1 side shares, has-comment, affect, agreement, counts).
- Target: A thinking-pass (A2) side. User-week label = majority of the user's comments with A2 = Democratic or Republican; no A2 side or a tie
  = unlabelled. No fall-back to the one-shot side.

## Model and cross-validation
- Plain-torch signed GCN, h = ReLU(h W0 + A+ h W+ + A- h W-), 1 or 2 layers, linear head. Adam lr 0.01, weight decay 5e-4, early stopping on 10%
  of the training labels (patience 20), at most 200 epochs.
- **One model per week** (a choice made here: weeks are disjoint graphs; it allows per-week checkpoints and adding A 20% weeks later without
  retraining). W3 used one model shared across weeks.
- 5 folds x 5 seeds over labelled users. Fold = hash(user, seed) mod 5, so a user is in the same fold in every week, variant, config and size.
  Each of the 25 models of a week has its own parameters, losses and early stopping.

## Variants (same folds)
C_mlp (no graph); C_unsigned (|pair weight| as one positive graph); C_signed (PRIMARY); C_shuffled (reply weights permuted within week, then
aggregated); C_leaky (signed graph, old features); C_silver (below).

## Weekly scores
- Completed side map: A's side (hard, the A2 majority label) where known; otherwise the GCN probability (mean of the 25 models; untouched by that
  node's label because it has none). Labelled users' GCN probabilities, wherever used, are out-of-fold (mean over the 5 seeds). Every score is
  also stored on the "predicted map" (`_pred`: GCN probability for everyone, out-of-fold for labelled users) as a sensitivity.
- **S1 (primary) = 1 - normalized frustration of the soft sides.** On P_B's graph (undirected user pairs, w = mean over the pair's replies of
  p_agree - p_disagree, giant component), with c = p_u(1-p_v) + p_v(1-p_u):
  S1 = 1 - sum[ c max(w,0) + (1-c) max(-w,0) ] / sum |w|.
- P_B for comparison, same graph and same w:
  P_B = 1 - F_obs / mean(F_null), F = min over two-camp partitions x of sum[ max(w,0) 1(x_u != x_v) + max(-w,0) 1(x_u = x_v) ],
  F_null = the same minimum after shuffling all pair weights over the fixed graph (20 shuffles).
- **The difference.** B takes the sides from the network only (the partition that minimises frustration). C takes them from text plus network
  (A's text-based side where known, the GCN's otherwise), without optimising them. The normalisers also differ: P_B divides by the optimised
  frustration of shuffled-sign graphs, S1 by the total weight sum|w|, so S1 also moves with the share of positive weight and with the share of
  cross-side pairs. S1 and P_B are not on the same scale.
- S1b (the earlier S1): per reply, d = max(-w,0), m = |w|: sum(c d)/sum(c m) - sum((1-c) d)/sum((1-c) m).
- S2: ||mean_Rep - mean_Dem|| / sqrt(mean within-group squared deviation x width) in the last hidden layer, sides = completed map at 0.5; per
  model over the users whose own side that model never saw (its held-out fold and the unlabelled), at least 5 per side; averaged over models.
- S3: P_A's formula (Chowdhury table; thread mean, then week mean) with the opposite-side probability from the completed map, on replies where A
  affect and A3 agreement are known. Identity check: with A's own final sides the code reproduces P_A.

## Label trick (grid option label_trick off/on; added before any model was fitted)
- Extra input: one-hot Dem / Rep / unknown of the NEIGHBOURS' A side, aggregated through the graph (separately over positive and negative pair
  edges, symmetric-normalised without self-loops) into the first layer. A user's own side never enters its own first layer.
- Held-out and validation labels are shown as unknown everywhere. During training a random half of the remaining training labels is masked
  everywhere at each step and the loss uses only those, so a user's own side cannot echo back through a neighbour either. At prediction time all
  training-fold sides are visible. Checked before launch: flipping the held-out labels leaves the held-out predictions identical.
- Not applicable to C_mlp (no graph). Selected by held-out A-side AUC like every other grid option.

## Users with no A side
- (a) AUC of the GCN probability against silver sides for users who have no A side (never a training target). Silver (W7 rule): Republican = at
  least 5 comments in {The_Donald, Republican, Conservative, HillaryForPrison, trump} and none in {hillaryclinton, SandersForPresident,
  democrats, Liberal, BernieSanders}; Democrat = the mirror; all 2016 comments. Reported for every variant, never used for selection.
- (b) Agreement with the human-labelled sample once the W8 sheets are filled (not yet).

## Variant C_silver (robustness)
Chosen config, but the target (and the label-trick input, if on) is the silver side instead of A's; same folds. Its completed map uses silver
where known. **Ground truth: reported against the vote GT only, never GT1.** Caveat: the vote GT's sides also come from posting in party-tagged
subreddits (W2 METHODS_FACTS item 4), a stricter rule of the same kind, so this comparison is partly circular too.

## Selection rule (no ground truth)
- Grid: hidden {16, 32, 64} x layers {1, 2} x dropout {0.3, 0.5} x weights {soft, hard} x label trick {off, on}. C_signed runs all 48; C_mlp
  runs its 12 (weights and label trick do not apply).
- Criterion: user-level held-out AUC = AUC of the 5-seed mean out-of-fold probability among a week's labelled users, averaged over weeks weighted
  by labelled users. **Chosen config = highest C_signed AUC** (ties: smaller hidden, fewer layers). C_unsigned, C_shuffled, C_leaky and C_silver then run at
  that config. C_mlp is reported both at that config and at its own best, so the no-graph baseline is not handicapped. The best-of-24 AUC is
  slightly optimistic. CIs: moving-block bootstrap over weeks (block 4, 5,000), paired for differences.
- The choice is written to `RULES_final.md` automatically BEFORE any ground-truth file is opened. The training and selection code reads no GT.
- 20%: same grid, same rule, on the weeks complete when the grid finishes. That choice is then fixed; weeks added later run the chosen config's
  variants only. 20% runs only if the 5% training and selection took under 2 h wall time.

## Evaluation (after RULES_final.md), chosen config, both sizes
Spearman with all GTs (levels with block-bootstrap CI and circular-shift p; first differences between consecutive available weeks; partial on left
share + log volume); split-half reliability by thread for S1, S1b and S3 (seeds 0-4, Spearman-Brown; the side map is NOT refit per half, so this
overstates reliability; not defined for S2); circular-shift test of S1 minus P_A; forecasts against persistence. Primary: S1 of C_signed against
gt2_vote_polarization. Every B-based number is exploratory: no B variant so far reaches reliability 0.5.

## Safety
nice 19, `workers` single-thread processes (config), registered with the 4080 watchdog, heartbeat `out/heartbeat.json`, STOP and PAUSE files or
`pause: true` in the config, one output file per size x config x variant x week (finished files are never redone), hard stop Sat 5 Dec 18:00.
No GPU before Fri 05:00.

## Ground-truth roles (evaluation stage)
The evaluation follows the block below (also in results/postfreeze_summaries/GT_ROLES.md). It replaces "Spearman with all GTs" above: other series go to an appendix.

Set by Yasmina, Wed 2 Dec 2026, post-freeze. Written before any Pipeline C v2 ground-truth step. All newly computed numbers are tagged
"post-freeze". The frozen package (e298552ea126) is not modified.

1. **PRIMARY: `gt2_vote_polarization`.** All headline claims and the pre-registered decision rules (including "C beats A" under the circular-shift
   test) use this one only.
2. **SECOND CHECK, event validity:** every pipeline score goes through the existing event-study code exactly as it was run for the ground truths:
   same events and tiers, same windows, same FDR correction. Reported per score: the jump at the event week and at the week after for tier-1
   events, with q-values. Question: does the score react to the big 2016 events the way the vote and dictionary measures do?
3. **SECONDARY:** the dictionary measure, absolute version.
4. **STRUCTURAL REFERENCE, with caveats:** GT1 (`gt1_excess`) in two versions: canonical, and with the top 1% largest threads removed
   (pre-specified here; no other trimming level). Label in every table: "structural reference; sides from subreddit posting; giant-thread sensitive".
- Other series (controversy, cross-side, modularity, other GT1 variants): appendix only.

**Same set for every score:** Spearman on levels with block-bootstrap CI; split-half reliability; circular-shift test against A; first
differences; partial correlation on left share + log volume. **Table order:** primary, events, secondary, structural reference.

**Applied to existing results too:** the frozen 5% RQ I/III/IV results and the sentiment-B table are re-tabulated in this layout (existing numbers
reused; only the event check and the trimmed GT1 are new).

C_silver is reported against the primary (vote) GT only, never GT1. Note: the vote GT's sides also come from party-tagged subreddit posting
(W2 METHODS_FACTS item 4), so that comparison is partly circular as well.

## Event-check family (Yasmina, 2 Dec ~23:15, written before the GCN ground-truth scoring finished)
Main event BH family: the original 12 scores + C2 signed S1 5% (13) + the A3-signed B primary (B A3 signs 5%) once it exists (14).
Every other GCN series (S1b, S2, S3, mlp/no-graph, unsigned, shuffled, leaky, silver, predicted-side variants, the GCN A3-signs arm) forms a separate EXPLORATORY family with its own BH, labelled so in every table.

## GCN 20% and full weeks: re-grid rule (Yasmina, 4 Dec ~00:10, written before any 20% model is trained or any ground truth is touched)
- 20%: re-grid with the SAME grid as 5% (hidden, layers, dropout, soft/hard weights, label trick). Selection ONLY by user-level held-out AUC (the selection rule of RULES_final.md at 5%). The chosen config is written to `RULES_final_20pct.md` BEFORE any ground-truth correlation is computed on 20%.
- Sensitivity row: the fixed 5%-chosen config scored on 20% (hidden 16, 2 layers, dropout 0.3, soft weights, label trick on), reported next to the 20%-chosen config.
- Completed full-size weeks: use the 20%-chosen config. No separate grid.
- Runs on GPU after the cutoff if the CUDA torch stack in the existing environments can run the code without any install; otherwise on CPU (decided by a 10-minute import and timing test after 05:00, logged in GPU_PLAN_FRI.md).

## 20% selection by successive halving (Yasmina, 4 Dec ~00:25; written 00:40, before any 20% model is trained and before any ground-truth file is opened)
Selection is ONLY by user-level held-out AUC (side prediction), never by ground truth. The AUC is the 5% definition: the AUC of the mean out-of-fold probability among a week's labelled users, averaged over the weeks weighted by labelled users. Grid weeks = the 20% weeks with A 20% complete (all 53 minus the partial edge weeks, as at 5%).
- **Round 1:** every one of the 48 C_signed cells (hidden {16,32,64} x layers {1,2} x dropout {0.3,0.5} x weights {soft,hard} x label trick {off,on}); 3 folds x 1 seed (seed 0). C_mlp: its 24 no-graph cells in the same round (3 folds x 1 seed), only to report its own best.
- **Round 2:** the top 25% of the 48 C_signed cells by round-1 AUC (12 cells; ties: smaller hidden, fewer layers, then lower dropout); 5 folds x 2 seeds (seeds 0 and 1).
- **Pick:** the cell with the highest round-2 AUC (same tie rule). **Chosen run:** that config with 5 folds x 5 seeds (seeds 0-4), all weeks. Then C_unsigned, C_shuffled, C_leaky and C_silver at the chosen config (5 folds x 5 seeds), C_mlp at the chosen config and at its round-1 best (labelled "round-1 best"; it is not refit with more seeds).
- **Sensitivity row:** the fixed 5%-chosen config (hidden 16, 2 layers, dropout 0.3, soft, label trick on), 5 folds x 5 seeds on 20%, reported next to the chosen config.
- **Recorded:** per round the full AUC table (csv) and the survivors; after the pick, `RULES_final_20pct.md` is written (automatically by code/gcn_select.py, before any GT file is opened).
- Folds: fold = hash(user, seed) mod number of folds, so a user is in the same fold in every cell of a round; rounds use different fold counts by design (3, 5, 5).
- Work is split across the two GPUs by cell (cells numbered in grid order; machine A takes odd cells, machine B even cells); both machines write to their own output folder, merged by copying the per-week npz files before selection. The training settings id differs per round, so outputs never mix.
- Weekly reliability at 20% is computed for the chosen config with the side map REFIT on each half (at 5% the number stays and is labelled "overstated: side map not refit per half").
- Dropped (Yasmina, 4 Dec): GCN on full-size weeks using A full (only 2 weeks completed). New exploratory items (monthly 20% GCN; "B full + A 20%") have their own rule sections, written before they run.

## GCN monthly 20% (written Fri 4 Dec 07:3x, before any monthly model was trained; POST-FREEZE, EXPLORATORY)
Requested by Yasmina (4 Dec, item 4). Windows: the 12 calendar months of W6 (`D:\SNA_final\timescale\monthly_windows.json`, full weeks only; weeks per month 3-5). Graph and node tables are rebuilt by pooling ALL replies of the month's weeks
(same construction as weekly: users = authors and targets, per-user A side from pooled comments, features from pooled comments, pair weights = mean of p_agree - p_disagree over the month's replies).
Model: the config chosen at weekly 20% (hidden 32, 2 layers, dropout 0.3, soft weights, label trick on) - NO separate grid, nothing tuned on monthly data. Variants: C_signed, C_unsigned, C_shuffled, C_mlp (no graph), 5 folds x 5 seeds, same training settings as the weekly chosen run.
Key output: monthly user-level held-out AUC for C_signed vs no-graph / unsigned / shuffled, with 95% CIs from a bootstrap over the 12 months (labelled-user weighted), n = 12, "suggestive". Scores S1/S1b/S3 per month are stored for the monthly layout (rho with vote GT and its residual, block-bootstrap CI, split-half reliability); n = 12, suggestive.
Reliability: refit on each half (split by thread, seeds 0-4, as for weekly 20%), reported with the number of seeds. Nothing is added or dropped after seeing a result.
