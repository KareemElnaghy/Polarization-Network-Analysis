# Phase 2 report (CP2): the density ladder

Date: 2026-11-18 (reframed from the 2026-11-15 version; no new correlation was computed for the reframe, all numbers come from the files named below). Branch `llm_implementation`, pre-registration `prereg-final-v1` (D-E5/D-E6, D-E6a).
**Every number below carries the label: deviation: encoder failed G-ENC check 1 (D-E6a).** Signs and scores at all four densities come from the frozen E3 distilled encoder (sha256 `42829001…`), not the LLM. Two caveats that apply to every B and C1 number are set out in the flagged paragraph under *Limitations*.

**Weeks.** Full-density encoding and the ladder finished for **all 53 weeks**, so the pre-registered tests (D-E6 §D) are reported on 53 weeks. The 27-odd-week fallback (A8.5) was run first, before the even weeks existed, and is kept as a consistency check: it gives the same verdict. Statistics: Spearman rho, circular-shift p, 4-week block bootstrap (2,000 draws), Holm over the two truths.

Files: `results/llm/final/ladder/` (53 weeks) and `results/llm/final/ladder/odd_weeks/` (fallback): `h1_tests.json`, `levels.csv`, `coverage_degree_camps.csv`, `fig_ladder.png`, `fig_ladder_partial_share_politics.png`. Code: `scripts/final/density_ladder.py`, `ladder_stats.py [--weeks odd]`, `ladder_figure.py`.

## Verdict

**The pre-registered H1 tests fail. The reading of that failure is "confounded by subreddit composition", not "no effect".** Raw, B's correlation with both truths declines with density and is clearly negative at 100%. Once the r/politics share of the week's traffic is held fixed, that decline shrinks by more than half and the remaining association is small and borderline. *The apparent density trend is largely a confound with subreddit composition; once controlled for, there is no clear structural signal in either direction.*

### 1. The pre-registered tests (confirmatory, 53 weeks)

