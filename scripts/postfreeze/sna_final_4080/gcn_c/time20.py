"""TIMING ONLY on one 20% week: graph build + 5 epochs with RANDOM labels (nothing saved, no real labels used, no result looked at). POST-FREEZE, EXPLORATORY."""
import os, sys, time, json
os.environ["OMP_NUM_THREADS"] = "4"
import numpy as np, pandas as pd, torch, torch.nn as nn, scipy.sparse as sp
torch.set_num_threads(4)
R = os.path.expanduser("~/sna_final/gcn_c/cache")
N = pd.read_parquet(f"{R}/nodes_20pct.parquet"); E = pd.read_parquet(f"{R}/edges_20pct.parquet")
wk = sorted(N.week.unique()); w = wk[len(wk) // 2]
t0 = time.time()
Nw = N[N.week == w].reset_index(drop=True); idx = {o: i for i, o in enumerate(Nw.node)}
Ew = E[(E.week == w) & (E.ns != E.nt)]
n = len(Nw); a = [idx[x] for x in Ew.ns]; b = [idx[x] for x in Ew.nt]
M = sp.coo_matrix((np.abs(Ew.w_soft.values) + 1e-3, (a, b)), shape=(n, n)); M = (M + M.T + sp.eye(n)).tocoo()
A = torch.sparse_coo_tensor(np.vstack([M.row, M.col]), M.data.astype(np.float32), M.shape).coalesce()
X = torch.randn(n, 9); y = (torch.rand(n) > .5).float()
W = nn.Linear(9, 32); W2 = nn.Linear(32, 32); h = nn.Linear(32, 1)
opt = torch.optim.Adam(list(W.parameters()) + list(W2.parameters()) + list(h.parameters()), lr=0.01)
tb = time.time() - t0; t1 = time.time()
for _ in range(5):
    opt.zero_grad(); z = torch.relu(torch.sparse.mm(A, W(X))); z = torch.relu(torch.sparse.mm(A, W2(z))); l = nn.functional.binary_cross_entropy_with_logits(h(z).squeeze(-1), y); l.backward(); opt.step()
te = (time.time() - t1) / 5
nodes_all = len(N); per_epoch_all = te * nodes_all / max(n, 1)
json.dump({"week": w, "nodes_week": n, "edges_week": len(Ew), "graph_build_s": tb, "s_per_epoch_week": te, "weeks": len(wk), "nodes_all": nodes_all,
           "est_s_per_epoch_all_weeks_pooled": per_epoch_all, "est_min_per_fit_100_epochs": per_epoch_all * 100 / 60,
           "est_hours_primary_design_5seeds_5folds_5variants": per_epoch_all * 100 * 125 / 3600, "note": "timing only, random labels, nothing saved"},
          open(os.path.expanduser("~/sna_final/gcn_c/out/time20.json"), "w"), indent=1)
print(open(os.path.expanduser("~/sna_final/gcn_c/out/time20.json")).read())
