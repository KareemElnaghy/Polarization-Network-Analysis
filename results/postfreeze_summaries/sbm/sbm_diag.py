"""Diagnostic (after the main results, added on advice): does the GCN recover the TRUE block on unlabelled users where the signs encode it? vs a signed neighbour-vote baseline.
For every graph with acc100 and pi in {0.6,1.0} (and accB73 pi=1.0): AUC of saved GCN `pred` against the true block on UNLABELLED users; baseline = sum over labelled neighbours of (pair weight sign) * (+1 Rep-like / -1) as score."""
import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser("~/sna_final/sbm_gcn/code")); import sbm_gen as G
from sklearn.metrics import roc_auc_score
ROOT = os.path.expanduser("~/sna_final/sbm_gcn"); gi = json.load(open(ROOT + "/grid_index.json")); rows = []
for wid, (d, ac, p, r) in gi.items():
    p = float(p)
    if not ((ac == "acc100" and p in (0.6, 1.0)) or (ac == "accB73" and p == 1.0)): continue
    R, block, _ = G.gen(d, ac, p, int(r))
    N = pd.read_parquet(f"{ROOT}/cache/sbm/nodes_{wid}.parquet"); E = pd.read_parquet(f"{ROOT}/cache/sbm/edges_{wid}.parquet")
    tb = block[N.uid.to_numpy()]; lab = N.label.notna().to_numpy(); y = N.label.fillna(0).to_numpy()
    out = {"dens": d, "acc": ac, "pi": p, "rep": int(r), "n": len(N), "labelled": int(lab.sum())}
    for v in ("C_signed", "C_mlp"):
        pr = np.load(f"{ROOT}/out/{v}_{wid}.npz")["pred"]
        out["auc_true_unlab_" + v] = roc_auc_score(tb[~lab], pr[~lab])
    P = E.groupby([np.minimum(E.ns, E.nt), np.maximum(E.ns, E.nt)]).w.mean().reset_index(); P.columns = ["a", "b", "w"]
    sgn = np.sign(P.w.to_numpy()); s = np.where(y == 1, 1.0, -1.0) * lab
    score = np.zeros(len(N)); np.add.at(score, P.a.to_numpy(), sgn * s[P.b.to_numpy()]); np.add.at(score, P.b.to_numpy(), sgn * s[P.a.to_numpy()])
    m = (~lab) & (score != 0)
    out["baseline_n_scored"] = int(m.sum()); out["auc_true_baseline_vote"] = roc_auc_score(tb[m], score[m]) if len(np.unique(tb[m])) == 2 else np.nan
    out["auc_label_vs_true_(label quality)"] = roc_auc_score(tb[lab], y[lab])
    rows.append(out)
d = pd.DataFrame(rows); d.to_csv(ROOT + "/diag_true_block.csv", index=False)
print(d.groupby(["dens", "acc", "pi"]).mean(numeric_only=True).round(3).to_string())
