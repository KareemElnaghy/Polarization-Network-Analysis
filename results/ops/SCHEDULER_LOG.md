2026-12-04 00:50:45 4080: A stopped cleanly (week 2016-06-20 done), vLLM down, GPU idle, C disk ok; GCN 20% r1 workers 6->28 (CPU, not GPU: 126 tasks/min at 6 workers makes a GPU port unnecessary)
2026-12-04 02:25:54 B stopped cleanly (3090), completed_at_cutoff.csv written; GCN halving r1/r2 done, chosen run started; RoBERTa 20% started on 3090 GPU; GCN stays on CPU (no GPU port)
2026-12-04 05:03:11 GCN 20% chosen run+eval done; GT layout done (exploratory family); refit-per-half reliability done; 4080 CPU idle -> next: RULES then monthly 20% / spec curve
2026-12-04 08:24:46 sentiment chain restarted (cutoff lifted to Sat 17:30): GPU outputs for RoBERTa/toxicity 20% exist; chain scores them
2026-12-04 13:23:32 sentiment chain thread cap 4 -> 12 (CPU limits lifted by Yasmina 4 Dec; health guards stay)
2026-12-05 18:23:34 hard stop passed (Sat 18:00): no analysis jobs running; sentiment chain finished 16:48 (28 of 1,326 leftover tasks unscored); 4080 nvidia-smi: NVML driver/library mismatch (idle, needs reboot or driver reload by someone with the machine)
2026-12-05 22:58:17 4080 unreachable (ssh timeout) after hard stop; nothing was running there; all summary results already copied to D: and committed; per-model GCN npz remain on the 4080 only
