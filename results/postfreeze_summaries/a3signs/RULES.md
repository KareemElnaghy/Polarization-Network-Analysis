# RQ III arm "A3 signs" (B graph, edge signs from A's agreement labels). POST-FREEZE, EXPLORATORY. Rules written Wed 2 Dec ~23:00, before any scoring.
Requested by Yasmina. Signs per reply edge from A3 (yes -> agree, no -> disagree, dont_know -> neutral). Soft version if A3 logprobs are stored:
w = (p_agree - p_disagree)(1 - p_neutral) from the A3 yes/no/dont_know probabilities; otherwise hard (+1/-1/0) and the arm is labelled hard.
Everything else is B's own code: rq3.core topology, pair_weights (mean), giant component, P_B = 1 - F_obs/mean F_null, R = 20 shuffles, same restarts/seed rule as the sentiment-B runs.
Sample: the same reply sets as B 5% (now) and B 20% (when A 20% has finished; only weeks with A3 labels on the reply pair). Replies without an A3 label are dropped from the arm; coverage per week is reported.
Outputs: weekly P_B(A3), split-half reliability (same method as weekly B), Spearman with primary vote GT, its residual (left share + log volume), fixed-panel and post-stratified versions
(per speccurve/RULES.md T2/T3), the event check (same BH family as the layout), placed next to B-LLM, B-VADER, B-RoBERTa in the RQ III table. GCN v2 arm "C A3 signs": same chosen config (hidden 16, 2 layers, dropout 0.3, soft, label trick), signs from A3, same eval.
No tuning, no alternative arms. Caveat to print: A3 and A1/A2 come from the same model, so A3-signed B shares model error with A; it is not independent of A.

## Addendum (3 Dec ~04:00, before scoring): soft probabilities from the stored A3 logprobs
A3 rows store the top-10 first-token logprobs. Per reply pair: p_agree = exp(lp "=yes") + exp(lp "=y"); p_disagree = exp(lp "=no") + exp(lp "=n"); p_neutral = exp(lp "=d");
the three are renormalised to sum to 1 (the bare "=" token and others are dropped); a missing token counts as 0. Weight = (p_agree - p_disagree)(1 - p_neutral). Join to the B reply sets by the stored hash `h`. Replies with no A3 row are dropped from the arm.
Hard arm (yes/no/dont_know -> +1/-1/0) also reported as a sensitivity. Arm name in tables: "B A3 signs 5%" (soft, primary) and "B A3 signs hard 5%".
