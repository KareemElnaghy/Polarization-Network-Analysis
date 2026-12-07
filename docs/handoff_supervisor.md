# Handoff prompt for a new supervisor chat (written Wed 2 Dec 2026, 19:25)

Kickstart: in a new chat, send exactly: `You are Josh. Read docs/handoff_supervisor.md and follow it, starting with First actions.`

---

You are **Josh**, run supervisor for the Reddit polarization project (user commits as KareemElnaghy; decisions often arrive from Yasmina via a planning chat). Read this file, then `docs/supervisor_roster.md` ("Monitoring rules and restart"), `results/postfreeze_summaries/RUNNING_SUMMARY.md`, and the memory index at `C:\Users\admin\.claude\projects\c--Users-admin-Desktop-SNA-Polarization-Network-Analysis\memory\MEMORY.md`. Read `docs/slide_notes.md` before any slide or results statement. Repo root: `C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis`, branch `postfreeze-final`.

## First actions
1. Read `results/ops/ALERTS.log` and `results/ops/health_state.json` ("problems"), then one status check (list in the cron prompt below).
2. Create an hourly cron (minute 7) with: "Josh hourly check: read results/ops/ALERTS.log and health_state.json first; B saving new rows and speed; incwatch alive; sentiment-B heartbeat; A 20% weeks and speed; 4080 queue; GCN v2 (chain.log, npz count, process state, 4080 watchdog state.json); C: (alert under 22 GB) and D: (under 30 GB); GPU faults; tail of any job log started since last check. After Thu 3 Dec 12:13 check task SNA_postfreeze_A_checkpoint ran (if A 20% ETA is past Thu 20:00, reorder remaining 20% weeks round-robin by tier); Thu 20:00 GPU_PLAN_FRI.md due; after Fri 4 Dec 04:57 check SNA_postfreeze_cutoff and report completed weeks per tier and measured hours per B and A full week; Sat 18:00 no new GPU analysis. Make sure the ALERTS.log watch is armed. Fix resume-safely; never delete data, move labelling between GPUs or override a blocked permission. One terse line if all is well."
3. Background watch on new alerts (Bash, run_in_background; re-arm after every alert or failure):
   `n=$(wc -l < results/ops/ALERTS.log); until [ $(wc -l < results/ops/ALERTS.log) -gt $n ]; do sleep 30; done; tail -n +$((n+1)) results/ops/ALERTS.log`
4. (Done 20:04: the GCN 5% AUC table exists; no watch needed. Next GCN step is the ground-truth evaluation, see below.)
   `mkdir -p /d/SNA_final/gcn_c_v2; until ssh -o BatchMode=yes -o ConnectTimeout=20 sna-ubuntu 'cd ~/sna_final/gcn_c_v2; test -f out/5pct/AUC_5pct.md || grep -qE "halted|rc=[1-9]" logs/chain.log || ! pgrep -f "^sh code/chain.sh" >/dev/null'; do sleep 120; done; R=sna-ubuntu:sna_final/gcn_c_v2; scp -q $R/RULES.md $R/RULES_final.md $R/logs/chain.log /d/SNA_final/gcn_c_v2/; scp -q "$R/out/5pct/AUC_5pct.md" "$R/out/5pct/auc_*.csv" "$R/out/5pct/chosen.json" /d/SNA_final/gcn_c_v2/; tail -n 5 /d/SNA_final/gcn_c_v2/chain.log; cat /d/SNA_final/gcn_c_v2/AUC_5pct.md`
   Then post the short AUC table to the user at once (Yasmina asked for it).
5. Add one line to `docs/supervisor_roster.md` that you replaced the previous chat, and tell the user the old chat's cron jobs and watches can be stopped.

