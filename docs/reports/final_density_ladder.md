# Phase 2 report (CP2): the density ladder

Date: 2026-11-15. Branch `llm_implementation`, pre-registration `prereg-final-v1` (D-E5/D-E6, D-E6a).
**Every number below carries the label: deviation: encoder failed G-ENC check 1 (D-E6a).** Signs and scores at all four densities come from the frozen E3 distilled encoder (sha256 `42829001…`), not the LLM.

**Weeks.** Full-density encoding and the ladder finished for **all 53 weeks**, so the pre-registered tests (D-E6 §D) are reported on 53 weeks. The 27-odd-week fallback (A8.5) was run first, before the even weeks existed, and is kept as a consistency check: it gives the same verdict. Statistics: Spearman rho, circular-shift p, 4-week block bootstrap (2,000 draws), Holm over the two truths.

Files: `results/llm/final/ladder/` (53 weeks) and `results/llm/final/ladder/odd_weeks/` (fallback): `h1_tests.json`, `levels.csv`, `coverage_degree_camps.csv`, `fig_ladder.png`, `fig_ladder_partial_share_politics.png`. Code: `scripts/final/density_ladder.py`, `ladder_stats.py [--weeks odd]`, `ladder_figure.py`.

## Verdict

**H1 does not pass. Denser graphs did not make the signed network track polarization. At full density B is negatively associated with both truths.**

| Test | 53 weeks | 27 odd weeks (fallback) | Pass? |
|---|---|---|---|
| **H1a** trend over 1 / 5 / 20 / 100% | rho_B GT#1: 0.00, +0.10, -0.28, **-0.56**; GT#2: +0.18, +0.21, -0.36, **-0.62**. Spearman(density, rho) = -0.8 on both. rho(100%) - rho(5%) = -0.66 [-1.04, -0.37] and -0.83 [-1.17, -0.39] | -0.49 / -0.58 at 100%; delta -0.62 [-1.17, -0.11], -0.69 [-1.12, +0.08] | **No** |
| **H1b** B tracks at 100% | needs rho_B > 0. Observed -0.56 (Holm p 0.26) and -0.62 (Holm p 0.26) | -0.49 / -0.58 (Holm p 0.41 / 0.37) | **No** |
| **H1c** B beats A at 100% (D-E3, GT#2) | delta rho_B - rho_A = -0.27 [-0.79, +0.03], rho_B = -0.62 | -0.21 [-0.86, +0.16] | **No** |

Claim rung (CLAIMS.md): **2**. Rung 3 needs H1a to pass; rung 1 needs H-AL to fail, and H-AL passed in Phase 1. "Tracks" is not claimed for any pipeline at any density. The raw rho_B at 100% has a bootstrap CI entirely below 0 ([-0.75, -0.34] GT#1; [-0.80, -0.27] GT#2) but the circular-shift p is 0.19 / 0.13, so the sign is not firmly established either; what is clear is that it is not positive.

## What the ladder shows

1. **The graph gets real structure at full density.** Mean degree of B's giant component: 2.8 / 3.3 / 5.0 / **10.9**. P_B (balance above the sign-shuffle null) rises from 0.03-0.09 below 100% to **0.19**. Camp recovery (balanced accuracy against the 58 supporter-subreddit labels) rises to **0.615** (0.52-0.55 below), with **51 of 53 weeks** above the 95% permutation null for B (B_bin 53, C1 52), against 21 of 53 at 5% and 39 at 20%. So the noise explanation is **supported for balance and camps**: with enough edges the signed graph is clearly balanced and aligned with the camps.
2. **That structure does not follow the truths.** At 100% the weekly series of A, B, B_bin and C1 are all correlated about -0.35 to -0.62 with both truths; B, B_bin and C1 are within 0.1 of each other (`levels.csv`). Better signs, richer weights or more edges give the same answer. A is less negative on GT#2 (-0.35) than B (-0.62), but the difference is not significant.
3. **Venue composition explains much, not all, of the negative sign.** At 100%, rho(P_B, share of r/politics) = +0.64, and the share correlates -0.72 / -0.76 with the truths (Phase 1). Partial rho given the share: B **-0.19 [-0.56, -0.05]** (GT#1) and **-0.26 [-0.63, 0.00]** (GT#2); C1 -0.17 [-0.55, -0.01] and -0.18 [-0.53, +0.07]; A -0.15 and +0.33 [-0.07, +0.58]. Raw correlations of about -0.6 shrink to about -0.2 under control and the upper CI ends touch 0, so the remaining negative association is small and borderline, not zero. Exploratory (`fig_ladder_partial_share_politics.png`); the share was chosen in Phase 1 from the same weeks, so these partials are not a confirmatory test.
4. **The turn from +0.1-0.2 at 5% to negative above it** goes together with P_B correlating positively with the r/politics share (+0.34 at 20%, +0.64 at 100%). That is consistent with composition, but it is a diagnostic, not a tested mechanism. The positive values at 1% and 5% were never distinguishable from 0.

## Checks and caveats

- **Anchor (P2.5, mandatory under D-E6a).** Encoder vs LLM at 5% on the same edges, 53 weeks: weekly A Spearman 0.995; B **0.64**; B_bin 0.56; C1 0.63 (27 odd weeks: B 0.37). **The encoder reproduces the LLM text score almost exactly but the LLM signed-network series only moderately.** This is the main weakness of every B and C1 result: encoder-based P_B is not an LLM-based P_B. It does not by itself undo H1: A, B, B_bin and C1 all give the same sign at 100%. At 5% the encoder and LLM rho are close but not equal (B: encoder +0.10 / +0.21, LLM -0.03 / +0.17; hollow markers in the figure), both inside noise. An LLM run at higher density is the check that would settle it; it is not feasible before the Monday deadline (LLM extraction ran at about 1 edge/s in Phase 1).
- **Heuristic optimality at 27k nodes is unverified** (annealing, R = 50 nulls, R = 5 rewire at full density). Best-of-10 spread was not run. State this in the limitations.
- **Operational notes.** The first full-density batches skipped four weeks because of a Windows line-ending glitch in a batch list; the coverage guard (commit `fffaf3c`) caught it, and those weeks were scored on 100% encoded edges (counts match the encoder log). Encoding of the even weeks was slow because it shared the CPU with the ladder (20 h for 53 weeks in total).
- **Fallback weeks first.** The odd-week results were produced and committed (b6242be) before the even weeks finished; the 53-week result confirms them, so nothing was selected by result.

## What this means for the paper

The answer to "is the network worth building?" at these densities is **no, not for measuring weekly polarization on this venue**. The network carries real group structure (camps recovered in nearly every week, balance rising with density), but its weekly summary does not follow the truths; it moves with which subreddit supplies the week's traffic, as Pipeline A does, with a small residual negative association left after controlling for composition. The remaining claims stand as in Phase 1: alignment exists but is small (H-AL), A's negative association is mostly composition (H-AN), and nothing beats persistence in forecasting (RQ4). Phase 3 (2017 replication, pooled weeks) would add power but cannot rescue H1 as pre-registered; it should be framed as a check on whether composition control changes the picture.
