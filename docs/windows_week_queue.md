# Windows PC queue, week of 29 Nov (extra work while the user is away)

| Job | What it answers | Started | Rough duration |
|---|---|---|---|
| Sample-size draws (RQ III, exploratory D20): 15 draws of half the 20% data (10%-sized), then 20 more 5%-sized draws | Does the 20% "better signs help" result come from sample size or draw luck? (first batch: 10 draws of 5% size) | Sun 20:59, 8 workers, below normal | about 2 days (estimate from the first batch's speed) |

- Script: `D:/analysis_v3/rq3_sub/run_week.sh`. Frozen scorer, same seeds, resumable.
- Progress log: `D:/analysis_v3/rq3_sub/LOG_week.txt` (hourly). Results table: `D:/analysis_v3/rq3_sub/SIZE_TEST.md` (every 2 h).
- It stops itself if network labelling on this PC stays under 12 calls/s for 30 min, or D: has under 20 GB free.
- Stop: create the file `D:/analysis_v3/rq3_sub/STOP_SUB`. Resume: start the script again.
- Uses our pre-registered score with the old search (as the earlier draws did), so it is comparable with them, not with the better-search results.

Also running on this PC: network labelling of full weeks (3090) and the result watcher. Analysis queue on the 4080: `~/analysis_v3/rq124_5pct/weekqueue/` (about until Thursday).

**Finished Tue 1 Dec 07:11** (all draws; results in SIZE_TEST.md).
