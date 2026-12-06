"""C (GCN S1) on synthetic SBM graphs, run on the 4080 CPU (rules: RULES.md). usage: sbm_gcn.py --prep | --run [--workers 4] [--only 5,accB73,0.6,0]"""
import sys, os, json, argparse, time
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/sna_final/sbm_gcn/code"))
import numpy as np, pandas as pd
import sbm_gen as G
ROOT = Path(os.path.expanduser("~/sna_final/sbm_gcn"))
REPS = 6
TR = dict(seeds=[0], folds=5, epochs=200, patience=20, lr=0.01, weight_decay=0.0005, val_frac=0.1, mask_frac=0.5)
def wid(i): return f"9{i:03d}-01-01"
def grid():
    i = 0
    for d in G.DEG:
        for ac in G.ACC:
            for p in G.PI:
                for r in range(REPS):
                    yield i, (d, ac, p, r); i += 1
def prep(i, t):
    d, ac, p, r = t
    R, block, _ = G.gen(d, ac, p, r)
    nodes = np.unique(np.r_[R.source.astype(int), R.target.astype(int)]); idx = {u: k for k, u in enumerate(nodes)}
    ns = R.source.astype(int).map(idx).to_numpy(); nt = R.target.astype(int).map(idx).to_numpy()
    rng = np.random.default_rng(777 + i)
    blk = block[nodes]; lab = rng.random(len(nodes)) < G.LAB_FRAC
    obs = np.where(rng.random(len(nodes)) < G.LAB_ACC, blk, 1 - blk).astype(float)
    y = np.where(lab, obs, np.nan)
    deg = np.bincount(np.r_[ns, nt], minlength=len(nodes)); cnt = deg.copy()
    N = pd.DataFrame(dict(uid=nodes.astype(np.int64), label=y, affect_share=np.nan, agree_rate=np.nan, log_comments=np.log1p(cnt), log_deg=np.log1p(deg)))
    E = pd.DataFrame(dict(ns=ns, nt=nt, link_id="t3_x", w=R.s.to_numpy(), aff=np.nan, agr=np.nan))
    (ROOT / "cache/sbm").mkdir(parents=True, exist_ok=True)
    N.to_parquet(ROOT / f"cache/sbm/nodes_{wid(i)}.parquet"); E.to_parquet(ROOT / f"cache/sbm/edges_{wid(i)}.parquet")
def tasks(only=None):
    import gcn_train as gt
    out = []
    for i, t in grid():
        if only and tuple(map(str, t)) != tuple(only): continue
        for var in ("C_signed", "C_mlp"):
            path = str(ROOT / f"out/{var}_{wid(i)}.npz")
            if not os.path.exists(path):
                out.append(("sbm", var, 32, 2, 0.3, "soft", "on", wid(i), TR, path))
    return out
def one(t):
    import gcn_train as gt
    gt.ROOT = ROOT; gt.TABFILE = ROOT / "cache/chowdhury_table.json"
    try: return gt.run_task(t)
    except Exception as e: return f"FAIL {t[1]} {t[7]} {e!r}"
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--prep", action="store_true"); ap.add_argument("--run", action="store_true"); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--only")
    a = ap.parse_args()
    (ROOT / "out").mkdir(parents=True, exist_ok=True)
    if a.prep:
        for i, t in grid(): prep(i, t)
        json.dump({wid(i): list(map(str, t)) for i, t in grid()}, open(ROOT / "grid_index.json", "w"))
    if a.run:
        from concurrent.futures import ProcessPoolExecutor
        tk = tasks(a.only.split(",") if a.only else None); print(len(tk), "tasks", flush=True)
        t0 = time.time()
        with ProcessPoolExecutor(a.workers) as ex:
            for k, r in enumerate(ex.map(one, tk)):
                if k % 10 == 0 or str(r).startswith("FAIL"): print(k, r, round(time.time() - t0), flush=True)
