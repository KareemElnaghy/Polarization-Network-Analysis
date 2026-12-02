"""W3 stage 2 (~/sna_final/venv, torch CPU): signed GCN variants, 5 folds x seeds, out-of-fold side probabilities.
POST-FREEZE, EXPLORATORY. usage: python s2_train.py --config cfg.json   (config: hidden, layers, weight in {soft,hard}, features in {with,without}, seeds, variants, tag)"""
import os, sys, json, time, argparse
os.environ["OMP_NUM_THREADS"] = "4"; os.environ["MKL_NUM_THREADS"] = "4"
import numpy as np, pandas as pd, scipy.sparse as sp, torch, torch.nn as nn
from sklearn.metrics import roc_auc_score
torch.set_num_threads(4)
ROOT = os.path.expanduser("~/sna_final/gcn_c"); CACHE = ROOT + "/cache"
ap = argparse.ArgumentParser(); ap.add_argument("--config", default=None); ap.add_argument("--size", default="5pct"); a = ap.parse_args()
CFG = {"hidden": 32, "layers": 2, "weight": "soft", "features": "with", "seeds": [0, 1, 2, 3, 4], "folds": 5,
       "variants": ["C_signed", "C_mlp", "C_unsigned", "C_shuffled", "C_vader"], "epochs": 200, "patience": 20, "tag": "primary", "device": "cpu"}
if a.config: CFG.update(json.load(open(a.config)))
OUT = f"{ROOT}/out/{CFG['tag']}"; os.makedirs(OUT, exist_ok=True)
DEV = torch.device(CFG["device"])
TAG = "post-freeze, exploratory, not part of the frozen results; GT package e298552ea126"


def hb(**kw):
    d = {"updated": time.strftime("%F %T"), "tag": TAG, "cfg": CFG["tag"], **kw}
    json.dump(d, open(f"{ROOT}/out/heartbeat_{CFG['tag']}.json.tmp", "w")); os.replace(f"{ROOT}/out/heartbeat_{CFG['tag']}.json.tmp", f"{ROOT}/out/heartbeat_{CFG['tag']}.json")


def stop():
    return os.path.exists(ROOT + "/STOP") or time.strftime("%F %T") >= "2026-12-04 04:50:00"


N = pd.read_parquet(f"{CACHE}/nodes_{a.size}.parquet"); E = pd.read_parquet(f"{CACHE}/edges_{a.size}.parquet")
n = len(N)
fcols = ["share_dem", "share_rep", "share_dk", "share_side", "share_affect", "share_agree", "has_comment"] + (["log_comments", "log_deg"] if CFG["features"] == "with" else [])
Xraw = N[fcols].to_numpy(np.float32)
y = N.label.to_numpy(np.float32); lab_idx = np.where(~np.isnan(y))[0]
weeks = N.week.to_numpy()
g = E[E.ns != E.nt].reset_index(drop=True)


def weights(variant):
    if variant == "C_vader":
        w = g.w_vader.to_numpy(np.float64)
    elif variant == "C_shuffled":
        rng = np.random.default_rng(20261202); w = g.w_soft.to_numpy(np.float64).copy()
        for wk, idx in g.groupby("week").indices.items():
            w[idx] = w[rng.permutation(idx)]
    else:
        w = g.w_soft.to_numpy(np.float64)
    if CFG["weight"] == "hard" and variant != "C_vader":
        w = np.sign(w)
    return w


def norm_adj(M):
    d = np.asarray(M.sum(1)).ravel(); dinv = np.where(d > 0, d ** -0.5, 0.0)
    return sp.diags(dinv) @ M @ sp.diags(dinv)


def tsp(M):
    M = M.tocoo()
    return torch.sparse_coo_tensor(np.vstack([M.row, M.col]), M.data.astype(np.float32), M.shape).coalesce().to(DEV)


def graphs(variant):
    if variant == "C_mlp":
        return None, None
    w = weights(variant)
    lo = np.minimum(g.ns, g.nt); hi = np.maximum(g.ns, g.nt)
    P = pd.DataFrame({"a": lo, "b": hi, "w": w}).groupby(["a", "b"]).w.sum().reset_index()
    if variant == "C_unsigned":
        pos, neg = np.abs(P.w.to_numpy()), np.zeros(len(P))
    else:
        pos, neg = np.maximum(P.w.to_numpy(), 0), np.maximum(-P.w.to_numpy(), 0)
    def build(v):
        m = v > 0
        M = sp.coo_matrix((v[m], (P.a.values[m], P.b.values[m])), shape=(n, n)); return M + M.T
    Ap = build(pos) + sp.eye(n); An = build(neg)
    return tsp(norm_adj(Ap.tocsr())), (tsp(norm_adj(An.tocsr())) if An.nnz else None)


