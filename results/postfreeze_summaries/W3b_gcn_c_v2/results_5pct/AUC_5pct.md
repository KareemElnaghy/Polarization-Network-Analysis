# Pipeline C v2, 5pct: held-out AUC (post-freeze, exploratory; provisional design)

2026-12-02 20:04:26; 51 weeks; chosen on C_signed A-side AUC: hidden 16, layers 2, dropout 0.3, soft weights, label trick on. No ground truth used.

| variant | AUC for A side [95% CI] | C_signed minus variant [95% CI] | accuracy | AUC vs silver, users with no A side [95% CI] | C_signed minus variant, silver [95% CI] |
|---|---|---|---|---|---|
| C_signed (primary) | 0.6218 [0.5908, 0.6448] |  | 0.6529 | 0.5551 [0.5377, 0.5697] |  |
| C_mlp, same config (no graph) | 0.5399 [0.5252, 0.5508] | +0.0819 [+0.0600, +0.0991] | 0.6433 | 0.5202 [0.5126, 0.5272] | +0.0349 [+0.0185, +0.0494] |
| C_mlp, own best | 0.5421 [0.5275, 0.5531] | +0.0797 [+0.0577, +0.0973] | 0.6435 | 0.5198 [0.5115, 0.5265] | +0.0353 [+0.0181, +0.0510] |
| C_unsigned | 0.5760 [0.5554, 0.5905] | +0.0459 [+0.0342, +0.0553] | 0.6442 | 0.5458 [0.5378, 0.5531] | +0.0093 [-0.0028, +0.0193] |
| C_shuffled | 0.5612 [0.5429, 0.5751] | +0.0606 [+0.0454, +0.0718] | 0.6434 | 0.5335 [0.5238, 0.5402] | +0.0216 [+0.0098, +0.0328] |
| C_leaky | 0.6639 [0.6489, 0.6754] | -0.0421 [-0.0649, -0.0256] | 0.6791 | 0.5593 [0.5473, 0.5700] | -0.0042 [-0.0149, +0.0039] |
| C_silver (trained on silver) | not comparable; held-out AUC for the silver target 0.5675 [0.5529, 0.5801] | | 0.6531 (silver) | not applicable | |

Labelled user-weeks (A side): 88578. Users with no A side but a silver side: 30911.
The best-of-grid AUC of C_signed is slightly optimistic. C_leaky's features contain the one-shot side of the same comments, so its AUC is not a fair test.
Silver = posting in partisan subreddits over all of 2016, the same kind of definition as the ground truths' sides. Human-labelled sample: not yet labelled.
