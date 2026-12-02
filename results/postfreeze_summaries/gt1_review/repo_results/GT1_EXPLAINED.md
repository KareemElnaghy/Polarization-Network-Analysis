# Ground truth #1 (GT1), explained

Sources read: `src/ground_truth/dissimilarity.py`, `src/ground_truth/leave_out_estimator.py`, `src/gt_runs/{cells,labels,config,gt1_robust,gt1_panel,transfer,fix_options}.py`, `config/gt_runs.yaml`, `config/labels.yaml`, the job snapshot `archive/runs/gt1_dissimilarity/snapshot/src/prep_jobs/jobs/gt1_dissimilarity.py` and its `NOTES.md`, `archive/results_ignored/ground_truth/summary.md`, `archive/docs/SNA_Handbook.md`, `results/event_check/`.

## In one paragraph

GT1 measures **how separately the two camps (Democrat-leaning and Republican-leaning users) spread over threads** in a given week. It is a **segregation** measure, not a language measure: it never looks at what anyone writes. If Democrats and Republicans are spread over the week's threads in the same proportions, GT1 is about 0; if they never comment in the same thread, it is 1. Because random chance alone already gives a positive value, the published number is the **excess over a shuffled-label baseline** (`gt1_excess`).

## What one weekly value measures

- **Unit: users in threads.** A thread is a Reddit post (`link_id`). A user counts **once per thread** they commented in that week, however many comments they wrote there. Comments, words and phrases do not enter the calculation.
- **Formula** (Duncan dissimilarity index): with `d_t`, `r_t` = number of distinct labelled Democrat / Republican users in thread `t`, and `D`, `R` their totals over all threads (summed over thread-user pairs),
  `observed = 0.5 * sum_t | d_t/D - r_t/R |`.
- An equivalent reading (shown in this review, see REPORT.md): with `n_t = d_t + r_t`, `p_t = r_t/n_t` (Republican share in thread `t`) and `P` the overall Republican share,
  `observed = sum_t (n_t / N) * |p_t - P| / (2 P (1-P))`.
  So GT1 is already **a per-thread imbalance (how far each thread's mix is from the week's mix), averaged over threads with weights proportional to the thread's number of labelled users**. This is what makes a "thread-weighted" variant well defined (Step 2).

## Is it a leave-out estimator?

**No.** The leave-out estimator (Gentzkow, Shapiro and Taddy 2019) in `src/ground_truth/leave_out_estimator.py` belongs to **GT2** (language partisanship over phrases). GT1 uses `src/ground_truth/dissimilarity.py`. The only "leave-out" element in GT1 is in the **labels**: a user's side for a venue is computed after removing that venue's own comments ("leave-the-venue-out", `src/gt_runs/labels.py::posting_sides`), so measuring inside r/politics never uses r/politics to decide who is a Democrat or Republican.

## The null and the excess

- Small samples make the index positive even with no segregation (a thread with 3 users can never mirror a 60/40 mix exactly).
- Null: the side labels are **shuffled across users** (same number of Democrats and Republicans, each user keeps all their threads), and the index is recomputed. `n_perm = 200`, `seed = 0` (`config/gt_runs.yaml: gt1.n_perm`).
- `null_mean` = mean of the 200 shuffled values, `null_sd` their SD, and **`excess = observed - null_mean`**. `gt1_excess` in the weekly file is this excess.

## Inputs, labels, venue

