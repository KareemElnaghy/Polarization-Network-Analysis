# GT1 review and thread-weighted within-thread variant: REPORT

Exploratory. Nothing existing was modified; no freeze file; no choice of ground truth is made here.

## Plain-language summary

1. **What GT1 is.** GT1 is a **segregation** measure, not a language measure. It is the Duncan dissimilarity index of how labelled Democrat-leaning and Republican-leaning users spread over the week's threads in r/politics + r/PoliticalDiscussion. Users count once per thread, and the published number is the excess over a shuffled-label null (`gt1_excess`). It does **not** use the leave-out estimator; that belongs to GT2. Its only leave-out element is that user labels are computed leaving the venue out. Details are in `GT1_EXPLAINED.md`.
2. **Archived copies.** The canonical `results/ground_truth/ground_truth_weekly.csv` is missing. Three of the four archived copies are byte-identical. The fourth (`before_transfer`) differs only in its GT2 columns. All GT1 columns are identical in all four (`archive_copies_check.md`).
3. **Does a within-thread, thread-weighted version exist for GT1?** Yes, but not in the "language difference inside each thread" sense, because GT1 measures no language. What carries over exactly is the thread weighting. GT1 can be rewritten as
   `GT1 = sum_t (n_t/N) * |p_t - P| / (2P(1-P))`.
   Here `p_t` is the Republican share among the thread's labelled users, `P` is the week's share, and `n_t` is the thread's number of labelled users. So GT1 is **already** a per-thread imbalance combined with weights proportional to thread size (option b). The variants keep the per-thread imbalance and change only the weights: (a) equal, (b) size (= GT1), (c) square root of size, (d) size capped at the week's 95th percentile. There is also an extra sensitivity (a2): equal weights over threads with at least 2 labelled users. Thread effects do **not** cancel here, because the thread-level imbalance *is* the signal. A language within-thread version would be a GT2 variant, and one already exists in `scripts/gt2_v3_thread/`.
4. **Results:** see "Results" below (filled in from the run).

## Judgement calls

- **Size = labelled users per thread**, not comments or tokens, because that is what GT1's estimator counts. `n_comments` is reported but not used for weighting.
- **P is recomputed for each shuffle.** Under a user-level shuffle the Republican share of thread-user pairs changes, because users enter different numbers of threads. GT1 recomputes R and D in the same way. Without this, (b) would not equal GT1 under the null.
- **Null = GT1's exact null.** Same user ordering, `default_rng(0)` and `rng.permutation(side)`, with 200 permutations per week (GT1's `n_perm`). So (b) must reproduce the archived GT1 value, null mean and excess. A synthetic self-test gave a difference of exactly 0.0, and `reproduction_check.csv` checks this against the archived per-week work files.
- **Cap (d)** is the 95th percentile of `n_t` within each week, not across the year.
- **Top-thread shares:** the share of the observed value (Σ w_t s_t) from the top 1% / top 10% of threads ranked by contribution (`top1pct_share`, `top10pct_share`). The same shares with threads ranked by size are in `*_size_share`.
- **Filters are GT1's:** shared venue, main labels, heavy posters removed, at least 50 users per side. Partial weeks (2015-12-28, 2016-12-26) are kept in the CSVs (`partial` column) and left out of the event tests, as in `scripts/event_check/`.
- **Event tests:** code copied from `scripts/event_check/analysis.py` (same seed 20161108, 10,000 draws, events file, tier-1 weeks, 51-week calendar). Each series gets a fresh rng so every series sees the same draws. The no-election variant also runs test 3 (the original ran tests 1 and 2 only). BH q is computed within this review's family (main series × tier-1 × all weeks × 3 tests). It is not comparable with the earlier family.
- **Comparison reference:** `gt1_excess` from `archive/presentation_context/results/ground_truth/ground_truth_weekly.csv` (all four copies are identical for GT1). Because `gt1_excess` is positive in every week, the same-sign share of levels says little. I also report the same-sign share of week-to-week changes.
- **Run order:** full data first (GT1 costs about 5 s per week), then the 20% and 5% samples.
- **Launcher:** `scripts/gt2_v3/launch.py` was not reused because it starts at IDLE priority. `scripts/gt1_review/launch.py` is the same design at BELOW_NORMAL.
- **Disk threshold:** "free disk above 25 GB" uses decimal GB, as the Governor does. The Governor's percentage rule is `min_free_disk_percent: 7` (config/prep_jobs.yaml).

## Results

(pending run)

## What to decide next (not decided here)

(pending run)
