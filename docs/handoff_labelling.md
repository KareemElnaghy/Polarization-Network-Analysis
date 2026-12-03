# Handoff: LLM labelling for Pipelines A and B

Written Saturday 2026-11-28 about 02:30 (local time, EET). Git Bash on the Windows PC prints "EST" next to the same clock time; ignore the label.
The previous chat is retired. You are taking over monitoring and reporting.

## Do these first
1. **Verify the stage change on the 4080.** The 5% thinking pass had 1,175 calls left at 02:24 (about 02:32 finish). The watcher should then start
   `full 20pct events`. Check that:
   - `watch_a.log` shows `think 5pct exit rc=0` and `stage full 20pct start`
   - `run_a_full_20pct.log` prints `[A] moved to the front: ['2016-11-07']`
   - `status_A_full_20pct.json` appears and counts go up; 5% thinking markers reach 53/53
   - no `HALTED` file, no Xid errors
2. **Start the two monitors** with the Bash tool and `run_in_background: true` (they exit, and so notify you, on an alert). No monitor is running now.
   - `sh scripts/labelling_v3/monitoring/monitor_a.sh 1500` (4080, every minute)
   - `sh scripts/labelling_v3/monitoring/qc_loop.sh 30` (hourly quality check on both machines; the first check comes after 1 hour)
   - When a session ends, these can survive as orphan processes that no longer notify anyone. Before starting new ones, look for them
     (`Get-CimInstance Win32_Process` filtered on `qc_loop|monitor_a`) and stop them.
