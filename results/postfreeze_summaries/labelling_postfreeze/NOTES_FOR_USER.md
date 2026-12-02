# Post-freeze, exploratory: scheduled jobs and plan (written Tue 1 Dec 2026 ~23:40)

Everything here is tagged post-freeze, exploratory. Frozen ground truths and earlier results are untouched.

## Detached jobs (Windows Task Scheduler, survive the chat closing)
| Task | When (Cairo) | What |
|---|---|---|
| SNA_postfreeze_A_checkpoint | Thu 3 Dec 12:13 | picks the A full weeks (rule below), writes A_full_order.csv, sets ~/labelling_v3/a_full_queue.txt on the 4080, notes the A 20% projected finish in A_full_plan.md |
| SNA_postfreeze_cutoff | Fri 4 Dec 04:57 | touches STOP_B_full and STOP_A, writes completed_at_cutoff.csv (completed weeks with tiers) |

Check: `Get-ScheduledTask SNA_postfreeze_* | Get-ScheduledTaskInfo` in PowerShell (NextRunTime, LastRunTime, LastTaskResult 0 = ok); cutoff log: results/postfreeze_exploratory/cutoff_run.log.
Tasks run only while the user account is logged in (a missed run starts at the next logon). A Windows restart logs out: after a restart the tasks stay registered but need a login to fire.
To cancel: `Unregister-ScheduledTask SNA_postfreeze_cutoff -Confirm:$false` (or touch nothing and the run proceeds).
A week still running at the cutoff is dropped (no marker, not scored).

## B full order
data/llm_v3/b_full_queue.txt (order table: B_full_order.csv, seed 20261201, tier round-robin). Partial edge weeks 2015-12-28 and 2016-12-26 are last (scoring set = the 51 full weeks).

## A full
Rule: one T2 week and one T3-or-non-event week among weeks with B full finished (partial weeks excluded); in each group the week with the fewest A full calls. Calls per week: A_full_calls_per_week.txt. A 20% has priority; A full starts only after it finishes.
Provisional queue now holds one week (T2); the checkpoint will fill the T3/non-event week and may change the T2 one if a smaller T2 week is finished by then.
If A_full_plan.md says the A 20% finish is past Thu 20:00, the remaining 20% weeks should be reordered round-robin by tier (not automated; needs a restart of run_a_full, resume-safe).
