# Sentiment-B: plan, fixed before any result (written Wed 2 Dec 2026 ~00:35 Cairo)

**Post-freeze, exploratory, not part of the frozen results.** GT package D:\SNA_gt\final, table sha256
e298552ea126553b2fd09fd0e62a0a4d9494a4de0f0156c5699a4f7fad34fc6b (sha12 e298552ea126). No sentiment-B score had been correlated with any
ground truth when this was written.

## Where it runs
Windows/3090 host CPU (Josh, 2 Dec ~00:05): the 4080 has 32 threads but load average ~17-19 (A labelling clients + analysis queue) and lacks
vaderSentiment/detoxify, the models, the text and GT; the Windows host has 16 logical threads at ~13% CPU and every input is local
(processed text, D:\SNA_gt\hf_cache, D:\SNA_gt\tox_venv, GT package). GPUs are not touched (labelling until Fri 4 Dec 05:00).

## What changes and what does not
Everything in Pipeline B stays as it is: same reply sets (RQ III replies.parquet at 5% and 20%; full_replies_<week>.parquet for full weeks),
same fixed-topology weekly graph, same pair aggregation (mean), same scorer `rq3.run.signed_row` (frustration, 10 restarts, seed 0, 20
sign-shuffle nulls; P_B = 1 - F_obs / mean F_null), called unchanged from D:\analysis_v3\repo. Only the reply labels (p_agree, p_neutral,
p_disagree, f_agreement) are replaced by sentiment-derived ones, and the call uses arm "llm_cont" (soft) or "llm_bin" (hard), so the null
seeds are those of P_B itself. P_B reference = RQ III point__llm_cont (pre-registered score, old search). Paper score P_w is not computed
here (needs the improved solver; too costly on this CPU budget).

## Mapping (fixed)
| arm | p_agree | p_neutral | p_disagree | hard label |
|---|---|---|---|---|
| **rob_soft (PRIMARY)** / rob_hard | p_positive | p_neutral | p_negative | argmax |
| vader_soft / vader3 | max(c, 0) | 1 - abs(c) | max(-c, 0) | c >= +0.05 agree, c <= -0.05 disagree, else neutral (= existing vader3 arm, reused as is) |
| tox_soft / tox_hard | 1 - toxicity | 0 | toxicity | toxicity > 0.5 disagree, else agree |
c = VADER compound. Soft arms -> B's edge weight (p_agree - p_disagree)(1 - p_neutral): rob = (pos - neg)(1 - neu); vader = c * |c|;
tox = 1 - 2 tox. Hard arms -> +1 / 0 / -1 as llm_bin. The task brief wrote VADER's thresholds as > / <; the existing vader3 arm uses >= / <=
and is reused unchanged (differs only for compound exactly +-0.05).
PRIMARY = rob_soft. VADER and toxicity are shown beside it. No arm is chosen afterwards.

## Text and model settings
Text = body_clean (the text VADER and the 28 Nov suite used): 5% from D:\SNA_gt\tmp\sentiment_suite\text.parquet, 20% from
data/processed/edges_sampled/rate=0.2 (load_shared(0.2), as build_20pct.py), full weeks from data/processed/edges_clean (load_full).
The B SQLite stores are not opened (not needed: the text is in the processed parquet files).
Models from the local cache only (HF_HUB_OFFLINE=1). Reuse of the 28 Nov suite scores (hash deciles 0-2, fp32, 512 tokens) where they cover a reply.

## Scoring (as P_B, no new choices)
Final GT package via its manifest (primary gt2_vote_polarization, structure primary gt1_excess; all series as in RQ III evaluate_gt_pkg).
51 full weeks (partial 2015-12-28, 2016-12-26 excluded), Spearman on weekly levels (primary), first differences beside, one-sided circular-shift p
per correlation; plain and left-share + log-volume-controlled partial Spearman (rq124.partial_controls rule) with moving-block bootstrap CIs
(block 4, 5,000, seed 0); split-half reliability by thread (rq3.run draw stable_seed("split", week, seed), Spearman-Brown).
RQ I/III style on the SAME weeks per size: delta = rho(sentiment-B) - rho(P_B) and rho(sentiment-B) - rho(P_A) with paired block-bootstrap CI and
two-sided circular-shift p (stats2). Size effect: sentiment-B and P_B at 5% / 20% / full on the completed full weeks (descriptive).
RQ IV: one-week-ahead change of GT, expanding window (20 initial), A-only vs A + sentiment-B, DM-HLN one-sided, only with all 51 consecutive weeks.

Reliability seeds (revised 01:10, still before any result, for CPU time): 5% rob_soft seeds 0-4; the other arms seed 0 first, seeds 1-4 in
the leftover stage. 20%: tox_soft and rob_soft seed 0 on their weeks; others in leftovers as time allows. Counts are reported.
Model settings (from the 2,000-reply benchmark, before any result): fp32, 128 tokens, no quantization (int8 failed the agreement check).
