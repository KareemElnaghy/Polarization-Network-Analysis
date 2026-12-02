# Is the vote ground truth a fair test for both a text and a structure pipeline?

Post-freeze, exploratory. Wed 2 Dec 2026. Rules written before computing (RULES.md). Ground-truth package e298552ea126, unchanged. 51 weeks;
brackets are 95% moving-block bootstrap intervals. Every B score has split-half reliability far below 0.5, so B results are exploratory.

## Verdict

**The raw level test on the vote ground truth favours scores that follow who is posting.** A (+0.50) and C (+0.52) follow weekly left share
closely (rho -0.89); after removing left share and volume from the vote ground truth, both fall to about zero. No pipeline, A, B or C, shows a
detectable association with what remains. So A's lead over B on the raw test (not significant under the circular-shift test either, p 0.22-0.57 for
B LLM) should not be read as A measuring polarization better, and the audit does not show that B measures it better.

| check | favours | in one line |
|---|---|---|
| 1. Inputs | neutral between A and B | No LLM or text in the ground truth; it does use posting-based sides and parent-reply pairs |
| 2. Composition | **A (and C)** | A's advantage disappears on the residual ground truth |
| 3. Sensitivity to structure | neutral | No W4 structure descriptor survives multiple-testing correction |
| 4. Mechanism | neutral | The gap contrasts replies across and within sides; either pipeline would need sides to separate them |
| 5. Events | neutral | The ground truth reacts to tier-1 events; neither A nor B (LLM) does |

## 1. Inputs

| | vote ground truth | A (text) | B (LLM, P_B) | C (GCN) |
|---|---|---|---|---|
| Comment text / LLM labels | no | comment and parent text; LLM stance, affect, agreement | parent and reply text; LLM agreement probabilities | A-derived features and targets, B weights |
| Votes (score) | **yes** (score per distinct active author of the subreddit) | no | no | no |
| User side labels | **yes** (posting in party-tagged supporter subreddits) | no (side inferred from text) | no | from A's text sides (C_silver: posting sides) |
| Parent-reply pairs | **yes** | parent text as context | **yes** (the signed network) | **yes** |

Code: ground truth `scripts/gt2_v4/v4lib.py` (columns 111, vote per active author ~128-130, heavy posters 110 and 178-183, side arrays
~292-301), side labels `data/processed/labels/venue=shared/set=main.parquet`; A `src/algorithms/pipeline_a/chowdhury.py`; B `rq3/core.py`
(topology ~63-94, pair weights ~97-102, signed score ~127-153). The premise "no side labels and no reply edges" holds only for the LLM part: sides
and reply pairs are used. C_silver shares its side definition with the ground truth and is partly circular.

## 2. Composition

Vote ground truth vs weekly left share: -0.63 [-0.81, -0.37] in levels, -0.45 [-0.68, -0.27] in first differences. Vs log reply volume:
-0.10 [-0.46, +0.18] and -0.00. The two controls explain 40% of its rank variance. Residual = what they do not explain.

| score | raw rho | residual rho [95% CI] | A 5% minus score: raw, residual |
|---|---|---|---|
| A 5% | +0.50 | -0.01 [-0.32, +0.36] | |
| A 20% (43 weeks) | +0.55 | +0.08 [-0.29, +0.37] | |
| C signed GCN (W3) 5% | +0.52 | +0.02 [-0.27, +0.39] | -0.02, -0.02 |
| B LLM 5% | -0.05 | +0.01 [-0.26, +0.24] | +0.55, -0.02 |
| B LLM 20% | +0.32 | +0.24 [-0.11, +0.45] | +0.18, -0.25 |
| B LLM binary signs 20% | +0.30 | +0.27 [-0.03, +0.47] | +0.20, -0.28 |
| B VADER signs 20% | -0.12 | -0.02 [-0.26, +0.19] | +0.62, +0.01 |

The pre-set rule ("raw test favours composition-tracking scores": A's raw advantage falls to zero or below, or under a quarter) is met for 8 of
9 five- and twenty-percent B-type scores. The exception is B RoBERTa hard 5% (+0.49 to +0.19). None of the residual differences is
distinguishable from zero. Limit: if a real change in polarization moves together with who is posting, the residual removes it too.

## 3. Does the ground truth respond to interaction structure?

W4 weekly descriptors (cross-side disagreement share, side homophily, discordant-ally share, density, clustering). **Their sides and signs come
from A's 5% stance labels**, so they are not independent of A. "Discordant-ally share" = negative share of within-side replies.

- Levels, raw: strongest are discordant-ally share (-0.39 at 5%, -0.61 at 20%) and clustering at 20% (-0.47). On the residual these fall to
  -0.08, -0.27 and -0.07.
- First differences: side homophily +0.37 / +0.40 (5%, raw / residual) and +0.28 / +0.32 (20%).
- Cross-side disagreement share shows little association anywhere (-0.25 to +0.05).
- Smallest corrected q over the whole family is 0.27: nothing survives.

The audit finds no clear evidence that the vote ground truth responds to these structure measures. That is a limit of it as a test of B.

## 4. Mechanism: replies across sides vs within sides

Gap = mean vote of cross-side replies minus within-side replies; the primary measure is minus the (shuffle-adjusted) gap.

| sides used | replies per week (median) | cross share of gap variance | cross part vs primary: levels, changes | within part vs primary: levels, changes |
|---|---|---|---|---|
| ground-truth labels | 56,023 | 93% | -0.50, -0.20 | +0.07, +0.69 |
| silver (strict subreddit rule) | 8,087 | 53% | -0.51, -0.24 | +0.17, +0.51 |

The split with ground-truth labels reproduces the package gap exactly. The slow level of the measure follows how cross-side replies are voted;
week-to-week changes follow the within-side part. The two parts move together (rho 0.78). Both are properties of who replies to whom across
sides, so a pipeline with good sides and reply edges could in principle capture them. B has the edges but no sides.

## 5. Events (external check)

Tier-1 events, final event table: the primary signed series moves toward less polarization in the event week (+0.60 SD on the gap, p 0.0001,
q 0.0009; without the election week q 0.046). The q = 0.012 figure belongs to the **absolute** vote version (-0.46 SD; without the election
week q 0.15). This supports the ground truth independently of both pipelines. A, B (LLM) and C do not react to the same events; the only
pipeline reaction is B with VADER signs at 20%, in the week after (q 0.029).

## What to write

Report the raw correlation together with the composition-adjusted one. State that on the vote ground truth, A's and C's agreement is largely
shared with weekly left share, and that no pipeline is shown to track the remainder.
