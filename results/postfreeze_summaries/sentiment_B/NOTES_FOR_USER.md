# Sentiment-B: notes for the user

**Post-freeze, exploratory, not part of the frozen results.** GT package D:\SNA_gt\final, sha256
e298552ea126553b2fd09fd0e62a0a4d9494a4de0f0156c5699a4f7fad34fc6b. Nothing frozen was changed. B's code was not modified, nothing was
committed or deleted, and the B SQLite stores were not opened.

## What this is
Pipeline B with every step unchanged (same replies, graph, pair mean, scorer `rq3.run.signed_row`: 20 sign-shuffle nulls, 10 restarts, seed 0,
P_B = 1 - F/mean F_null). Only the reply labels are swapped for sentiment-derived ones. The mapping was fixed before any result: see PLAN.md.
PRIMARY = RoBERTa soft (cardiffnlp twitter-roberta-base-sentiment-latest: positive -> agree, neutral -> neutral, negative -> disagree).
VADER and toxicity (Detoxify original-small) are shown beside it.
Identity check: with B's own labels, the wrapper reproduces the RQ III P_B exactly (week 2016-03-07: llm_cont 0.0125456 and vader3 -0.0284188, equal
to the last digit).

## Where it runs and why
On the Windows/3090 host CPU (Josh, 2 Dec ~00:05). The 4080 has 32 threads, but its load average is about 17-19 (A labelling clients plus the
analysis queue), and it lacks vaderSentiment, detoxify, the models, the text and the GT. The Windows host has 16 logical threads at about 13% CPU,
and every input is local. GPUs are not used. Limits: at most 6 threads at BELOW_NORMAL, own memory under about 7.5 GB, and C: must keep more than
25 GB free. Intermediates are on D:.

## Coverage of the 28 Nov suite scores (checked 2 Dec ~00:45)
The suite scored a 30% hash-decile subsample, so every week is PARTIAL at every size:
| size | weeks fully covered / partial / none | share of edge-set replies |
|---|---|---|
| 5% | 0 / 53 / 0 | 30.0% (per week 28.9-31.2%) |
| 20% | 0 / 53 / 0 | 1.3% (the 5% and 20% samples are independent) |
| full (17 completed weeks) | 0 / 17 / 0 | 1.3% |
Rule: suite scores fill the replies they cover (fp32, 512 tokens). Every other reply is scored by this job. A week is scored only when 100% of its
edge-set replies have a score; partial weeks are never averaged (per week: coverage_suite_scores_per_week.csv; after the job: results/coverage.csv).

## Model settings and quantization (measured on the same 2,000 replies; reference = unquantized fp32, 512 tokens)
| setting | RoBERTa replies/s (6 threads) | class agreement | r of p_negative | toxicity replies/s | hard agreement | r of toxicity |
|---|---|---|---|---|---|---|
| fp32, 512 tokens | 21.9 | 1.000 | 1.000 | 16.9 | 1.000 | 1.000 |
| **fp32, 128 tokens (USED)** | 30.5 (2 x 3 threads: ~34) | 0.996 | 0.999 | 23.2 | 0.995 | 0.983 |
| int8 dynamic, all Linear layers | 73.8 | 0.638 | 0.884 | 45.3 | 0.946 | 0.839 |
| int8, feed-forward layers only | 44.4 | 0.623 | 0.887 | - | - | - |
**Quantization was NOT used**: torch dynamic int8 changed the labels too much (RoBERTa class agreement 62-64%). All new scores are fp32, truncated
to 128 tokens (about 9% of replies are longer than 128 tokens), sorted by length and batched. The reused suite scores are fp32 at 512 tokens.
Files: quant_check_roberta.json, quant_check_toxicity.json (D:\sentiment_B_e298552ea126).