class Net(nn.Module):
    def __init__(s, d, h, L, use_g):
        super().__init__(); s.use_g = use_g; s.L = L
        dims = [d] + [h] * L
        s.W0 = nn.ModuleList([nn.Linear(dims[i], dims[i + 1]) for i in range(L)])
        s.Wp = nn.ModuleList([nn.Linear(dims[i], dims[i + 1], bias=False) for i in range(L)]) if use_g else None
        s.Wn = nn.ModuleList([nn.Linear(dims[i], dims[i + 1], bias=False) for i in range(L)]) if use_g else None
        s.head = nn.Linear(h, 1); s.drop = nn.Dropout(0.5)

    def forward(s, X, Ap, An, emb=False):
        h = X
        for i in range(s.L):
            h = s.drop(h)
            z = s.W0[i](h)
            if s.use_g:
                z = z + torch.sparse.mm(Ap, s.Wp[i](h))
                if An is not None: z = z + torch.sparse.mm(An, s.Wn[i](h))
            h = torch.relu(z)
        o = s.head(s.drop(h)).squeeze(-1)
        return (o, h) if emb else o


def folds_for(seed):
    rng = np.random.default_rng(1000 + seed); f = np.full(n, -1)
    lw = weeks[lab_idx]
    for wk in np.unique(lw):
        idx = lab_idx[lw == wk]; idx = rng.permutation(idx); f[idx] = np.arange(len(idx)) % CFG["folds"]
    return f


def fit(variant, Ap, An, seed, fold, fdef, want_emb=False):
    torch.manual_seed(seed * 100 + fold)
    tr = np.where((fdef != fold) & (fdef >= 0))[0]; te = np.where(fdef == fold)[0]
    rng = np.random.default_rng(seed * 100 + fold); rng.shuffle(tr); nv = max(1, len(tr) // 10); va, tr = tr[:nv], tr[nv:]
    mu, sd = Xraw[tr].mean(0), Xraw[tr].std(0) + 1e-6
    X = torch.tensor((Xraw - mu) / sd, dtype=torch.float32, device=DEV); Y = torch.tensor(np.nan_to_num(y), device=DEV)
    m = Net(X.shape[1], CFG["hidden"], CFG["layers"], variant != "C_mlp").to(DEV)
    opt = torch.optim.Adam(m.parameters(), lr=0.01, weight_decay=5e-4); lf = nn.BCEWithLogitsLoss()
    trt, vat = torch.tensor(tr, device=DEV), torch.tensor(va, device=DEV)
    best, bs, bad = 1e9, None, 0
    for ep in range(CFG["epochs"]):
        m.train(); opt.zero_grad(); out = m(X, Ap, An); loss = lf(out[trt], Y[trt]); loss.backward(); opt.step()
        m.eval()
        with torch.no_grad():
            vl = lf(m(X, Ap, An)[vat], Y[vat]).item()
        if vl < best - 1e-5: best, bad, bs = vl, 0, {k: v.clone() for k, v in m.state_dict().items()}
        else:
            bad += 1
            if bad >= CFG["patience"]: break
    m.load_state_dict(bs); m.eval()
    with torch.no_grad():
        o, h = m(X, Ap, An, emb=True)
    return torch.sigmoid(o).cpu().numpy(), (h.cpu().numpy() if want_emb else None), ep + 1


t0 = time.time(); metrics = []
hb(state="running", stage="start", n_nodes=n, n_labelled=len(lab_idx))
for variant in CFG["variants"]:
    Ap, An = graphs(variant)
    P_unl = np.zeros(n); c_unl = 0; P_oof = np.zeros((len(CFG["seeds"]), n))
    for si, seed in enumerate(CFG["seeds"]):
        fdef = folds_for(seed)
        for fold in range(CFG["folds"]):
            if stop(): hb(state="stopped", stage=variant); sys.exit(0)
            p, h, ne = fit(variant, Ap, An, seed, fold, fdef, want_emb=(seed == CFG["seeds"][0] and fold == 0 and variant in ("C_signed", "C_mlp")))
            te = fdef == fold
            P_oof[si, te] = p[te]
            nl = ~np.isnan(y); P_unl += np.where(nl, 0, p); c_unl += 1
            yt = y[te & nl]; acc = float(((p[te & nl] > 0.5) == (yt == 1)).mean()); auc = float(roc_auc_score(yt, p[te & nl]))
            metrics.append({"variant": variant, "seed": seed, "fold": fold, "acc": acc, "auc": auc, "epochs": ne, "n_test": int(len(yt))})
            if h is not None: np.save(f"{OUT}/emb_{variant}.npy", h.astype(np.float16))
            hb(state="running", stage=variant, seed=seed, fold=fold, elapsed_min=round((time.time() - t0) / 60, 1), last_acc=acc, last_auc=auc)
    pf = np.where(~np.isnan(y), P_oof.sum(0) / len(CFG["seeds"]), P_unl / c_unl)
    pd.DataFrame({"node": N.node, "p_rep": pf}).to_parquet(f"{OUT}/pred_{variant}.parquet", index=False)
    pd.DataFrame(metrics).to_csv(f"{OUT}/cv_metrics.csv", index=False)
    # per week OOF accuracy / AUC of the seed mean
    lw = pd.DataFrame({"week": weeks, "y": y, "p": pf})[~np.isnan(y)]
    rows = []
    for wk, d in lw.groupby("week"):
        rows.append({"variant": variant, "week": wk, "n": len(d), "acc": float(((d.p > .5) == (d.y == 1)).mean()), "auc": float(roc_auc_score(d.y, d.p)) if d.y.nunique() == 2 else np.nan})
    pd.DataFrame(rows).to_csv(f"{OUT}/cv_by_week_{variant}.csv", index=False)
hb(state="done", stage="all", elapsed_min=round((time.time() - t0) / 60, 1))
