"""Pipeline C v2 stage 2 (~/sna_final/venv, torch CPU). POST-FREEZE, EXPLORATORY. usage: gcn_train.py 5pct|20pct grid|r1|r2|chosen (20pct: successive halving, r1 -> gcn_select round2 -> r2 -> gcn_select choose -> chosen)
One output file per config x variant x week; finished files are skipped. Reads no ground truth."""
import hashlib, itertools, json, os, subprocess, sys, time
os.environ["OMP_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sp, torch
from scipy.sparse.csgraph import connected_components
from sklearn.metrics import roc_auc_score

ROOT = Path(os.path.expanduser("~/sna_final/gcn_c_v2/bfull_a20"))  # B full + A 20%: own cache/out/configs/logs
RQPY = os.path.expanduser("~/analysis_v3/rq124_5pct/.venv/bin/python")
FEATS = {"v2": ["affect_share", "agree_rate", "log_comments", "log_deg"],
         "leaky": ["share_dem", "share_rep", "share_dk", "share_side", "affect_share", "agree_rate", "has_comment", "log_comments", "log_deg"]}
HARD_STOP = os.environ.get("BFULL_HARD_STOP", "2026-12-06 22:00:00")
CHUNK = int(os.environ.get("GCN_CHUNK", "1"))  # models trained side by side; 1 was fastest on the 4080 CPU
# Chowdhury Table 1 as used by P_A: checked against chowdhury.TABLE in the evaluation stage (identity test)
TABFILE = ROOT / "cache/chowdhury_table.json"


def config(size):
    code = "import yaml,json,sys;print(json.dumps(yaml.safe_load(open(sys.argv[1]))))"
    return json.loads(subprocess.run([RQPY, "-c", code, str(ROOT / f"configs/gcn_v2_{size}.yaml")], capture_output=True, text=True, check=True).stdout)


def train_id(tr):
    return hashlib.sha1(json.dumps([tr, FEATS], sort_keys=True).encode()).hexdigest()[:8]


def cell_name(variant, h, L, d, wt, lt):
    if variant == "C_mlp":
        return f"{variant}__h{h}_l{L}_d{d}_na"
    return f"{variant}__h{h}_l{L}_d{d}_{wt}" + ("_lt" if lt == "on" else "")


def grid_cells(cfg):
    g = cfg["grid"]; out = []
    for lt, h, L, d, wt in itertools.product(g["label_trick"], g["hidden"], g["layers"], g["dropout"], g["weight"]):
        for v in cfg["grid_variants"]:
            c = (v, h, L, d, "na", "na") if v == "C_mlp" else (v, h, L, d, wt, lt)
            if c not in out:
                out.append(c)
    return out


def chosen_cells(cfg, size):
    ch = json.loads((ROOT / f"out/{size}/chosen.json").read_text())
    c = ch["config"]; base = (c["hidden"], c["layers"], c["dropout"])
    m = ch["mlp_best"]  # frozen cells only: the chosen signed cell and the chosen no-graph cell (no other variant, no grid)
    return [("C_signed", *base, c["weight"], c["label_trick"]), ("C_mlp", m["hidden"], m["layers"], m["dropout"], "na", "na")]


def round_train(cfg, mode):
    """successive halving (RULES.md): r1 = 3 folds x 1 seed, r2 = 5 folds x 2 seeds (top cells), chosen = cfg train (5 folds x 5 seeds)"""
    return cfg["train_r1"] if mode in ("grid", "r1") else cfg["train_r2"] if mode == "r2" else cfg["train"]


def round2_cells(size):
    return [tuple(c) for c in json.loads((ROOT / f"out/{size}/round2_cells.json").read_text())["cells"]]


def silver_map():
    s = pd.read_parquet(ROOT / "inputs/silver_users.parquet")
    return pd.Series(s.silver.to_numpy(float), index=s.uid.to_numpy())


def norm_adj(M):
    d = np.asarray(M.sum(1)).ravel()
    inv = np.zeros_like(d); inv[d > 0] = d[d > 0] ** -0.5
    M = (sp.diags(inv) @ M @ sp.diags(inv)).tocoo()
    return torch.sparse_coo_tensor(np.vstack([M.row, M.col]), M.data.astype(np.float32), M.shape, check_invariants=False).coalesce().to_sparse_csr()


def graphs(variant, wt, E, n, week):
    """returns A+ (with self-loops), A-, and the neighbour matrices without self-loops (label channel)"""
    if variant == "C_mlp":
        return None, None, None, None
    g = E[E.ns != E.nt]
    w = g.w.to_numpy(np.float64).copy()
    if variant == "C_shuffled":
        w = w[np.random.default_rng([20261202, int(week.replace("-", ""))]).permutation(len(w))]
    if wt == "hard":
        w = np.sign(w)
    P = pd.DataFrame({"a": np.minimum(g.ns, g.nt), "b": np.maximum(g.ns, g.nt), "w": w}).groupby(["a", "b"]).w.sum().reset_index()
    v = P.w.to_numpy()
    pos, neg = (np.abs(v), np.zeros_like(v)) if variant == "C_unsigned" else (np.maximum(v, 0), np.maximum(-v, 0))

    def build(x):
        m = x > 0
        M = sp.coo_matrix((x[m], (P.a.values[m], P.b.values[m])), shape=(n, n)); return (M + M.T).tocsr()
    Q, An = build(pos), build(neg)
    An_ = norm_adj(An) if An.nnz else None
    return norm_adj(Q + sp.eye(n, format="csr")), An_, (norm_adj(Q) if Q.nnz else None), An_


def fit_chunk(models, Xs, y0, trm, vam, Ap, An, Qp, Qn, n, nf, h, L, drop, tr_cfg, week, c0, label_trick):
    """independent models trained side by side (separate parameters, losses, early stopping)"""
    K = len(models)
    X = torch.tensor(Xs, dtype=torch.float32)
    Y = torch.tensor(y0).expand(K, n)
    trm_t, vam_t = torch.tensor(trm), torch.tensor(vam)
    dims = [nf] + [h] * L

    def init(fan_in, shape, salt):
        out = []
        for (s, f) in models:
            gen = torch.Generator().manual_seed(s * 1000 + f * 10 + salt)
            out.append((torch.rand(shape, generator=gen) * 2 - 1) / fan_in ** 0.5)
        return torch.nn.Parameter(torch.stack(out))
    W0 = [init(dims[i], (dims[i], dims[i + 1]), 3 * i) for i in range(L)]
    B0 = [init(dims[i], (1, dims[i + 1]), 3 * i + 100) for i in range(L)]
    Wp = [init(dims[i], (dims[i], dims[i + 1]), 3 * i + 1) for i in range(L)] if Ap is not None else []
    Wn = [init(dims[i], (dims[i], dims[i + 1]), 3 * i + 2) for i in range(L)] if An is not None else []
    Hw = init(h, (h, 1), 500); Hb = init(h, (1, 1), 501)
    Lp = [init(3, (3, dims[1]), 600)] if label_trick and Qp is not None else []
    Ln = [init(3, (3, dims[1]), 601)] if label_trick and Qn is not None else []
    params = W0 + B0 + Wp + Wn + Lp + Ln + [Hw, Hb]
    isrep = torch.tensor(np.asarray(y0, np.float32) == 1).expand(K, n)

    def onehot(visible):
        """Dem / Rep / unknown per node; only nodes in `visible` (a subset of the training labels) show their side"""
        return torch.stack([(visible & ~isrep).float(), (visible & isrep).float(), (~visible).float()], dim=2)
    seen = trm_t > 0
    gen_mask = torch.Generator().manual_seed(int(week.replace("-", "")) * 7 + c0)
    opt = torch.optim.Adam(params, lr=tr_cfg["lr"], weight_decay=tr_cfg["weight_decay"])
    torch.manual_seed(int(week.replace("-", "")) + c0)

    def prop(A, H):
        z = torch.sparse.mm(A, H.permute(1, 0, 2).reshape(n, -1))
        return z.reshape(n, K, -1).permute(1, 0, 2)

    def forward(train, lab=None):
        H = X
        for i in range(L):
            H = torch.dropout(H, drop, train)
            z = torch.bmm(H, W0[i]) + B0[i]
            if Ap is not None:
                z = z + torch.bmm(prop(Ap, H), Wp[i])
            if An is not None:
                z = z + torch.bmm(prop(An, H), Wn[i])
            if i == 0 and lab is not None:  # neighbours only: a node's own side never enters its own first layer
                if Lp:
                    z = z + torch.bmm(prop(Qp, lab), Lp[0])
                if Ln:
                    z = z + torch.bmm(prop(Qn, lab), Ln[0])
            H = torch.relu(z)
        return (torch.bmm(torch.dropout(H, drop, train), Hw) + Hb).squeeze(-1), H

    def loss(out, mask):
        l = torch.nn.functional.binary_cross_entropy_with_logits(out, Y, reduction="none")
        return (l * mask).sum(1) / mask.sum(1).clamp(min=1)
    best = torch.full((K,), 1e9); bad = torch.zeros(K, dtype=torch.long); keep = [p.detach().clone() for p in params]; epochs = 0
    for ep in range(tr_cfg["epochs"]):
        opt.zero_grad(set_to_none=True)
        if label_trick:  # a random part of the training labels is masked everywhere and is the only part in the loss (no echo of own side)
            target = seen & (torch.rand((K, n), generator=gen_mask) < tr_cfg["mask_frac"])
            loss(forward(True, onehot(seen & ~target))[0], target.float()).sum().backward()
        else:
            loss(forward(True)[0], trm_t).sum().backward()
        opt.step()
        with torch.no_grad():  # validation and held-out sides are never visible
            vl = loss(forward(False, onehot(seen) if label_trick else None)[0], vam_t)
            active = bad < tr_cfg["patience"]
            better = active & (vl < best - 1e-5)
            best = torch.where(better, vl, best); bad = torch.where(better, torch.zeros_like(bad), bad + 1)
            for p, s in zip(params, keep):
                s[better] = p[better]
        epochs = ep + 1
        if bool((bad >= tr_cfg["patience"]).all()):
            break
    with torch.no_grad():
        for p, s in zip(params, keep):
            p.copy_(s)
        out, H = forward(False, onehot(seen) if label_trick else None)
        P = torch.sigmoid(out).numpy(); H = H.numpy()
    return P, H, epochs


def pair_graph(g, n):
    """P_B's graph: undirected user pairs, weight = mean over the pair's replies of p_agree - p_disagree, giant component"""
    P = pd.DataFrame({"a": np.minimum(g.ns, g.nt), "b": np.maximum(g.ns, g.nt), "w": g.w}).groupby(["a", "b"]).w.mean().reset_index()
    _, comp = connected_components(sp.coo_matrix((np.ones(len(P)), (P.a, P.b)), shape=(n, n)), directed=False)
    big = np.bincount(comp[P.a.to_numpy()]).argmax()
    return P[comp[P.a.to_numpy()] == big]


def run_task(task):
    """25 independent models (seeds x folds) of one week, trained side by side. Returns the output path."""
    torch.set_num_threads(1); torch.set_flush_denormal(True)
    size, variant, h, L, drop, wt, lt, week, tr_cfg, path = task
    t0 = time.time()
    N = pd.read_parquet(ROOT / f"cache/{size}/nodes_{week}.parquet"); E = pd.read_parquet(ROOT / f"cache/{size}/edges_{week}.parquet")
    n = len(N)
    cols = FEATS["leaky" if variant == "C_leaky" else "v2"]
    Xraw = N[cols].to_numpy(np.float32)
    if variant == "C_leaky":
        Xraw = np.nan_to_num(Xraw)  # old design filled missing shares with 0
    uids = N.uid.to_numpy(np.int64)
    y = (silver_map().reindex(uids).to_numpy(np.float32) if variant == "C_silver" else N.label.to_numpy(np.float32)); labelled = ~np.isnan(y)
    seeds, nf = tr_cfg["seeds"], tr_cfg["folds"]
    models = [(s, f) for s in seeds for f in range(nf)]; K = len(models)
    fold_of = {s: np.array([int.from_bytes(hashlib.sha1(f"{u}|{s}".encode()).digest()[:8], "little") % nf for u in uids]) for s in seeds}
    Xs, trm, vam, tem = [], np.zeros((K, n), np.float32), np.zeros((K, n), np.float32), np.zeros((K, n), bool)
    for k, (s, f) in enumerate(models):
        tr = np.where(labelled & (fold_of[s] != f))[0]; tem[k] = labelled & (fold_of[s] == f)
        rng = np.random.default_rng([s, f, int(week.replace("-", ""))]); tr = rng.permutation(tr); nv = max(1, int(len(tr) * tr_cfg["val_frac"]))
        vam[k, tr[:nv]] = 1; trm[k, tr[nv:]] = 1
        x = Xraw[tr[nv:]]; mu = np.nanmean(x, 0); mu = np.nan_to_num(mu); sd = np.nan_to_num(np.nanstd(x, 0)) + 1e-6
        Xs.append(np.nan_to_num((Xraw - mu) / sd, nan=0.0))
    Ap, An, Qp, Qn = graphs(variant, wt, E, n, week)
    Xs = np.stack(Xs)
    Ps, Hs, epochs = [], [], 0
    for c0 in range(0, K, CHUNK):
        sl = slice(c0, c0 + CHUNK)
        p_, h_, e_ = fit_chunk(models[sl], Xs[sl], np.nan_to_num(y), trm[sl], vam[sl], Ap, An, Qp, Qn, n, len(cols), h, L, drop, tr_cfg, week, c0, lt == "on")
        Ps.append(p_); Hs.append(h_); epochs = max(epochs, e_)
    P = np.concatenate(Ps); H = np.concatenate(Hs)
    oof = np.zeros(n); cnt = np.zeros(n)
    for k in range(K):
        oof[tem[k]] += P[k, tem[k]]; cnt[tem[k]] += 1
    pred = np.where(labelled, oof / np.maximum(cnt, 1), P.mean(0))
    full = np.where(labelled, np.nan_to_num(y), pred)
    yl = y[labelled]
    auc = float(roc_auc_score(yl, pred[labelled])) if len(np.unique(yl)) == 2 else float("nan")
    acc = float(((pred[labelled] > .5) == (yl == 1)).mean())
    # weekly scores (no ground truth involved)
    tab = json.loads(TABFILE.read_text())
    g = E[E.ns != E.nt]
    res = {}
    PW = pair_graph(g, n)
    for tag, m in (("", full), ("_pred", pred)):
        pu, pv = m[PW.a.to_numpy()], m[PW.b.to_numpy()]; c = pu * (1 - pv) + pv * (1 - pu); w = PW.w.to_numpy()
        res["S1" + tag] = float(1 - (c * np.maximum(w, 0) + (1 - c) * np.maximum(-w, 0)).sum() / np.abs(w).sum())
        ps, pt = m[g.ns.to_numpy()], m[g.nt.to_numpy()]; c = ps * (1 - pt) + pt * (1 - ps)
        w = g.w.to_numpy(); d = np.maximum(-w, 0); a = np.abs(w)
        res["S1b" + tag] = float((c * d).sum() / (c * a).sum() - ((1 - c) * d).sum() / ((1 - c) * a).sum()) if (c * a).sum() > 0 and ((1 - c) * a).sum() > 0 else np.nan
        ok = E.aff.notna() & E.agr.notna(); Q = E[ok]
        ps, pt = m[Q.ns.to_numpy()], m[Q.nt.to_numpy()]; po = ps * (1 - pt) + pt * (1 - ps)
        key = (Q.aff.astype(int).astype(str) + Q.agr.astype(int).astype(str)).to_numpy()
        so = np.array([tab["opposite" + k_] for k_ in key]); ss = np.array([tab["same" + k_] for k_ in key])
        res["S3" + tag] = float(pd.Series(po * so + (1 - po) * ss).groupby(Q.link_id.to_numpy()).mean().mean())
    side = full > .5
    vals = []
    for k in range(K):  # per model, only users whose own side that model never saw: its held-out fold and the unlabelled
        use = tem[k] | ~labelled; hk = H[k][use]; sd_ = side[use]
        if sd_.sum() >= 5 and (~sd_).sum() >= 5:
            mr, md = hk[sd_].mean(0), hk[~sd_].mean(0)
            wi = np.concatenate([hk[sd_] - mr, hk[~sd_] - md]); den = np.sqrt((wi ** 2).mean() * hk.shape[1])
            if den > 0:
                vals.append(np.linalg.norm(mr - md) / den)
    res["S2"] = float(np.mean(vals)) if vals else float("nan")
    info = dict(size=size, variant=variant, hidden=h, layers=L, dropout=drop, weight=wt, label_trick=lt, week=week, auc=auc, acc=acc, n_labelled=int(labelled.sum()),
                n_users=n, epochs=epochs, seconds=round(time.time() - t0, 1), **res)
    tmp = path + ".tmp.npz"
    np.savez(tmp, full=full.astype(np.float32), pred=pred.astype(np.float32), info=json.dumps(info))
    os.replace(tmp, path)
    return path


def wanted_workers(cfg):
    """cfg workers while the 4080 week queue is running; workers_when_queue_idle once it has finished"""
    try:
        q = json.loads(Path(os.path.expanduser("~/analysis_v3/rq124_5pct/weekqueue/status.json")).read_text())
        busy = q.get("state") == "running"
    except Exception:
        busy = True
    return cfg["workers"] if busy else cfg.get("workers_when_queue_idle", cfg["workers"])


def main():
    size, mode = sys.argv[1], sys.argv[2]
    HB = ROOT / "out/heartbeat.json"
    running, failed, t0, n_done = {}, 0, time.time(), 0
    if not TABFILE.exists():
        code = ("import sys,os,json;sys.path.insert(0,os.path.expanduser('~/analysis_v3/repo'));from src.algorithms.pipeline_a import chowdhury as C;"
                "print(json.dumps({s+str(int(a))+str(int(g)):v[0] for (s,a,g),v in C.TABLE.items()}))")
        TABFILE.write_text(subprocess.run([RQPY, "-c", code], capture_output=True, text=True, check=True).stdout)

    def todo_list(cfg):
        tr = round_train(cfg, mode); tid = train_id(tr)
        cells = grid_cells(cfg) if mode in ("grid", "r1") else round2_cells(size) if mode == "r2" else chosen_cells(cfg, size)
        part = os.environ.get("GCN_PART")  # "0" or "1": this machine takes every second cell (cells split across machines)
        if part is not None:
            cells = cells[int(part)::2]
        weeks = sorted((p.stem for p in (ROOT / f"cache/{size}").glob("*.done")), key=lambda w: -(ROOT / f"cache/{size}/edges_{w}.parquet").stat().st_size)  # largest weeks first
        out = []
        for c in cells:
            d = ROOT / f"out/{size}/{tid}/{cell_name(*c)}"; d.mkdir(parents=True, exist_ok=True)
            out += [(size, *c, w, tr, str(d / f"{w}.npz")) for w in weeks]
        return out, [t for t in out if not os.path.exists(t[-1])]
    cfg = config(size)
    nw = wanted_workers(cfg); ex = ProcessPoolExecutor(nw, mp_context=get_context("spawn")); print("workers", nw, flush=True)
    last = 0
    while True:
        stop = (ROOT / "STOP").exists() or time.strftime("%F %T") >= HARD_STOP
        if time.time() - last > 30:
            try:
                cfg = config(size)
            except Exception as e:
                print("config unreadable, keeping the previous one:", e, flush=True)
            total, todo = todo_list(cfg); last = time.time()
        paused = bool(cfg.get("pause")) or (ROOT / "PAUSE").exists()
        want = wanted_workers(cfg)
        if want != nw and not running:
            ex.shutdown(); nw = want; ex = ProcessPoolExecutor(nw, mp_context=get_context("spawn")); print("workers", nw, flush=True)
        busy = {t[-1] for t in running.values()}
        while not stop and not paused and want == nw and len(running) < nw:
            nxt = next((t for t in todo if t[-1] not in busy and not os.path.exists(t[-1])), None)
            if nxt is None:
                break
            todo.remove(nxt); busy.add(nxt[-1]); running[ex.submit(run_task, nxt)] = nxt
        left = sum(not os.path.exists(t[-1]) for t in total)
        HB.write_text(json.dumps({"updated": time.strftime("%F %T"), "size": size, "mode": mode, "total": len(total), "left": left, "failed": failed,
                                  "state": "stopped" if stop else "paused" if paused else "running",
                                  "eta_h": round(left * (time.time() - t0) / n_done / 3600, 2) if n_done else None}))
        if not running:
            if stop:
                sys.exit(3)
            if left == 0:
                break
            if failed >= 10:
                sys.exit(1)
            time.sleep(30 if paused else 2); continue
        fin, _ = wait(list(running), timeout=30, return_when=FIRST_COMPLETED)
        for f in fin:
            t = running.pop(f)
            try:
                f.result(); n_done += 1
            except Exception as e:
                failed += 1; print("task failed", t[1:7], repr(e), flush=True)
    print("complete", mode, size, "new files", n_done, "failed", failed, "hours", round((time.time() - t0) / 3600, 2), flush=True)


if __name__ == "__main__":
    main()