## Time plan (fallback ladder step 3; hard stop for CPU work Fri 4 Dec 05:00 Cairo)
Estimated: RoBERTa 5% (432k replies) about 3.5 h; toxicity 5% about 4.6 h; toxicity 20% (2.6M) about 28 h. Graph scoring is about 135 s per 5% week
per core, so 5% plus 20% plus full-week scoring is about 12 h. RoBERTa at 20% therefore gets only what is left (likely a few weeks). Its weeks go in
priority order: the weeks with the final A 20% result first, then round-robin over event tiers (priority_20pct_weeks.csv). VADER covers every
size, including the completed full weeks. Toxicity covers 5% and 20%. RoBERTa and toxicity on full weeks: GPU only, after Fri 05:00, once
labelling has stopped AND the user confirms (not started by this job).
Stage order: RoBERTa 5% -> score 5% (RoBERTa and VADER soft; reliability seeds 0-4 for the primary) -> toxicity 5% -> score -> full weeks (VADER
arms + P_B on the same graphs) -> VADER 20% -> toxicity 20% -> score -> RoBERTa 20% by priority week -> leftover reliability seeds -> final
evaluation. An evaluation also runs after each stage (results/SUMMARY.md is preliminary until the final one).

## Status, stop, restart
- Status: `powershell -File results\sentiment_B_e298552ea126\status.ps1` (heartbeat D:\sentiment_B_e298552ea126\heartbeat.json, updated every
  60 s; log D:\sentiment_B_e298552ea126\logs\chain.log).
- Pause: create D:\sentiment_B_e298552ea126\PAUSE (delete it to resume). Stop: create D:\sentiment_B_e298552ea126\STOP (a STOP skips the final
  evaluation; to evaluate by hand: `D:\analysis_v3\.venv\Scripts\python.exe results\sentiment_B_e298552ea126\code\eval_sb.py`).
  Thread cap: D:\sentiment_B_e298552ea126\THREADS (now 4).
- Restart (resumable; finished outputs are skipped): `powershell -File results\sentiment_B_e298552ea126\launch.ps1`. Nothing restarts by itself
  after a reboot.
- Guards (every 10 min): B full labelling calls_per_s_10min and the 4080 A 20% rate. The baseline is the median of the last 6 readings (1 h); it
  resets when B moves to a new week. If either rate falls more than 5% below its baseline, new work pauses for 15 min. A runs on another machine,
  so for A this test pause happens at most once per 3 h; other A drops are only logged (changed 01:12 after a first pause caused by normal 4080
  fluctuation). If the rate stays low while paused, the drop is not caused by this job: the baseline is reset and work resumes. If it recovers
  while paused, the thread budget is cut by 2. Other python/R processes using CPU (for example the rq3_sub size test, which has priority) cut the
  budget to fit the spare capacity.

## Log
- 2026-12-02 ~00:45 plan fixed (PLAN.md); benchmarks and coverage done. 00:50 chain started. 01:00 the A guard paused it on a normal 4080
  dip (34.3 -> 32.5). 01:12 restarted with the median baseline and the 3-h A rule (resumable; no finished output lost).
- 01:22 B labelling fell to ~12-13 calls/s. Host CPU was 85-100%: this job (6 threads) plus Josh's new W-jobs and watchdog, started 01:21.
  Josh suspended one inference worker (pid 62608) at 01:26. With this job idle, B came back to 14.9 by 01:38.
- 01:38-01:42 restarted on Josh's instruction: 4 threads (THREADS file = 4; 2 inference processes x 2 threads), BELOW_NORMAL. The suspended
  chunk was killed (it is redone; resume-safe). B rule from Josh: fixed baseline ~15 calls/s; new work pauses 15 min when B < 14.2 on two
  consecutive 10-min checks. Josh's Windows watchdog (D:\SNA_final\_jobs) may also suspend processes.
- Effect of 4 threads (estimates): RoBERTa about 23 replies/s and toxicity about 17. Toxicity at 20% will NOT cover all 51 weeks before Fri
  05:00, and RoBERTa at 20% is unlikely to get any week. Toxicity at 20% now runs week by week in priority order, and each week is scored as soon
  as its labels are complete, so finished weeks are never lost at the cutoff. Raise the cap with `echo 6 > D:\sentiment_B_e298552ea126\THREADS`
  if B stays at 15 or more (read every minute).