| Test | 53 weeks | 27 odd weeks (fallback) | Pass? |
|---|---|---|---|
| **H1a** trend over 1 / 5 / 20 / 100% | rho_B GT#1: 0.00, +0.10, -0.28, **-0.56**; GT#2: +0.18, +0.21, -0.36, **-0.62**. Spearman(density, rho) = -0.8 on both. rho(100%) - rho(5%) = -0.66 [-1.04, -0.37] and -0.83 [-1.17, -0.39] | -0.49 / -0.58 at 100%; delta -0.62 [-1.17, -0.11], -0.69 [-1.12, +0.08] | **No** |
| **H1b** B tracks at 100% | needs rho_B > 0. Observed -0.56 (Holm p 0.26) and -0.62 (Holm p 0.26) | -0.49 / -0.58 (Holm p 0.41 / 0.37) | **No** |
| **H1c** B beats A at 100% (D-E3, GT#2) | delta rho_B - rho_A = -0.27 [-0.79, +0.03], rho_B = -0.62 | -0.21 [-0.86, +0.16] | **No** |

The raw trend is a decline, but not a monotone one over the four densities: on both truths rho_B first rises from 1% to 5% (0.00 → +0.10; +0.18 → +0.21) and then falls steeply from 5% upward, which is why the Spearman is -0.8 and not -1.0. At 100% the bootstrap CI of rho_B lies entirely below 0 ([-0.75, -0.34] GT#1; [-0.80, -0.27] GT#2), but the circular-shift p is 0.19 / 0.13 (Holm 0.26 / 0.26).

### 2. Why the raw number would mislead if quoted on its own

Read alone, "rho_B = -0.56 / -0.62 at full density, worse than at 5%" says that a bigger, better-resolved signed network is anti-correlated with polarization and gets worse as it is built. The data do not support that reading, for three reasons.

- **The share of r/politics (versus r/PoliticalDiscussion) moves both sides.** It correlates -0.72 (GT#1) and -0.76 (GT#2) with the truths (Phase 1) and, at 100%, +0.64 with P_B. At 1% and 5% P_B is not related to it (-0.10, -0.15); at 20% it is +0.34. P_B picks up the composition signal only when the graph is dense enough, so a share of the decline is exactly what a composition confound would produce.
- **Controlling for it removes most of the raw association** (partial Spearman rho given `share_politics`, 53 weeks; `levels.csv`, exploratory):

| Density | B, GT#1: raw → partial [95% CI] | B, GT#2: raw → partial [95% CI] |
|---|---|---|
| 1% | 0.00 → -0.11 [-0.39, +0.26] | +0.18 → +0.16 [-0.13, +0.43] |
| 5% | +0.10 → -0.01 [-0.18, +0.37] | +0.21 → +0.15 [-0.16, +0.48] |
| 20% | -0.28 → -0.05 [-0.38, +0.19] | -0.36 → -0.17 [-0.49, +0.12] |
| 100% | -0.56 → **-0.19** [-0.56, -0.05] | -0.62 → **-0.26** [-0.63, 0.00] |

  Pipeline A behaves the same way: raw -0.56 / -0.35 at 100%, partial -0.15 [-0.49, +0.31] / +0.33 [-0.07, +0.58].
- **The same confound produced Pipeline A's negative association in Phase 1** (CP1 judgment 1), so the composition effect is not specific to the network.

### 3. Why this is not a flat null

A flat null would be a raw rho near 0 at every density, with the network showing no relationship to the truths at all. That is not what the data show. The raw relationship is large and structured (-0.56 / -0.62 against +0.10 / +0.21 at 5%); it is the thing that has to be explained, and the composition control explains most of it. The correct statement is *confounded*, which also means the two quantities cannot be separated cleanly in this venue: the controlled estimate is itself weakly identified, because

- the control is a single variable, `share_politics`, chosen in Phase 1 after seeing these same 53 weeks, so the partials are exploratory;
- the partial CIs at 100% end at -0.05 and 0.00 (GT#1 narrowly excludes 0 before any multiplicity correction; GT#2 touches it), and on GT#2 the controlled series still drifts from +0.16 to -0.26, a drift the 53 weeks cannot tell from zero;
- composition and calendar time are collinear: the r/politics share rises over the year (Spearman +0.84 with week number) and both truths fall (-0.60 GT#1, -0.66 GT#2; quick diagnostic from `drivers_weekly.csv` and `ground_truth_weekly.csv`, 53 weeks). The partial therefore also absorbs any shared time trend, and "held fixed" is only as good as a rank-linear partial on trending series.

So "no clear structural signal in either direction" is a statement about what this venue and these 53 weeks can resolve. It is not a proof that the true controlled association is zero, and it does not support a claim that density helps either.

### 4. Claim rung (CLAIMS.md)

By the pre-registered table the rung is **2** (H1 not passing, H-AL passing). The rung-2 sentence in CLAIMS.md ("never worse than direct scoring ... neither measure demonstrably tracks the ground truths") is **not used verbatim**, because B at full density is not "never worse" than A on the point estimates (GT#2: -0.62 vs -0.35, delta -0.27 [-0.79, +0.03]) and the raw association with the truths is not null. The honest sentence is the one in the Verdict above. Which wording the paper takes is an open decision (see STATUS.md, Needs a human); CLAIMS.md itself is left unedited. "Tracks" is not claimed for any pipeline at any density.

## What the ladder does show

1. **The graph gets real structure at full density.** Mean degree of B's giant component: 2.8 / 3.3 / 5.0 / **10.9**. P_B (balance above the sign-shuffle null) rises from 0.03-0.09 below 100% to **0.19**. Camp recovery (balanced accuracy against the 58 supporter-subreddit labels) rises to **0.615** (0.52-0.55 below), with **51 of 53 weeks** above the 95% permutation null for B (B_bin 53, C1 52), against 21 of 53 at 5% and 39 at 20%. So the noise explanation is **supported for balance and camps**: with enough edges the signed graph is clearly balanced and aligned with the camps.
2. **That structure does not follow the truths.** At 100% the weekly series of A, B, B_bin and C1 are all correlated about -0.35 to -0.62 with both truths; B, B_bin and C1 are within 0.1 of each other (`levels.csv`). Better signs, richer weights or more edges give the same answer. A is less negative on GT#2 (-0.35) than B (-0.62), but the difference is not significant.

## Limitations

> **Two caveats that apply to every B and C1 number in this report (flagged; do not quote a B or C1 result without them).**
>
> **(a) The encoder reproduces the LLM text score, not the LLM signed-network series.** The anchor check (P2.5, mandatory under D-E6a) compares encoder- and LLM-based series on the same 5% edges, 53 weeks: weekly Pipeline A Spearman **0.995**, but B only **0.64**, C1 **0.63** and B_bin **0.56** (on the 27 odd weeks B is 0.37; `anchor_5pct_encoder_vs_llm.csv`). Every B and C1 result at encoder densities therefore inherits this uncertainty: an encoder-based P_B is not an LLM-based P_B. At 5% the encoder and LLM rho are close but not equal (B: encoder +0.10 / +0.21, LLM -0.03 / +0.17; hollow markers in the figure), both inside noise. An LLM run at higher density is the check that would settle it; it is not feasible before the deadline (LLM extraction ran at about 1 edge/s in Phase 1).
>
> **(b) The encoder failed its own acceptance gate (G-ENC, check 1) and is used under a declared deviation (D-E6a).** Edge-level agreement with the LLM on the held-out test split is **0.797 against the 0.85 bar** (22,890 edges). The pre-registered fallback (LLM on the 20% tier for 12 weeks, about 3.5 days) did not fit the timeline. The other checks passed (Guo-weight Spearman 0.841, human pilot 3-class accuracy 0.78 against the LLM's 0.72, weekly P_A Spearman 0.995); the throughput check (196.5 vs 200 pairs/s) was recorded as failed, measured under CPU contention. The failed check bears directly on B: in the test confusion matrix, 2,448 of the 22,890 edges (10.7%) are flipped between the two signed classes (agree ↔ disagree), and an edge's sign is what B is built from. The reasoning for going ahead anyway was recorded before any encoder-based comparison with the truths (`docs/llm_decisions.md`, D-E6a).

Further limitations:

- **Composition control is a single post hoc variable** (see section 3): the ladder partials use `share_politics` only and are exploratory. Phase 1 also computed `ratio_rep_dem` and `share_new_users` as composition baselines (`results/llm/final/rq1_spec_completion/composition_baselines.csv`); they were not used as controls on the ladder.
- **Power.** 53 weeks (27 in the fallback). "No clear signal" means not resolvable here, not absent. CIs on rho at 100% are about ±0.2 raw and ±0.3 partial.
- **Heuristic stability at 27k nodes: stable across seeds; optimality itself is still unverified.** The best-of-10 frustration heuristic was rerun for F_obs on all 53 full-density weeks with 11 seeds (`scripts/final/heuristic_spread.py`, `heuristic_spread_stats.py`; exploratory; `results/llm/final/ladder/heuristic_spread/`). Seed 0 is the logged run and is reproduced exactly (max relative difference 0.0). F_obs moves little with the seed: sd 0.29% of F_obs on average over weeks (median 0.08%, worst week 1.4%); max-minus-min range 0.95% on average, 4.5% in the worst week. In P_B units the seed sd is 0.0025 on average (worst 0.013), against a between-week sd of P_B of 0.055, and the weekly P_B series from different seeds agree at Spearman >= 0.994. rho_B at 100% over the 11 seeds is -0.548 to -0.571 on GT#1 (sd 0.007) and -0.606 to -0.624 on GT#2 (sd 0.005), against the logged -0.563 / -0.618, so no H1 or composition conclusion in this report depends on the seed. The logged run sits on average 0.29% above the best F_obs found over the 11 seeds (worst week 2.7%), so more restarts would gain little. **What this does not show:** that the solutions are globally optimal. Every run shares the same spectral start and annealing schedule, so a bias common to all seeds would not appear as spread, and the exact solver (`exact_frustration`) is practical only up to a few hundred nodes, so it cannot check graphs of this size. Only the F_obs seed was varied; F_null_mean was held at its logged value (the logged sd of single null draws is 0.18% of the mean).
- **One venue, one year (2016).** The 2017 replication (Phase 3) has not been run.
- **Operational notes.** The first full-density batches skipped four weeks because of a Windows line-ending glitch in a batch list; the coverage guard (commit `fffaf3c`) caught it, and those weeks were scored on 100% encoded edges (counts match the encoder log). Encoding the even weeks was slow because it shared the CPU with the ladder (20 h for 53 weeks in total). The odd-week results were produced and committed (b6242be) before the even weeks finished; the 53-week result confirms them, so nothing was selected by result.

## What this means for the paper

The answer to "is the network worth building?" at these densities is **no, not for measuring weekly polarization on this venue**, with the specific reason that the weekly network summary moves with which subreddit supplies the week's traffic and carries no clear independent signal about segregation or hostility. The network does carry real group structure (camps recovered in nearly every week, balance rising with density). The remaining claims stand as in Phase 1: alignment exists but is small (H-AL), A's negative association is mostly composition (H-AN), and nothing beats persistence in forecasting (RQ4). Phase 3 (2017 replication, pooled weeks) would add power but cannot rescue H1 as pre-registered; its use would be to see whether the composition-controlled picture replicates.
