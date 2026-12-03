# Thinking-pass check on the 100-item model-drafted reference set (post-freeze, exploratory). Run Thu 3 Dec 2026
Source: `results/quant_check/eval_set.jsonl` (set "handtest") and the A1 and A2 outputs of the quantisation check, `results/quant_check/fp8_4080.jsonl` (the production setup: fp8, 4080). Final label = A2 where A1 put the item on a side, else A1's "no side" (the production rule).

| what A2 did | n | A1 correct | final correct |
|---|---|---|---|
| not re-checked (A1 said no side) | 69 | 55 (80%) | 55 (80%) |
| kept the side | 15 | 8 (53%) | 8 (53%) |
| flipped Dem/Rep | 13 | 0 (0%) | 8 (62%) |
| moved to no side | 3 | 0 (0%) | 3 (100%) |
| all | 100 | 63 | 74 |

Reproduces 63% to 74%. The whole gain (+11 items) comes from the 16 items A2 changed (+11 of 16); the 69 never re-checked are unchanged, including 14 wrong ones (missed sides that A2 never sees). The same table on the 3090 fp8 run: 65 to 74; on 16-bit: 63 to 71. Gold mix: 67 no side, 17 Dem, 16 Rep. n is small (a 2-item change is 2 points).
Note: on this set A1 was right on 0 of the 13 items A2 flipped, whereas in the production data (user-side check) A1 was right on 53.7% of flipped items. The hand set is therefore kinder to the thinking pass than production.

## Paragraph for the report: where the 100-item set comes from
The 100 items are the odd-indexed rows (the test half; the even rows were the development half used while writing the prompts) of `results/llm/stance_confusion/stance_random200.csv`: 200 comments, 140 drawn at random ("random") and 60 labelled "easy_random", 178 reply comments and 22 thread roots, shown with their parent. The stance labels in that file (`gold_v2`) were **drafted by Claude** following the written rules in `docs/stance_rules.md` (agreed 26 Nov), with unsure sides set to "no side"; they were not labelled by a person. The only human stance labels are the user's 25 blind labels on a separate hard-case set (`stance_gold_v2.csv`); the user agreed with the draft on 18 of 25 (72%). So "accuracy against the model-drafted reference" in this project means accuracy against a Claude-drafted gold, with a small human spot check. I could not find a script or note that documents how the 200 were drawn (random seed, sampling frame); that should be checked with whoever made them before the sampling is described in the report. The human sheets (100 items each, 30 shared) are the first fully human labels of the A stance and agreement.
