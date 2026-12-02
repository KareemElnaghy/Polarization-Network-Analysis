# Status, Wed 2 Dec 2026 ~01:25 Cairo (post-freeze, exploratory)

Written by the supervisor ("Josh") chat. Everything below was checked live at 01:20 unless marked otherwise.

## Machines
- C: 40 GB free. D: 46 GB free (under the 50 GB stop rule of the overnight directive, so bulk writes go to the 4080; see SCHEDULER_LOG.md).
- 4080: up 3 d 10 h, load average 17 (32 cores), 22 GB of 61 GB RAM used, GPU 61 C, no GPU faults, power cap in place.
- Windows/3090 host: 16 logical cores, about 13-28% CPU, 26 GB RAM free; the 3090 labelling clients and the sentiment job run here.

## Labelling
- **A, 20% stage (4080):** 38 of 53 weeks done. Speed 0.88 of the measured value. Measured ETA 35.7 h (44.7 h with the 20% margin): about Thu 3 Dec 13:00, or up to Thu evening. The week now running is 2016-05-09.
- **B, full weeks (3090):** 16 full weeks finished (11 tier-1, 5 tier-2); 2016-07-11 finished Wed 00:07. Now on 2016-10-17 (tier 2): 157k calls left at 14.4 calls/s, about 3.0 h. Measured hours per finished week: 2016-02-29 to 2016-07-04 were 2.8 to 3.9 h each (finish times 01:00, 05:01, 08:08, 10:54, 13:44 on 1 Dec, then 07-11 at 00:07 on 2 Dec after the C: pause). Round-robin order is in force (T2, T3, non-event); 2015-12-28 and 2016-12-26 are the last two entries of the queue file.
- **A full:** not started (waits for A 20%). The A full queue file on the 4080 now holds one week, 2016-06-20 (tier 2, 229,171 calls, the smallest of the finished tier-2 weeks). The Thu 12:13 checkpoint adds one tier-3 or non-event week.
- **Detached processes (Windows Task Scheduler, verified Ready):** SNA_postfreeze_A_checkpoint, next run Thu 3 Dec 12:13; SNA_postfreeze_cutoff, next run Fri 4 Dec 04:57. LastTaskResult 267011 means "has not run yet". Both were registered by the labelling supervisor, they are not chat timers. Partial edge weeks were moved to the end of the B queue (confirmed in data/llm_v3/b_full_queue.txt).

## Sentiment-B job (Windows CPU, detached, running)
- Folder results/sentiment_B_e298552ea126/ (heartbeat D:\sentiment_B_e298552ea126\heartbeat.json). Primary is RoBERTa soft; VADER and toxicity alongside.
- Coverage of the 28 Nov suite scores: partial everywhere. 5%: 0 of 53 weeks complete, 30.0% of replies scored. 20%: 0 of 53, 1.3%. Full: 0 of 17 completed weeks, 1.3%. The job recomputes missing replies and scores only fully covered weeks. After its first pass, 5 weeks at 5% are fully covered for RoBERTa.
- Plain int8 quantization failed its check (class agreement 64%), so it is not used.
- First preliminary numbers (01:12, not final): P_B with VADER labels or LLM labels still show little agreement with the vote GT at 5% (rho about -0.08 to +0.02); at 20% P_B[llm] reaches +0.30 to +0.32 and P_B[vader3] -0.12. No RoBERTa-based row yet. It paused once on a normal 4080 dip and was restarted at 01:12; no finished output was lost.

## Size-vs-luck test (rq3_sub, finished, SUB_FINISHED present)
Question: do 5%-sized draws of the 20% data reproduce the 5% result? The score is delta = rho(P_B with LLM labels) minus rho(P_B with VADER), against the primary vote GT, weekly levels.
1. 30 draws of 5%-sized subsamples of the 20% data average delta +0.09 (5-95% range -0.14 to +0.30); the real 5% run gave -0.10 and the real 20% run +0.42.
2. The real 20% value is above every one of the 30 draws (0% of draws reach it), and 10%-sized draws (15 draws) average +0.16 with only 7% reaching it.
3. So the 20% gain is bigger than what 5%-sized and 10%-sized subsamples of the same data produce: it is not just a lucky 5%-sized draw, and sample size explains part of it (delta rises from about +0.09 at 5% size to +0.16 at 10% size).
4. The real 5% run (-0.10) sits at the low end of its draws, within the draw-to-draw spread (sd 0.14).
5. Caveat: the draws are subsamples of one 20% sample and share threads, so they underestimate independent-sample spread; and the thread-segregation GT shows no such gain (mean delta -0.10 to -0.17 at 5-10% size, real 20% -0.28).
Source: D:\analysis_v3\rq3_sub\SIZE_TEST.md (generated 1 Dec 07:12) and FIRST_SUMMARY.md.
