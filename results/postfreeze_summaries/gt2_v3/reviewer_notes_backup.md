### Reviewer notes (added by hand after the run; a re-run of run.py regenerates this file without them)

- **Heavy posters removed = 0 is expected, not a bug.** `edges_clean` was built by `src/prep_jobs/jobs/clean_edges_and_sampling.py`, which already drops every reply whose author or target sent more than 500 replies that week (lines 207-234). The GT1-style rule was still applied here, but nothing was left for it to remove.
- **Self-replies = 0.** Presumably also removed when the edge table was built. Not traced in the code; harmless for these measures.
- **vLLM proxy.** The whole job took about 11 minutes, so there was only one 10-minute reading (the baseline, 2,283 tokens/s) and no later reading to compare against. The cut rule never had a chance to fire, and the job finished before the 5% labelling run would have been affected for long.
- **5% sample:** 34 of 53 weeks have at least one direction count under 200 (often R->R), so treat its weekly values as noisy. Its weekly gaps correlate only moderately with the full data (Spearman 0.42-0.52). The 20% sample has 1 low-count week and correlates 0.45-0.73 with the full data.
- **Partial weeks** are included in every Spearman figure in section 4.
- **Controversy measure:** the same-side and cross-side means are almost identical over the year (0.0926 vs 0.0927). Weeks outside the null split both ways (12 above, 14 below). Read it as a time-varying signal, not as a stable cross-side effect.
- **Vote measure:** cross-side replies score about 27% lower per active author than same-side replies (1.77e-4 vs 2.43e-4). This is the most consistent of the three measures (46 of 53 weeks outside the null, all below).
