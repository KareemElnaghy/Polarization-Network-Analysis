# Ground-truth roles for all final scoring (A, B, every C variant, sentiment baselines; 5% and 20%)

Set by Yasmina, Wed 2 Dec 2026, post-freeze. Written before any Pipeline C v2 ground-truth step. All newly computed numbers are tagged
"post-freeze". The frozen package (e298552ea126) is not modified.

1. **PRIMARY: `gt2_vote_polarization`.** All headline claims and the pre-registered decision rules (including "C beats A" under the circular-shift
   test) use this one only.
2. **SECOND CHECK, event validity:** every pipeline score goes through the existing event-study code exactly as it was run for the ground truths:
   same events and tiers, same windows, same FDR correction. Reported per score: the jump at the event week and at the week after for tier-1
   events, with q-values. Question: does the score react to the big 2016 events the way the vote and dictionary measures do?
3. **SECONDARY:** the dictionary measure, absolute version.
4. **STRUCTURAL REFERENCE, with caveats:** GT1 (`gt1_excess`) in two versions: canonical, and with the top 1% largest threads removed
   (pre-specified here; no other trimming level). Label in every table: "structural reference; sides from subreddit posting; giant-thread sensitive".
- Other series (controversy, cross-side, modularity, other GT1 variants): appendix only.

**Same set for every score:** Spearman on levels with block-bootstrap CI; split-half reliability; circular-shift test against A; first
differences; partial correlation on left share + log volume. **Table order:** primary, events, secondary, structural reference.

**Applied to existing results too:** the frozen 5% RQ I/III/IV results and the sentiment-B table are re-tabulated in this layout (existing numbers
reused; only the event check and the trimmed GT1 are new).

C_silver is reported against the primary (vote) GT only, never GT1. Note: the vote GT's sides also come from party-tagged subreddit posting
(W2 METHODS_FACTS item 4), so that comparison is partly circular as well.

## Trimming rule for the second GT1 version (written Wed 2 Dec before it was computed)
Per week, in GT1's venue (r/politics + r/PoliticalDiscussion), thread size = number of distinct users who commented in the thread that week
(all users, before any label or heavy-poster filter). The ceil(1% x number of threads) largest threads are removed (ties: more comments first,
then thread id). GT1 (thread-weighted variant b, same labels, heavy-poster rule, 200 shuffles, seed 0) is then recomputed. The untrimmed
recomputation must reproduce the package's `gt1_excess`.

## Event family for pipeline scores
Event functions are taken verbatim from `scripts/crossside/csanalysis.py` (seed 20161108, 10,000 draws, fresh generator per series, tier-1 weeks,
51-week calendar; jump = value at t or t+1 minus the mean of t-2 and t-1). Benjamini-Hochberg family = all complete (51-week) pipeline scores in
the table x 3 tests, separately for "all weeks" and "without the election week". A score with missing weeks gets no event test.