- **Data:** `data/processed/thread_user/week=<week>/part.parquet` (one row per subreddit x thread x author per week, comments after the cleaning exclusions).
- **Venue (main series):** "shared" = r/politics + r/PoliticalDiscussion. Five special one-subreddit venues are also computed but are mostly too small (`low_n`).
- **Labels (main set, `config/labels.yaml`):** posting-based. A user is Republican if at least 75% of their counted comments (count version `score_ge_1`, comments with score >= 1) in party-tagged supporter subreddits are on the Republican side, Democrat if at most 25%, with at least 10 such comments; mixed users get no label. Computed leaving the venue out (above). Sanders supporters count as Democrats. The exact list of party-tagged subreddits lives in the label-versions job (Job G); I did not re-read it.
- **Exclusions:** heavy posters (more than 500 replies sent in that week, `data/processed/labels/heavy_posters.parquet`) are removed. A week with fewer than 50 labelled users on either side is NaN (`low_n`); this never happens for the shared venue.
- **Samples:** the same index restricted to the sampled threads at rates 1%, 5%, 20% (`data/processed/edges_sampled/sampled_threads.parquet`).
- **Gold labels** (self-declared votes) are also run on the full week as a check (rho 0.85 with the main series).

## Files and columns it writes

1. Job `gt1_dissimilarity` writes `results/ground_truth/gt1_weekly.parquet` with one row per cell (week x venue x label set x sample): `week_start, venue, label_set, sample, n_dem, n_rep, n_threads, n_threads_both, observed, null_mean, null_sd, excess, low_n`. Per-week JSON work files survive in `archive/runs/gt1_dissimilarity/work/`.
2. Job `gt_summary` copies the main/shared cells into `results/ground_truth/ground_truth_weekly.csv`: `gt1_excess` (full week), `gt1_excess_0.01`, `gt1_excess_0.05`, `gt1_excess_0.2` (samples), plus `n_dem`, `n_rep`, `low_n` and the GT2 columns.

## The weekly series

- 53 weeks, Mondays 2015-12-28 to 2016-12-26 (the first and last are partial weeks; the events check uses the 51 full weeks).
- `gt1_excess`: mean 0.174, range 0.109 to 0.246; about 7,800 Democrats and 5,600 Republicans per week (medians); the null check passes (one-shuffle excess averages 0.0006).
- Reliability: split-half 0.86 to 0.93 (sources differ); full vs 5% sample rho 0.72, vs 20% 0.89, vs 1% 0.38.

## Known issues

1. **Drop in the week of 2016-06-27.** `gt1_excess` falls from about 0.21 (spring) to about 0.15 (0.187 on 06-20, 0.147 on 06-27, 0.132 on 07-04). The best single mean shift in the series is at 06-27 (0.207 before, 0.146 after). It survives fixed panels of the same users, balanced sides and reweighting to the before-composition (`results/gt1_panel`, per `archive/docs/SNA_Handbook.md`), so it is not just who participates. Republican users fall that week (n_rep 4,306, from 5,018 the week before). **Its cause is not determined**: no tier-1 event is in that week and nothing I read explains it.
2. **No reaction to events.** In the events check (`results/event_check/analysis_tables.md`), tier-1 event weeks vs other weeks: +0.03 SD, p = 0.93 (random placements), p = 0.90 (circular shifts); local jump +0.00 SD (p = 0.87); t+1 jump +0.06 SD (p = 0.48); the same without the election week. The 06-27 jump is the most negative of 49 weeks (-1.64 SD).
3. **Mostly composition and slow trend.** Composition variables (share of comments in r/politics, new-user share, rep/dem ratio) explain R^2 0.79 (0.62 leave-one-out); month dummies alone 0.80.
4. **Missing canonical file.** `results/ground_truth/` does not exist in the working tree, so `results/ground_truth/ground_truth_weekly.csv` and `gt1_weekly.parquet` are missing. Four archived copies of the CSV exist; see `archive_copies_check.md`. **The GT1 columns are identical in all four**; one copy (`before_transfer`) differs only in its GT2 columns. I did not find an archived `gt1_weekly.parquet`; the per-week work JSONs in `archive/runs/gt1_dissimilarity/work/` hold the same per-cell values.

## What I could not determine

- Why the 2016-06-27 drop happens.
- The exact party-tagged subreddit list behind the labels (not re-read).
- Why `results/ground_truth/` is missing from the working tree (deleted, moved to archive, or never restored); git history was not searched.
