# W6 log (post-freeze, exploratory)
- ~02:10 RULES.md written. Overnight launch never happened (the worker script w6_timescale.py was left empty and the waiting step never fired).
- 10:40 script rewritten and timed: weekly 2016-01-04 5% F_obs reproduces the weekly run (76.88 vs 76.8).
- 10:45 launched with DEVIATIONS from RULES forced by the 12:15 deadline: R=3 null shuffles (not 20), one process, own deadline.
- 10:51 restarted (resume-safe) with order: 5% monthly, 20% monthly, 5% biweekly, 5% monthly split halves, then 20% biweekly / biweekly halves; deadline 11:48. Cells not reached are listed in REPORT.md.
- 11:28 watchdog paused W6 (pid 41300); process stopped 11:33 to free the single slot for W4; 11:37-11:39 missing 20% month computed; 11:40 analysis + report. Biweekly P_B and all P_B split halves not reached.