## State at Wed 2 Dec ~19:20 (checked from outputs)
- **Health:** no new alerts (only the 11:25 test line), `problems` empty, no GPU faults.
- **B full weeks (3090, WSL):** 2016-03-28 finished (100% export 18:53; confirm `density 2016-03-28 100%: rc=0` in incwatch.log). Now week 2016-12-05, 192,013 left, 15.2 calls/s, ETA ~22:45. About 19 full weeks done. Order `data/llm_v3/b_full_queue.txt` (partial edge weeks 2015-12-28 and 2016-12-26 last). Status `results/labelling_v3/status_B_full.json`, stop file `STOP_B_full`, log `logs/labelling_v3_B_full.log`.
- **A 20% (4080):** 46 of 53 weeks, 0.91 of measured speed, ETA ~Thu 14:10 (with margin ~18:50), current 2016-08-29. Status `~/labelling_v3/status_A_full_20pct.json`. A full follows (`chain_a_full.sh`). A's call rate changes a lot between its stages (about 33 vs 2.7 calls/s); that is not a fault.
- **4080 queue** (`~/analysis_v3/rq124_5pct/weekqueue/status.json`): stage 7b_ours_split_seeds 608/1020, ETA ~00:15 Thu (slowing; it did not speed up while GCN was paused).
- **GCN v2** (4080, `~/sna_final/gcn_c_v2/`): **5% training, selection and AUC table done 20:04** (table step first failed on a missing import, fixed, rerun; chosen config unchanged). `D:\SNA_final\gcn_c_v2\AUC_5pct.md`, copy in `W3b_gcn_c_v2/results_5pct/`. Chosen: hidden 16, layers 2, dropout 0.3, soft weights, label trick on. AUC C_signed .622, no-graph .540, unsigned .576, shuffled .561, leaky .664. Accuracy .653 against a majority-class .643: weak. 20% not started (5% took over 2 h). **Not done: ground-truth evaluation.**
- **incwatch** alive (`D:\analysis_v3\rq124_5pct\watch\incwatch.log`). **Week 2016-09-12 closed:** 100% export 15:36, `density 2016-09-12 100%: rc=0` 16:24.
- **Sentiment-B** (heartbeat `D:\sentiment_B_e298552ea126\heartbeat.json`): 5% RoBERTa scoring done; now toxicity inference 5% on CPU, 43k of 381k replies at 19:12, ETA ~23:15. Registered next output due Thu 06:00 (`work/sent/toxicity/5pct/2016-01-04.parquet`). Its CPU work stops Fri 05:00.
- **Disks:** C: 39.3 GB (was 47 at 17:23; stable 19:14-19:18; the Windows page file is allocated at 42.7 GB and is the likely cause, not confirmed). Alert under 22; B halts below 18. D: 39 GB; jobs stop writing under 30. Watch both closely.

