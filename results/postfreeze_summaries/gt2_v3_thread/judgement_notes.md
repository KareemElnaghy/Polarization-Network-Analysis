## Plain reading

- **dict: about half survives.**
  - Within threads, the gap is 0.47× the main gap on the full data and 0.43× on the 20% sample.
  - The sign is the same in 44 of 53 weeks, and the weekly series track each other closely (Spearman +0.85).
  - Weeks outside the null fall from 32 to 18, and the mean z falls from +2.6 to +1.3.
  - So roughly half of the main dict gap comes from *which* threads each side replies in, and half from how people reply inside the same thread. The main result is partly thread composition, but it does not vanish. The share is similar in both halves of the year (ratio 0.45 for January–June, 0.53 for July–December).
- **contro: no conclusion from the ratio.**
  - The main contro gap is already near zero on average (0.00012, mean z +0.14). The ratio of 0.30 is a ratio of two near-zero numbers, so it carries no meaning.
  - Week by week, the within-thread and main gaps move together (Spearman +0.89), but the sign flips in 7 of 53 weeks. In the pilot week 2016-09-26, for example, the main gap is −0.0067 and the within-thread gap is +0.0003.
  - Contro stays a near-null measure on average.
- **vote: survives.**
  - The within-thread gap is 0.81× the main gap (0.84× on the 20% sample), with the same sign in 52 of 53 weeks.
  - It is outside the null in 48 weeks (46 in the main run), with a mean z of −4.6 (−5.6 in the main run).
  - Thread composition does not drive it.
- **Counts.**
  - Full data: no week has a direction type under 200 replies. The smallest type averages about 4,500 replies (minimum 466), and each week uses about 1,830 threads on average (minimum 250).
  - 20% sample: one week has a direction type under 200, the partial week 2015-12-28 (minimum 91).

## Check A in plain words

- **dict is driven mainly by one side.** The L half (L→R minus L→L) is positive in 49 of 53 weeks and averages about 7 times the R half. The R half is positive in only 32 weeks.
- **contro hides an asymmetry.** The two halves have opposite signs and nearly cancel:
  - L users' replies to R are *less* often controversial than their replies to L (negative in 47 weeks).
  - R users' replies to L are *more* often controversial (positive in 39 weeks).
  - The near-zero contro gap is therefore a net of two opposite one-sided effects, not an absence of difference.
- **vote is mutual.** Both halves are negative in about 50 of 53 weeks.

In all three measures, the two halves are only weakly correlated across weeks (Spearman +0.15 to +0.19, all n.s.).

## Check B in plain words

**The dictionary gap rests on a small set of words**, though not a single one:
- **Two generic words carry about a third.** "people" (18%) and "wrong" (14%) together account for about 32% of the pooled gap.
- **Six entries make up half.** Removing the top 5 leaves 52% of the gap; removing the top 10 leaves 31%.
- **The other strong positive contributors are topical:** muslims/muslim, isis, terrorists, violence, gun, crime, rape, constitution, amendment.
- **Negative contributors are words used *less* across sides than within them:** profanity (damn, fucking, shit) and party or camp names (democrats, democratic, democrat, liberals, liberal, progressives, dems).
- **Pooled vs weekly gap.** The pooled gap (0.00175) is larger than the mean of the weekly gaps (0.00126), because pooling gives busy weeks more weight.

## Judgement calls

1. **Governor.** On the user's instruction, `config/prep_jobs.yaml` `load_guard.min_free_disk_percent` was changed from 10 to 7. The backup is `config/prep_jobs.yaml.bak_gt2`. Nothing else changed: the file is byte-identical apart from that value, with its CRLF endings kept. C: had 58 GB free throughout the run.
2. **Threads.** A thread is a `link_id` within one week and one data version (full or 20%). Threads that span weeks are split by week, as in the main run.
3. **Demeaning is done per measure.** A thread counts if it has at least 2 labelled replies with a valid value for that measure. The dict rate is undefined for replies with no tokens, so the dict unit is slightly smaller than the contro/vote unit (about 55.6k vs 56.1k replies per week).
4. **Same unit as the main run.** The reply set, labels, heavy-poster exclusion, direction types, tokeniser and active-author counts are copied from `gt2lib.analyse_week`. The pilot confirmed this: the plain (not demeaned) gap reproduced the main run exactly in all 9 pilot cells.
5. **Null and bootstrap.** Both use the main run's `null_and_boot`:
   - 100 permutations of side among the week's labelled users, with group sizes fixed.
   - 200 user-bootstrap draws, each weighting a reply by how often its author was drawn.
   - The demeaned values are fixed; thread means are not recomputed inside bootstrap draws, which is a small approximation.
   - The seed key is "thread:"+week, so these permutations are independent of the main run's.
   - z = excess / null sd, and "outside the null" means |z| > 2.
   - Shuffled gaps were near zero: in the pilot, the null mean was at most 0.10 null sd from 0.
6. **Weeks.** All 53 weeks are used, including the two partial ones, to match the main run's tables.
7. **20% sample.** "Wednesday 14:00 Cairo" was read as 2026-12-02, because the brief arrived on Thursday 2026-11-26. The full run finished at 11:23 on 2026-11-26, so the 20% sample ran. It is compared with the main run's `results/gt2_v3/s20/weekly.csv`. The 5% sample was skipped, as instructed.
8. **Check B attribution.** Words are dictionary entries; a wildcard entry collects every token it matches. A token that matches both an exact entry and a prefix counts for the exact entry. Rates are pooled over the 53 weeks of the 20% sample, using replies with at least one token. "Top k removed" drops the k entries with the largest contributions in the gap's direction.

## Draft paragraph: Within-thread robustness

> Because the cross-side gap could reflect which threads each side replies in rather than how they reply to each other, we recomputed it within threads. For each week and measure, we subtracted each thread's mean, taken over its labelled replies, from every labelled reply in that thread, keeping threads with at least two such replies. We then computed the four direction-type means and the gap ((L→R − L→L) + (R→L − R→R))/2 on the demeaned values. Significance came from 100 permutations of side labels among the week's labelled users, which leave the thread means unchanged, and intervals from 200 user-bootstrap draws. Threads were split by week. The vote-based gap was essentially unchanged: 81% of its original size, the same sign in 52 of 53 weeks, and outside the null in 48 weeks. The dictionary gap kept its sign but halved (47%; outside the null in 18 weeks rather than 32). The controversy gap was near zero both before and after.
