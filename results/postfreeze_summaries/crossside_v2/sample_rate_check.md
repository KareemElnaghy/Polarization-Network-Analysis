# Sample-rate check

Mean weekly excess over the 51 full weeks (standard null) per sample. `s20` = the 20% thread sample (whole threads kept, as before); `s20r` = a random 20% of replies from the full data (crc32('r20:' + comment_id) mod 5 == 0: every thread kept, each thinned); `s05` = 5% thread sample. Rule fixed before the run: the size 'shrinks' if |mean s20| or |mean s05| is below half of |mean full|; the shrinkage is attributed to thread coverage if s20r keeps at least 80% of the full value while s20 does not, to sample size if s20r also falls below 80%, and is undetermined otherwise.

| series | full | s20 (threads) | s20r (random replies) | s05 | s20/full | s20r/full | s05/full | shrinks? | attributed to |
|---|---|---|---|---|---|---|---|---|---|
| assort | -0.0503 | -0.0507 | -0.0502 | -0.0417 | 1.01 | 1.00 | 0.83 | no | n/a |
| share_cross | -0.0252 | -0.0055 | -0.0135 | -0.0020 | 0.22 | 0.54 | 0.08 | yes | sample size (random replies shrink too) |
| mixed_share | -0.0583 | -0.0424 | -0.0565 | -0.0257 | 0.73 | 0.97 | 0.44 | yes | thread coverage |
| bridge_any | -0.0529 | -0.0500 | -0.0543 | -0.0376 | 0.95 | 1.03 | 0.71 | no | n/a |
| bridge_major | 0.0088 | 0.0183 | 0.0141 | 0.0256 | 2.08 | 1.60 | 2.90 | no | n/a |
| gt1_like | 0.1653 | 0.1619 | 0.1378 | 0.1473 | 0.98 | 0.83 | 0.89 | no | n/a |