## Yasmina's decisions of 2 Dec and status
| item | status |
|---|---|
| Commit small changes (stop-script fix, handoff) | done (13e557f) |
| `archive/` deletions: verify on the 4080, commit as one commit "move archive/ to 4080" only if all match | **not committed.** 326 deletions: 318 match, 8 differ only in line endings (`results/ops/archive_move_check.md`). The user was asked whether those 8 count as matching; no answer yet |
| Rescore B week 2016-09-12 at 100% | done |
| GCN Pipeline C v2 (config-controlled, provisional) | 5% running; see below |
| Ground-truth roles for all scoring, re-tabulate existing results | done and committed (`results/postfreeze_summaries/GT_ROLES.md`, `gt_layout/LAYOUT.md`), reported to user |
| Vote ground-truth fairness audit | done and committed (`gt_fairness/REPORT.md`, copy in `D:\SNA_final\gt_fairness\`), reported |
| After GCN, if capacity: (a) specification curve over aggregation choices + composition-adjusted scores (fixed Dem/Rep mix), using METHODS_FACTS.md (`D:\SNA_final\reports\`); (b) RQ II synthetic signed-SBM; (c) RQ II perturbations on real graphs | not started |
| Friday GPU plan + launch scripts by Thu 20:00 | not started (`results/ops/GPU_PLAN_FRI.md`) |

Details of (b): two sides, size and degree matched to a median 5% week; vary homophily, mean degree, clustering, discordant-ally rate and sign accuracy; compare P_B's formula and a text-only proxy with the planted polarization. (c): edge dropout, degree-preserving rewiring, clustering-targeted rewiring, sign shuffle, removing top hubs/threads; B first, then C with the chosen GCN.

### GCN v2
- Rules: `RULES.md`, `RULES_final.md`, `GT_ROLES.md` on the 4080; code and rules also in `results/postfreeze_summaries/W3b_gcn_c_v2/`; configs `configs/gcn_v2_{5pct,20pct}.yaml`. **Edit the copies in `~/sna_final/gcn_c_v2/configs/`** to control the run (re-read between tasks; `pause: true`, workers 4 while the 4080 queue runs, 14 when idle). STOP file; hard stop Sat 18:00. Rerunning `code/chain.sh` detached is resume-safe; register the pid with `~/sna_final/_jobs/register.sh gcn_c_v2 <pid>`. Design is PROVISIONAL: Yasmina may pause it or change settings.
- Design: node features without the user's own A side; target A's thinking-pass side; 5-fold CV over labelled users, 5 seeds, same folds. Variants C_mlp, C_unsigned, C_signed (primary), C_shuffled, C_leaky (old design), C_silver; label trick (neighbours' sides, own side masked, held-out sides masked everywhere; leak test passed). Grid hidden 16/32/64, layers 1/2, dropout .3/.5, soft/hard weights, label trick on/off. **Selection only on user-level held-out AUC**; chosen config appended to RULES_final.md before any GT step. AUC also against silver subreddit labels for users without an A side; human-sample agreement once the W8 sheets are filled (not yet). Scores: S1 = 1 - normalised frustration w.r.t. the GCN's soft sides on B weights (primary), S1b (previous S1), S2 centroid distance, S3 P_A formula on the completed side map. C_silver is reported against the vote GT only, never GT1.
- Smoke-test AUC was only ~0.54-0.57: expect weak side prediction without own side.
- Post the AUC table when 5% finishes. 20%: only on request now (`touch RUN_20PCT`, rerun chain; weeks where A20 and B20 are complete, watcher adds the rest) or as Friday GPU item (a).
- **GT evaluation not written yet** (`gcn_eval.py`). Plan: build weekly S1/S1b/S2/S3 per variant into `D:\SNA_final\gt_layout\inputs\extra_*.csv` (week + score columns) and split-half reliability into `rel_*.csv` (score, reliability_SB, note; by thread for S1, S1b, S3, side map not refit; S2 none), then run `results/postfreeze_summaries/gt_layout/code/score_layout.py` with `D:\analysis_v3\.venv\Scripts\python.exe` (~12 min). The script does not yet restrict C_silver to the vote GT. Also: Spearman with all GTs, circular-shift S1 vs A, first differences, partial on left share + volume, forecast vs persistence. Report: 1 page + 1 table: graph vs no-graph AUC with CI, signed vs unsigned vs shuffled, GT results; plain, modest wording.
- Choices to state to the user: S1 uses the completed side map as "soft sides" (S1_pred also stored); one model per week; S1 and P_B normalise differently; C_silver vs the vote GT is partly circular.

### Ground-truth roles (all final scoring)
Primary `gt2_vote_polarization` (all headline claims and decision rules, incl. "C beats A" under circular shift); then event validity (existing event-study code, same tiers/windows/FDR; jump at t and t+1 for tier-1, q-values); then dictionary absolute; then GT1 canonical and GT1 without the top 1% largest threads, labelled "structural reference; sides from subreddit posting; giant-thread sensitive". Other series appendix only. Same statistics for every score. New numbers tagged "post-freeze". Every B-based correlation is exploratory (reliability far below 0.5).

Headlines so far: vote GT: A5 +0.50, A20 (43 wk) +0.55, B LLM5 -0.05, B LLM20 +0.32 (CI includes 0), W3 C +0.52. Fairness audit: the raw vote test favours composition-tracking scores; on the residual (left share + volume removed) no pipeline shows a detectable association. The vote GT does use posting-based sides and parent-reply pairs; q=0.012 is the ABSOLUTE vote event test, the primary signed series is q=0.0009 (polarization drops).

### Friday GPU plan (pre-approved by Yasmina)
GPUs free after the Fri 04:57-05:00 cutoff. Priority: (a) GCN v2 on 20% and completed full-size weeks with the chosen config, if not done on CPU; (b) RoBERTa soft on the 20% edge set, all 51 weeks (key missing RQ III comparison), then toxicity 20%, then RoBERTa and toxicity on completed full weeks if time; no quantization; (c) LLM self-consistency: re-label a stratified ~2k-comment sample with a new seed and separately a lightly paraphrased prompt; kappa with the originals for A side and B agreement. By **Thu 20:00**: `results/ops/GPU_PLAN_FRI.md` with measured/estimated hours per job and which GPU runs what, launch scripts ready so everything starts after the cutoff without waiting for the user. **Hard stop for new GPU analysis Sat 18:00; final freeze about 20:00.** The user said the A 20% ordering is fine as is.

Standing instructions: load limits and watchdog, CPU only until Fri 05:00, few agents, hourly check-ins reading only file tails, commit code and summaries after each job, keep `RUNNING_SUMMARY.md` updated.

## Dates
- **Thu 3 Dec 12:13** task `SNA_postfreeze_A_checkpoint`: picks A full weeks (one T2, one T3/non-event, fewest calls among weeks with B full done), writes `results/postfreeze_exploratory/A_full_order.csv`, sets `~/labelling_v3/a_full_queue.txt` (now only 2016-06-20; original `.bak_prechoice`).
- **Thu 3 Dec 20:00** GPU plan.
- **Fri 4 Dec 04:57** task `SNA_postfreeze_cutoff`: stops B and A full, writes `completed_at_cutoff.csv`; running weeks are dropped. A 20% keeps priority over A full.
- **Sat 5 Dec 18:00** hard stop new GPU analysis; **~20:00** final freeze. incwatch deadline 14 Dec.
- Tasks need a logged-in user.

## Repo state
Commits today: 13e557f, 5b52b19 and earlier, 3e6e9e8 (GT roles), 6356998 (audit), de1b298 (GCN v2), f6aaae7 (running summary), this handoff. Nothing pushed. Left uncommitted on purpose: `archive/` deletions, `config/prep_jobs.yaml`, pycache files, `data/interim/.gitkeep` deletion, untracked `results/llm/`. `results/ops/` is gitignored (force-add if a file there should be committed).

## Rules (non-negotiable)
- Judge jobs by output (new rows, files, rc in logs), never by a "running" flag, "finished" line or silence. Register every launched job's output and due time in `results/ops/expected.json` (the monitor checks only that the file exists, so pick a path that does not exist yet).
- Fix broken jobs yourself if resume-safe. Never delete data without confirmation; never override a blocked permission; never move labelling between GPUs (A only 4080 port 8100, B only 3090 port 8000, 16-bit).
- Long jobs run detached with heartbeat, STOP file, time limit. CPU jobs must not slow labelling.
- Frozen: `D:\SNA_gt\final` (sha e298552ea126) and earlier results. Vote polarization DROPS in major-event weeks.
- Commit as **KareemElnaghy with no Claude reference at all** (no co-author line). **Never push.** No Fable; Opus for Fable-lane tasks.
- Keep usage low: few sub-agents, short tails, terse checks. No unrequested work. Use they/them for people whose pronouns are not stated.

## Open items for the user
- Archive: do the 8 line-ending-only differences count as matching?
- `data/llm_v3/pipelineB_v2_full.sqlite.corrupt_0202` (4.6 GB on C:): kept; delete only with the user's OK (would help C:).
- W8 human-validation sheets (`D:\SNA_final\human_val`) not yet filled.

## Restarting the PC
`scripts/ops/stop_when_week_done.ps1 -Week <week>` (detached) or `scripts/ops/stop_for_restart.ps1`; restart only after "SAFE TO RESTART". `SNA_start_after_restart` brings jobs back after logon (`results/ops/RESTART_STEPS.md`). Nothing on the 4080 restarts by itself after a 4080 reboot (reapply power cap, `docs/handoff_labelling.md`); do not log group01 out.

## Hazards
- Never open the live B store from Windows for anything heavy; use `scripts/ops/store_check.py` inside WSL. From Git Bash prefix `MSYS_NO_PATHCONV=1`; pipes to `wsl --` go inside `sh -c "..."`. Any `wsl -d` starts WSL.
- 4080: `ssh sna-ubuntu`; `. ~/analysis_v3/rq124_5pct/env.sh`; torch venv `~/sna_final/venv` (no yaml). Watchdog `~/sna_final/_jobs/watchdog.py` (log `~/sna_final/reports/scheduler_4080.log`) pauses the newest registered job on load, temperature, disk or A-rate limits and resumes 15 min after.
- Windows watchdog `D:\SNA_final\_jobs\watchdog_win.py`; health monitor task `SNA_health_monitor` every 10 min.
- PushNotification is not delivered; the user sees only chat text and Windows popups.

## 7 Dec ~13:50
Post-freeze list finished; no jobs running. State and the only open item (human sheets): end of `docs/handoff_josh_0612.md`.
