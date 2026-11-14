# Phase 2 report (CP2): the density ladder

Date: 2026-11-14. Branch `llm_implementation`, pre-registration `prereg-final-v1` (D-E5/D-E6, D-E6a).
**Every number below carries the label: deviation: encoder failed G-ENC check 1 (D-E6a).** Signs and scores at all four densities come from the frozen E3 distilled encoder (sha256 `42829001…`), not the LLM.

**Weeks.** All four densities are evaluated on the **27 odd-numbered ISO weeks** (26 odd weeks of 2016 plus 2015-W53), the pre-registered fallback (D-E6 §D, SPEC A8.5), fixed before any result. The even weeks were still being encoded when this was written; they are an optional extension, and nothing here was chosen by result. Statistics: Spearman rho, circular-shift p, 4-week block bootstrap (2,000 draws), Holm over the two truths. With 27 weeks the intervals are wide (about ±0.4).

Files: `results/llm/final/ladder/odd_weeks/` (`h1_tests.json`, `levels.csv`, `coverage_degree_camps.csv`, `fig_ladder.png`, `fig_ladder_partial_share_politics.png`). Code: `scripts/final/density_ladder.py`, `ladder_stats.py --weeks odd`, `ladder_figure.py`.

## Verdict

**H1 does not pass. Denser graphs did not make the signed network track polarization.**

| Test | Result | Pass? |
|---|---|---|
| **H1a** trend over 1 / 5 / 20 / 100% | rho_B(GT#1): +0.02, +0.13, -0.08, **-0.49**. rho_B(GT#2): +0.26, +0.11, -0.17, **-0.58**. Spearman(density, rho_B) = -0.8 / -1.0. rho(100%) - rho(5%) = -0.62 [-1.17, -0.11] (GT#1), -0.69 [-1.12, +0.08] (GT#2) | **No** (both truths) |
| **H1b** B tracks truth at 100% | rho_B > 0 required. Observed -0.49 (Holm p 0.41) and -0.58 (Holm p 0.37) | **No** |
| **H1c** B beats A at 100% (D-E3 rule, GT#2) | delta rho_B - rho_A = -0.21 [-0.86, +0.16], rho_B = -0.58 | **No** |

Claim rung (CLAIMS.md): **2**. Rung 3 needs H1a to pass; rung 1 needs H-AL to fail, and H-AL passed in Phase 1. "Tracks" is not claimed for any pipeline at any density.

## What the ladder does show

1. **The graph gets real structure at full density, but it is not the structure the truths measure.** Mean degree of B's giant component: 2.8 / 3.3 / 5.0 / **10.8**. P_B (balance above the sign-shuffle null) is 0.09 / 0.03 / 0.03 / **0.18**. Camp recovery (balanced accuracy against the 58 supporter-subreddit labels) rises to **0.61** at 100% (0.53-0.55 below), and the number of weeks above the 95% permutation null goes from 14 of 27 (5%) to **25 of 27** (B; B_bin 27, C1 26). So the noise explanation is **supported for balance and camps**: with enough edges the graph is clearly signed-balanced and aligned with the camps.
2. **That structure does not move with the truths.** The weekly P_B series correlates negatively with both truths at 100%. Pipelines A, B, B_bin and C1 all land at about -0.4 to -0.6 on both truths; none beats another (the full table is in `levels.csv`). Better signs, richer weights or more edges give the same answer.
3. **The negative sign is venue composition.** At 100%, rho(P_B, share of r/politics) = +0.67, and the share correlates -0.72 / -0.76 with the truths (Phase 1). Partial rho given the share: B **-0.06** (GT#1) and **-0.18** (GT#2), both CIs spanning 0 ([-0.68, +0.25] and [-0.73, +0.26]); A -0.13 and +0.15. Under composition control the 100% values are indistinguishable from 0 (`fig_ladder_partial_share_politics.png`, exploratory).
4. **The turn from +0.1 at 5% to negative above it** goes together with P_B correlating positively with the r/politics share (+0.34 at 20%, +0.67 at 100%) and with the partial rho falling to about 0. That is consistent with composition, but it is a diagnostic, not a tested mechanism. The positive 5% values were never distinguishable from 0 (p 0.44-0.59 on these weeks).

## Checks and caveats

- **Anchor (P2.5, mandatory under D-E6a).** Encoder vs LLM at 5% on the same edges, odd weeks: weekly A Spearman 0.993; B 0.37; B_bin 0.29; C1 0.54 (53-week values 0.99 / 0.64 / 0.56 / 0.63). **The encoder reproduces the LLM text score almost exactly but the LLM signed-network series only loosely.** This is the main weakness of every B and C1 result: encoder-based P_B is not an LLM-based P_B. It does not by itself undo H1: A, B, B_bin and C1 all give the same sign at 100%. At 5% the encoder and LLM rho are close but not equal (53 weeks, B: encoder +0.10 / +0.21, LLM -0.03 / +0.17; hollow markers in the figure), both inside noise. It keeps every result labelled, and an LLM run at higher density is the check that would settle it.
- **Statistical power is low.** 27 weeks; H1b's one-sided power is small, and the CIs for rho_B at 100% run from about -0.8 to 0. "Does not track" means "no evidence of tracking", not "proven absent". The negative rho_B(GT#1) CI at 100% excludes 0 only barely and is composition-driven.
- **Heuristic optimality at 27k nodes is unverified** (annealing, R = 50 nulls, R = 5 rewire at full density). Best-of-10 spread was not run. State this in the limitations.
- **The odd-week fallback, not 53 weeks.** A 53-week run on the even weeks will be added if it finishes before the deadline (see STATUS.md).
- **Operational note.** The first full-density batches skipped four weeks because of a Windows line-ending glitch in a batch list; the coverage guard (commit `fffaf3c`) caught it, and the final run scored them on 100% encoded edges (counts match the encoder log).

## What this means for the paper

The answer to "is the network worth building?" at these densities is **no, not for measuring weekly polarization on this venue**. The network carries real group structure (camps recovered, balance rising with density), but its weekly summary does not follow the truths and, like Pipeline A, is dominated by which subreddit supplies the week's traffic. The remaining claims stand as in Phase 1: alignment exists but is small (H-AL), A's negative association is mostly composition (H-AN), and nothing beats persistence in forecasting (RQ4). Phase 3 (2017 replication, pooled weeks) would add power but cannot rescue H1 as pre-registered; it should be framed as a check on whether composition control changes the picture.
