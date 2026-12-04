# Pipeline C v2, 20pct: held-out AUC (post-freeze, exploratory; provisional design)

2026-12-04 03:15:31; 51 weeks; chosen on C_signed A-side AUC: hidden 32, layers 2, dropout 0.3, soft weights, label trick on. No ground truth used.

| variant | AUC for A side [95% CI] | C_signed minus variant [95% CI] | accuracy | AUC vs silver, users with no A side [95% CI] | C_signed minus variant, silver [95% CI] |
|---|---|---|---|---|---|
| C_signed (primary) | 0.6999 [0.6720, 0.7198] |  | 0.6879 | 0.5955 [0.5790, 0.6085] |  |
| C_mlp, same config (no graph) | 0.5613 [0.5431, 0.5775] | +0.1386 [+0.1185, +0.1551] | 0.6445 | 0.5230 [0.5161, 0.5285] | +0.0724 [+0.0555, +0.0871] |
| C_mlp, own best | 0.5623 [0.5437, 0.5788] | +0.1376 [+0.1178, +0.1541] | 0.6445 | 0.5242 [0.5173, 0.5297] | +0.0713 [+0.0547, +0.0856] |
| C_unsigned | 0.6562 [0.6246, 0.6776] | +0.0436 [+0.0394, +0.0499] | 0.6675 | 0.5761 [0.5609, 0.5875] | +0.0194 [+0.0143, +0.0237] |
| C_shuffled | 0.6331 [0.6010, 0.6555] | +0.0667 [+0.0605, +0.0759] | 0.6570 | 0.5685 [0.5524, 0.5807] | +0.0270 [+0.0206, +0.0332] |
| C_leaky | 0.6846 [0.6630, 0.7010] | +0.0153 [+0.0038, +0.0238] | 0.6799 | 0.5711 [0.5601, 0.5800] | +0.0244 [+0.0157, +0.0311] |
| C_silver (trained on silver) | not comparable; held-out AUC for the silver target 0.6151 [0.5991, 0.6292] | | 0.6511 (silver) | not applicable | |

Labelled user-weeks (A side): 288590. Users with no A side but a silver side: 77460.
The best-of-grid AUC of C_signed is slightly optimistic. C_leaky's features contain the one-shot side of the same comments, so its AUC is not a fair test.
Silver = posting in partisan subreddits over all of 2016, the same kind of definition as the ground truths' sides. Human-labelled sample: not yet labelled.
