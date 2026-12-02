# Label-free structural check: weekly reply-network modularity (exploratory, not frozen)

## Pre-set rules (written 2026-11-28 before any modularity result was computed; not changed afterwards)

1. **Series.**
   - **M1 (primary):** excess modularity of the label-free weekly reply network. All users, no side labels.
   - **M2 (secondary):** the same on the labelled-only subgraph, the unit used by every other series.
   - The only question is whether either reacts to tier-1 events.
2. **Tests.** The same weekly and daily tests as `scripts/crossside_v2/` and `scripts/event_check/`:
   - Weekly: tier-1 vs other weeks (circular and random-placement permutation tests), local jump and t+1 jump against the placebo distribution, with and without the election week.
   - Daily: 3-day windows around the 12 tier-1 events, lags −3 to +7, baseline days −10 to −5, against 2,000 weekday-matched placebo sets (at least 200 required). Placebo days are more than 3 days from any tier-1 event. Repeated without election day.
3. **Correction.** Benjamini-Hochberg together with the earlier structural tests, within each event set (all events; without election), extending the code of `scripts/crossside_v2/v2analysis.py::global_correction`.
   - **The test count, stated before results.** The brief says 154 + 2 = 156, but each new series contributes 3 weekly tests + 11 daily lags = 14 tests per event set. Extending the earlier correction therefore gives **154 + 2 × 14 = 182 tests per event set**:
     - gt1_review 18;
     - crossside 33;
     - crossside_v2 weekly 48;
     - crossside_v2 daily 55;
     - M1 weekly 3 and daily 11;
     - M2 weekly 3 and daily 11.
   - **The primary correction uses 182.** As a check on the literal reading (156), the report also gives q × 156/182. This is the most a q value could fall if the family had 156 members with the same p values at the top. The outcome rule below is applied to both.
4. **Outcome rule.** If any corrected q is below 0.05, M1 or M2 is reported as an event-responsive structural series. Otherwise the report states plainly that no structural series, label-based or label-free, reacts to tier-1 events, and stops. No series or tests are added after seeing results; new ideas go under "ideas not run".
5. **Fixed method choices** (set before results):
   - **Library.** networkx 3.7 `louvain_communities` (igraph, leidenalg and python-louvain are not installed), resolution 1, edge weight = replies between the pair.
   - **Real Q.** Best of 3 seeds (1, 2, 3). The excess uses the seed-1 run so that real and null get the same procedure (one run per graph).
   - **Null.** Degree-preserving rewiring of the reply-level multigraph: each reply is an edge, and random stub swaps keep every user's reply count (weighted degree) exactly. Self-loops are rejected; repeated pairs are allowed, as repeat replies occur in the real data. 20 rounds pairing all edges ≈ 10 × E swap proposals.
   - **Null counts.** Weekly full data, 20% and 5%: 20 null graphs per week. Odd/even halves (reliability only): 10. Daily windows: 5 null graphs per window, because of time: 364 windows × 2 series.
   - **Graph.** The largest connected component of the week's (or window's) graph. Nulls rewire the replies inside that component.

## Results

(filled in after the run)

## Amendment 1 (2026-11-28 01:15, approved by the user before any event test was run)

- **What changed.**
  - Null graphs per week: from 20 to 5. Weeks finished before the change keep their 20: 31 of 53 full-data M1 weeks.
  - Null graphs per daily window: from 5 to 3.
  - The odd/even halves were dropped, so reliability is from full vs 20% only.
  - Stage time budgets were reset to the new run-time estimates. A stage is skipped only past twice its budget. Finishing all 53 consecutive weeks of M1 has priority.
  - A column `n_null_graphs` was added per week and per window, so the mixed null counts are visible. z uses each row's own null SD.
- **Why.** Run time only. The first launch (00:43) ran at about 3 minutes per full week per worker. M1 full reached twice its budget at 01:14 with 31 of 53 weeks done, and every later stage would have been cut short. The first launch was stopped at 01:15:26. No event test, relationship or reliability had been computed, and no modularity excess series had been looked at beyond the one-week dry run.
- **Effect on precision.** The null mean is estimated from 5 rewired graphs instead of 20, so its standard error grows by about √(20/5) = 2×. In the dry run the null SD was about 0.001 against an excess of about 0.26, so the extra noise in the weekly excess is about 0.0005 (about 0.2% of the excess). The z values (excess / null SD) are noisier, because an SD from 5 draws is rough, but the event tests use the excess, not z. Daily windows: 3 instead of 5 graphs, a 1.3× larger standard error of the null mean.
- **Unchanged:** the event tests, the 156-test correction (applied as pre-set: 182 tests plus the 156/182 bound) and the outcome rule.
