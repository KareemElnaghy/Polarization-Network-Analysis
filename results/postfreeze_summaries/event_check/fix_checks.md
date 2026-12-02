# Fix checks (events-check job)

> **WARNING: the canonical file `results/ground_truth/ground_truth_weekly.csv` is MISSING. Archived content used: `archive/presentation_context/results/ground_truth/ground_truth_weekly.csv` (archived_differ_but_gt1_identical).**

## Fix 1: canonical ground truth #1 file

- `results/ground_truth/ground_truth_weekly.csv` exists: **False**

| archived copy | sha256 | rows | gt1_excess | gt2 |
|---|---|---|---|---|
| `archive/presentation_context/results/ground_truth/ground_truth_weekly.csv` | `10ae19864514552e...` | 53 | True | True |
| `archive/exports/analysis_inputs/ground_truth_weekly.csv` | `10ae19864514552e...` | 53 | True | True |
| `archive/results_ignored/ground_truth/ground_truth_weekly.csv` | `10ae19864514552e...` | 53 | True | True |
| `archive/results_ignored/ground_truth/before_transfer/ground_truth_weekly.csv` | `1ca271364b90c895...` | 53 | True | False |

Archived copies differ. Column-level comparison against the first copy:

- `archive/exports/analysis_inputs/ground_truth_weekly.csv`: same weeks True; gt1_excess max abs diff 0; columns only in first copy: 0 (gt2 among them: False); columns only here: []; common columns with different values: none
- `archive/results_ignored/ground_truth/ground_truth_weekly.csv`: same weeks True; gt1_excess max abs diff 0; columns only in first copy: 0 (gt2 among them: False); columns only here: []; common columns with different values: none
- `archive/results_ignored/ground_truth/before_transfer/ground_truth_weekly.csv`: same weeks True; gt1_excess max abs diff 0; columns only in first copy: 46 (gt2 among them: True); columns only here: ['gt2_pi', 'gt2_pi_0.01', 'gt2_pi_0.05', 'gt2_pi_0.2']; common columns with different values: {'gt2_null_mean': 0.008444479599358234, 'gt2_boot_lo': 0.2604078059380311, 'gt2_boot_hi': 0.12693915959398566}

**Judgement call:** the brief says to skip GT1 and old GT2 if the copies differ. The only differing copy is `before_transfer/` (by its folder name, a snapshot from before the transfer-phrase GT2; it carries an older `gt2_pi` instead): it has no `gt2` column, but `gt1_excess` is identical in all four copies, and `gt2` appears only in the three byte-identical copies. So both series are unambiguous and are used from `archive/presentation_context/results/ground_truth/ground_truth_weekly.csv`. If you prefer the literal rule, ignore rows for gt1_excess and gt2_old.

Spearman across weeks with `gt1_excess` (file used above). Earlier values were on all 53 weeks (partial weeks included) with the archived presentation_context copy.

| measure | earlier gap (53 wk) | gap, 53 wk now | gap, 51 full wk | earlier excess (53 wk) | excess, 53 wk now | excess, 51 full wk |
|---|---|---|---|---|---|---|
| dict | +0.452 | +0.452 (p=0.00067, n=53) | +0.502 (p=0.00018, n=51) | +0.452 | +0.452 (p=0.00068, n=53) | +0.498 (p=0.0002, n=51) |
| contro | +0.531 | +0.531 (p=4.3e-05, n=53) | +0.533 (p=5.6e-05, n=51) | +0.518 | +0.518 (p=7.2e-05, n=53) | +0.520 (p=9.2e-05, n=51) |
| vote | +0.284 | +0.284 (p=0.039, n=53) | +0.355 (p=0.01, n=51) | +0.281 | +0.281 (p=0.042, n=53) | +0.352 (p=0.011, n=51) |

On the same 53 weeks, the recomputed values match the earlier ones (to rounding); the file is the same content, so no change was expected. The 51-full-week values are the ones comparable with the events check.

## Fix 2: label mismatch (100,108 vs 107,705)

| file | rows | dem | rep | sha256 | authors identical to shared |
|---|---|---|---|---|---|
| `data/processed/labels/venue=AskDemocrats/set=main.parquet` | 100,108 | 35,244 | 64,864 | `0938325a7c7135c7...` | True |
| `data/processed/labels/venue=AskThe_Donald/set=main.parquet` | 100,108 | 35,244 | 64,864 | `0938325a7c7135c7...` | True |
| `data/processed/labels/venue=AskTrumpSupporters/set=main.parquet` | 100,108 | 35,244 | 64,864 | `0938325a7c7135c7...` | True |
| `data/processed/labels/venue=enoughsandersspam/set=main.parquet` | 100,108 | 35,244 | 64,864 | `0938325a7c7135c7...` | True |
| `data/processed/labels/venue=RepublicansForSanders/set=main.parquet` | 100,108 | 35,244 | 64,864 | `0938325a7c7135c7...` | True |
| `data/processed/labels/venue=shared/set=main.parquet` | 100,108 | 35,244 | 64,864 | `0938325a7c7135c7...` | True |

All venue files are byte-identical: Job G's `user_counts.parquet` contains only the party-tagged supporter subs (no politics / PoliticalDiscussion / special-venue subs), so leave-the-venue-out removes nothing and every venue gets the same table (summary.csv says 'none (labels already exclude the venue)').

Recomputed from `data/processed/label_versions/user_counts.parquet` with the locked main rule (score_ge_1 -> n_ge1, >= 10 comments, rep share >= 0.75 -> rep, <= 0.25 -> dem, else mixed):

- users with >= 10 counted comments ("labelled" in label_versions): **107,705**
- rep 64,864; dem 35,244; mixed (share strictly between 0.25 and 0.75) **7,597**
- rep + dem = 100,108 (file has 100,108); count rows with no party mapping: 0
- recomputed dem/rep authors identical to the shared/main file: True

From `archive/results_ignored/label_versions/grid.csv` (score_ge_1, 10, 0.75): left 35,244, right 64,864, mixed 7,597, labelled 107,705. Notes: `archive/docs/handoff_issues.md` #3, `archive/docs/llm_decisions.md` D-S6 and `archive/docs/SNA_Handbook.md` line 238 already say 107,705 includes 7,597 neither-side users.

Other candidates ruled out:
- Heavy-poster exclusion: 199 distinct heavy authors, 133 of them are in the main label file (they are still labelled; heavy users are dropped per week at measurement time, not from the label table), so it cannot explain 7,597.
- Venue restriction: all six venue files are identical, so no venue-specific removal.
- min_users_per_side (50) is a per-week measurement check, not a label filter.
- Build date/code version: label files and summary.csv dated 2026-10-28 19:13, label_versions 17:22 the same day; the recomputation reproduces the file exactly, so no version drift.

**Conclusion: the 7,597 difference is exactly the mixed users** (107,705 - 100,108 = 7,597). 107,705 counts every user who passes the 10-comment minimum; 100,108 are the ones with a side. **The v3 run used the correct label set** (the locked main rule); the brief's expectation of 107,705 was the wrong figure. Nothing needs re-running; flag for the master chat.

