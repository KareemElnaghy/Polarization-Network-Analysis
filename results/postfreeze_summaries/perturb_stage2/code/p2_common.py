"""Perturbation stage 2 shared helpers (4080). POST-FREEZE, EXPLORATORY. Rules: results/postfreeze_summaries/perturb/RULES_stage2.md.
Perturbation functions are copied unchanged from scripts/final_overnight/w5_perturb.py (stage 1)."""
import os, sys, time, json
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[k] = "1"
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.expanduser("~/analysis_v3/rq124_5pct/cache/numba"))
import numpy as np, pandas as pd, scipy.sparse as sp
from pathlib import Path
from scipy.sparse.csgraph import connected_components
ROOT = Path(os.path.expanduser("~/sna_final/perturb_stage2"))
DEAD = time.mktime(time.strptime("2026-12-06 21:30", "%Y-%m-%d %H:%M"))
SETTINGS = ([("none", 0)] + [("dropout", p) for p in (10, 30, 50, 70, 90)] + [("rewire", 1), ("cluster", -50), ("cluster", 50), ("signshuffle", 1), ("flipwithin", 1),
            ("tophubs", 1), ("topthreads", 1), ("window", 2), ("window", 4)])
SW = Path(os.path.expanduser("~/sna_final/speccurve"))
GC = Path(os.path.expanduser("~/sna_final/gcn_c_v2"))
def weeks20(): return sorted(p.stem for p in (SW / "weeks_20pct").glob("*.parquet"))
def weeks5(): return sorted(p.stem for p in (SW / "weeks_5pct").glob("*.parquet"))


def claim(f):
    """atomic claim of a task (lock file); stale locks (no result after 40 min) are taken over"""
    lk = Path(str(f) + ".lock")
    try:
        fd = os.open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, f"{os.getpid()} {time.time()}".encode()); os.close(fd); return True
    except FileExistsError:
        try:
            if time.time() - lk.stat().st_mtime > 2400:
                os.utime(lk); return True
        except FileNotFoundError: pass
        return False


def regraph(nodes, u, v, w):
    n = len(nodes)
    if len(u) == 0: return None, None
    A = sp.coo_matrix((np.ones(len(u)), (u, v)), shape=(n, n))
    _, lab = connected_components(A, directed=False)
    big = np.argmax(np.bincount(lab[np.r_[u, v]]))
    k = lab[u] == big
    keepn = np.unique(np.r_[u[k], v[k]]); nm = -np.ones(n, int); nm[keepn] = np.arange(len(keepn))
    return {"nodes": nodes[keepn], "u": nm[u[k]], "v": nm[v[k]], "count": np.ones(k.sum())}, w[k]


def swap_rewire(u, v, rng, steps, target_dir=0, goal=None):
    m = len(u); u = u.copy(); v = v.copy(); adj = {}
    for a, b in zip(u, v): adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    cn = lambda a, b: len(adj[a] & adj[b])
    T = sum(cn(a, b) for a, b in zip(u, v)) / 3.0; T0 = max(T, 1e-9)
    for _ in range(steps):
        if target_dir and ((target_dir < 0 and T <= goal * T0) or (target_dir > 0 and T >= goal * T0)): break
        i, j = rng.integers(m, size=2)
        a, b, c, d = u[i], v[i], u[j], v[j]
        if rng.random() < 0.5: c, d = d, c
        if len({a, b, c, d}) < 4 or d in adj[a] or b in adj[c]: continue
        dT = -cn(a, b)
        adj[a].discard(b); adj[b].discard(a)
        dT -= cn(c, d); adj[c].discard(d); adj[d].discard(c)
        dT += cn(a, d); adj[a].add(d); adj[d].add(a)
        dT += cn(c, b); adj[c].add(b); adj[b].add(c)
        if target_dir and dT * target_dir < 0:
            adj[a].discard(d); adj[d].discard(a); adj[c].discard(b); adj[b].discard(c)
            adj[a].add(b); adj[b].add(a); adj[c].add(d); adj[d].add(c); continue
        T += dT; u[i], v[i], u[j], v[j] = a, d, c, b
    return u, v, T / T0


def side_of(week, size="20pct"):
    """side per user-week = label_final of the C node cache (A's final stance, majority of the user's labelled comments that week = sign of the Dem-Rep count, as stage 1 used);
    Series uid -> +1 (Dem) / -1 (Rep); unlabelled / tied users dropped"""
    n = pd.read_parquet(GC / f"cache/{size}/nodes_{week}.parquet", columns=["uid", "label_final"])
    n = n[n.label_final.notna()]
    return pd.Series(np.where(n.label_final.to_numpy() == 0, 1.0, -1.0), index=n.uid.to_numpy())
