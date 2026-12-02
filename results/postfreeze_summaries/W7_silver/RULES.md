# W7 Silver-label check of A's sides — RULES (post-freeze, exploratory, not part of the frozen results). Written 2026-12-02 ~02:25 BEFORE any A-vs-silver comparison was computed.
Package sha256 e298552ea126 (frozen results untouched).
Silver side of a user (data/processed/user_profiles/user_subreddit_activity.parquet, n_comments per author x subreddit, all 2016 comments):
- Rep subs: The_Donald, Republican, Conservative, HillaryForPrison, trump. Dem subs: hillaryclinton, SandersForPresident, democrats, Liberal, BernieSanders. (EnoughTrumpSpam and Libertarian deliberately not used: ambiguous side; subs absent from the data are skipped.)
- Rule: silver Rep = at least 5 comments in the Rep subs and none in the Dem subs; silver Dem = the mirror; everyone else gets no silver label.
- Caveat stated up front: subreddit membership is not stance (brigading, hate-reading, e.g. HillaryForPrison).
- IMPORTANT relation to GT1: GT1, cross-side and modularity M2 sides are built from posting in party-tagged supporter subreddits (75% rule, >=10 comments; W2 METHODS_FACTS item 4). So this silver set has the SAME kind of definition as GT1's sides, with a simpler rule. This check therefore validates A against GT1's own side definition; it is not independent evidence of true stance.
Comparison with A (5% sample; A edge tables exported by the rq124 adapter unchanged: FINAL = A2 thinking stance where present else A1; ONE-SHOT = A1 only):
- Unit 1, comments: every comment of a silver user in the 5% edge table (reply comments via source=author of the reply; parents via the target author, parent stance from stance_p, deduplicated by comment id). A side = democratic / republican / dont_know. Report confusion matrix (silver x A), coverage = share with an A side, accuracy among those with an A side, per silver side (recall) and per A side (precision), and the baselines (always-majority, A1-vs-A2 difference).
- Unit 2, users: a user's A side = majority of A sides over their comments with a side, needing at least 2 such comments (ties and fewer -> none). Same confusion/coverage/accuracy.
- Not an accuracy claim about stance: the silver labels are the posting-based definition. Show a bootstrap over users (2000 draws) for the accuracy CIs.
No decision rule beyond reporting; no tuning. Resources: Windows, BELOW_NORMAL, 1 process, memory < 3 GB.
