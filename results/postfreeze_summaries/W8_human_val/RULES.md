# W8 rules (post-freeze, exploratory; written before sampling)
- Inputs (read-only): data/llm_v3/worklist_A_5pct.jsonl.gz (texts, 617,041 reply edges of the 5% sample), data/llm/extractions.sqlite (B 5% agreement labels; this store holds the 617,041 pairs of the 5% worklist; model qwen3.5:9b-q4_K_M, prompt v2), A labels from the 4080 store ~/labelling_v3/data/pipelineA_fp8.sqlite (A2 thinking-pass stance, else A1 stance; A3 agreement kept in key only).
- Strata: A side (Dem/Rep/none) x B hard agreement (agree/neutral/disagree) = 9 cells, 30 items per cell = 270 unique items. Filter: both texts at least 15 characters. Within a cell items are spread over months by round robin (months shuffled, items shuffled), seed 20261202.
- 30 shared items: 10 per A side. Each sheet = 30 shared + 120 own = 150 rows, rows in random order per sheet.
- Hidden from sheets: all model labels, subreddit, week, ids. Key in key.csv.
- Primary metrics later: accuracy and kappa of A side and B agreement against humans; inter-annotator kappa on the 30 shared. Stratified sampling means raw accuracy is not population accuracy; reweight by cell sizes in sampling_summary.json.
