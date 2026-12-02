# Benchmark (B1)

Run 2026-11-28 02:40 Cairo. 2,000 randomly drawn replies (seed 20161108), split over 2 workers x 1,000, each worker 2 torch threads, BELOW_NORMAL, CPU only, batches formed by token length (<= 8,192 padded tokens, <= 64 replies), truncation to the first 512 tokens. Each worker stops after 75 s of scoring and the rate is taken from what it did.

| model | scored | ms per reply per worker | replies/s with 2 workers | hours for all 617,567 | share > 512 tokens | median tokens |
|---|---|---|---|---|---|---|
| toxicity | 1200 | 178.1 | 10.9 | 15.79 | 0.0025 | 36 |
| roberta | 1200 | 154.4 | 12.6 | 13.67 | 0.0025 | 35 |

Time left until the scoring deadline (15:45 Cairo, which leaves time for the analysis before the 17:00 hard stop): 13.07 h. Both models on all replies: 29.46 h; with a 1.35x margin for load-guard pauses: 39.77 h.
**Decision: score 30% of replies** (deterministic hash subsample: hash deciles 0..2, the same fraction in every week; all 53 weeks covered).