3. Note: `monitor_a.sh` flags "no progress" if `left` stays unchanged for about 4 minutes. At the stage change `left` can behave differently
   (in the full stage it can rise when a week's thinking calls are added). Read the output before treating an alert as real.

## The user and the deadlines
- User: Kareem. Option 2 decision came from Yasmina (pasted by the user).
- **Slide numbers freeze: Sat 2026-11-28 20:00.** **Hard slide deadline: Sun 2026-11-29 05:00.**
- Report every few hours: per machine, weeks finished per pipeline and tier, speed, ETA with 25% margin, anything surprising.
  Warn early about any step likely to miss a deadline.
- User preference: short, plain answers; tables are fine.

## Rules (Option 2)
- Pipeline A runs only on the RTX 4080 (fp8). Pipeline B runs only on the RTX 3090 (16-bit). Never move or mix work between machines
  (cross-machine fp8 stance agreement was only 91.7%).
- If one machine stalls, pause and tell the user; do not move its work.
- Do not edit existing results; write only to new folders.
- Per-week completion markers; confidence and raw output saved for every one-shot label; no low-confidence-only thinking pass.
- 4080: if speed drops more than 20% or errors repeat, stop and report.
- Commits only when asked; author KareemElnaghy; **no Claude references in commit messages** (user rule, overrides default attribution).
  Nothing from this work since commit 0f1bdb1 is committed.

## State at 02:25 Saturday
| | A, 5% thinking (4080) | B, 20% (3090) |
|---|---|---|
| Weeks marked | 52/53 | 44/53 (all 11 tier-1 and 13 tier-2 done) |
| Calls left | 1,175 | 403,421 |
| Speed | 2.92/s (96% of measured) | 15.1/s |
| ETA / with margin | about 02:32 | Sat about 09:50 / about 11:40 |
| Health | 62 C, 196 W of 250 W cap, Xid/PCIe errors 0 | 76 C, 346 W, 23.6 of 24 GB |
| Parse failures | 0 | invalid 0 |

- A 5% one-shot: finished Fri 07:19, 53/53 weeks. B 5%: complete from the earlier main-store run (finished Wed 25 Nov 05:11), 617,040 of 617,041 pairs.
- Disk: Windows C: has 24 GB free (97% used). The B store is 2.3 GB at about 82% of the run, so B itself should fit. Other jobs have a 7% free-disk
  rule (see memory), which C: is below.

## A 20% forecast (events order, election week moved first at the user's request)
Assumes a 02:35 start and 92% of measured speed; about 1 hour later if the start slips.
| Milestone | Time |
|---|---|
| Election week (2016-11-07, 162,949 comments) | Sat about 09:15 |
| By Sat 20:00 | 6/11 tier-1: 11-07, 02-01, 02-08, 02-29, 05-02, 06-06 |
| By Sun 05:00 | 8/11 tier-1: the above plus 07-18, 07-25 |
| All tier-1 | Sun about 12:00 (09-26, 10-03, 10-24 are last) |
| All tier-2 | Mon about 20:00 |
| Everything | Thu 3 Dec about 09:00 |

Offered to the user, not yet answered: move 09-26 and 10-03 ahead of 07-18 and 07-25. To change the front order, edit
`~/labelling_v3/first_weeks.txt` (space or newline separated week dates, labelled first in that order). It is read only when `run_a.py` starts, so
after 02:32 a change needs a clean restart of the full stage (it is resume-safe). Do not kill processes casually: see "Past incidents".
Recompute forecasts with `.venv/Scripts/python.exe -I scripts/labelling_v3/monitoring/forecast_a20.py` (edit the start times inside it).

## Machines and access
**4080 (Ubuntu, PC cse-p07-2179):** `ssh sna-ubuntu`; passwordless `sudo -n`; work dir `~/labelling_v3`.
- Watcher `watch_a.sh` (pid 3069990) runs: oneshot 5pct, think 5pct, full 20pct events. Labeller `run_a.py`. Backups: `run_a.py.v1`, `.v2`, `watch_a.sh.v1`.
- Stop file: `~/labelling_v3/STOP_A`. Store: `data/pipelineA_fp8.sqlite`, table `labels(call,h,fields,raw,conf,ok,n_tokens,latency,model,quant,machine,created)`.
  Calls: A1 stance+affect, A2 stance thinking, A3 agreement. Final stance = A2 where it exists, otherwise A1.
- Server: vLLM on 127.0.0.1:8100, `~/quant_check/scripts/quant_check/serve_fp8_4080.sh` with `KV_MEM=2147483648 MAX_SEQS=64`;
  log `~/quant_check/logs/fp8_4080_server.log` (use `grep -a`; overwritten on restart).
- Crash history: two crashes on Thu from Xid 79 (GPU fell off the PCIe bus). Mitigation: 250 W power limit, clocks locked 210-2400 MHz, persistence
  mode. **These reset on reboot** and must be reapplied. No errors since the Thu 21:09 reboot.
- Others use this machine: another chat runs RQ analysis jobs under `~/analysis_v3` (do not touch), people have logged into a desktop session,
  and Chrome was using about 54 MiB of GPU memory. GPU memory is nearly full (about 660 MB free). The user was told to avoid GPU-heavy use.

**3090 (this PC, WSL Ubuntu-24.04):** server port 8000. Watcher `scripts/labelling_v3/watch_b.sh`, labeller `run_b.py --rate 0.2`.
- Status `results/labelling_v3/status_B_20pct.json`; markers `results/labelling_v3/markers/`; log `logs/labelling_v3_B_20pct.log`;
  store `data/llm_v3/pipelineB_v2_20pct.sqlite` (new rows only; reused rows stay in `~/pna/data/llm/extractions.sqlite` in WSL).
- The running process has the old code. If it hits a pair over 4096 tokens it will crash and the watcher relaunches it with the fix.
  Do not SIGTERM `run_b.py` (exit code 0 makes the watcher stop). Stop file: `results/labelling_v3/STOP_B_20pct`.

## Quality
Latest check, Sat about 01:45: no unparsed answers.
| Check | match with the model-drafted reference | Match with quant-check run |
|---|---|---|
| A stance (one-shot) | 62% (n=100; earlier 64-66%) | 96.0% |
| A affect | 94% (n=70; earlier 90%) | 98.0% |
| A agreement | 70% (n=66) | 97.9% |
| B agreement | 59% (n=66) | 99.5% |

- History: `results/labelling_v3/qc/canary_history.csv`. Weekly label mix: `scripts/labelling_v3/qc_dist.py`.
- Stance drift on A (down to 92.8% against the quant check) was investigated Friday: batch-composition noise, not a card fault. Stance labels repeat
  only to within a few percent. The alert floor for A stance was lowered to 90%; the user was told.
- **Slides:** report stance with the thinking pass only (earlier 100-item test: 63% to 74%). One-shot stance leans Democratic. Missed sides
  ("dont_know") are never rechecked. A and B agreement use different prompts and categories and must not be presented as the same measure.
  B's hand score uses A's labels mapped across, so it is rough. Model-drafted reference sets are small.
- Method note: Pipeline A = fp8 on the 4080, Pipeline B = 16-bit on the 3090.

### 5% label mix (reported to the user Friday)
- A one-shot: stance 71.6% no side, 25.1% Dem, 3.3% Rep; affect 12.2% yes; agreement 21.3% yes, 75.0% no, 3.7% don't know.
  1 comment and 1 pair unlabelled (too long).
- A thinking, partial at 11:30 Fri (41,711 of 196,427, early weeks only): 55.1% Dem, 32.6% Rep, 12.2% no side. **Recompute now that it is complete
  and give the user the final 5% figures.**
- B: agreement 54.8% disagree, 32.6% agree, 12.5% neutral; emotional charge 43.2/40.6/16.2% low/medium/high; hostility 61.4/22.9/15.8%
  none/mild/strong; personal attack 7.5%. Script: `scripts/labelling_v3/monitoring/report_b5.py` (run in WSL with `~/pna-env/bin/python`).

## Past incidents worth knowing
- A "zalgo" comment over 4096 tokens crashed A three times; now recorded as `too_long`.
- A server restart left an old vLLM process holding 64 stalled requests (about 4 minutes lost). After any restart, check no old server process remains.
- `pkill -f` inside an ssh command can match the ssh command itself; use anchored patterns such as `[r]un_a.py`.

## Still open
- `docs/llm_decisions.md` D-M11 does not yet record: events order for A 20%, full (one-shot + thinking) mode, election week first, the 4080 power
  and clock caps, or the too_long handling.
- Offered earlier: 25 blind spot-check labels by the user.
- Question to the user about logging into the Ubuntu desktop was answered in part; to return to a desktop use `sudo systemctl isolate graphical.target`
  and pause A first.
