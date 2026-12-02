# A full plan (post-freeze, exploratory)
- A 20% first, always priority. If its ETA is past Thu 3 Dec 20:00 at the Thu 12:00 checkpoint, the remaining weeks are reordered round-robin by tier (seed 20261201).
- A full: weeks whose B full is already complete, one per tier (T1, T2, T3, non-event), within a tier by the seeded shuffle of results/postfreeze_exploratory/B_full_order.csv logic (seed 20261201), one at a time, in the order T1, T2, T3, non-event.
- Final A full order with tiers is written to results/postfreeze_exploratory/A_full_order.csv and ~/labelling_v3/a_full_queue.txt before A full starts (checkpoint Thu 12:00).
- Cutoff Fri 4 Dec 05:00 Cairo: unfinished week dropped.
- Measured A full week sizes: 2016-11-07 702,647 calls; 2016-10-24 311,650 calls; at about 25 calls/s combined, about 3.5 to 8 h per week. Expect about 2 weeks.

## Checkpoint 2026-12-01T23:32
Post-freeze, exploratory. A full weeks: one T2 week and one T3-or-non-event week among weeks with B full finished (partial edge weeks excluded); in each group the week with the fewest A full calls.
Chosen: [('T2', '2016-06-20', 'T2', 229171)]
A 20% projected finish Thu 03 Dec 13:50 (weeks marked 37/53)
