# Do over / improve next week (kept out of the slides unless a claim depends on it)

- Compare more full-data weeks: with 3 weeks a correlation is not informative (Spearman can only be +-1 or +-0.5).
- Pipeline A 20% on all 53 weeks (9 event weeks so far).
- Frustration search: settle one converged solver and re-run everything with it, including our shuffled-null score.
- Paper score fidelity: monthly windows, fine-tuned stance model, their optimiser.
- Choose the headline score before looking at ground-truth results.
- Pipeline B reliability stays below 0.5 at every size tried.
- RQ III 20% positive: re-test on a reliable score.
- model-drafted reference sets: larger, more than one rater.
- Left/right composition: design ground truths that do not share side labels with the scores.
- Daily RQ IV (needs a daily vote ground truth).
- Commit the work (nothing since 0f1bdb1).
- Sentiment-B (post-freeze): RoBERTa at 20% is limited by CPU time, so not all 51 weeks get it; run it on the GPU (and RoBERTa/toxicity on full weeks) once labelling stops. Text is cut to 128 tokens (about 9% of replies are longer), and the reused 28 Nov scores used 512. Scored with our pre-registered P_B (old search) only: no paper score P_w and no better search.
- RQ6 secondaries (later this week): A weighted to replies consistent with the network's partition; z(A) + z(network score) average.
