"""Synthetic signed SBM (rules: D:/SNA_final/sbm/RULES.md). Returns reply-level table + node table."""
import numpy as np, pandas as pd, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
NN = {"5": 5000, "20": 5000}; MM = {"5": 5300, "20": 9500}  # calibrated so the GIANT component has mean degree ~3.25 / ~4.75
DEG = {"5": 3.25, "20": 4.75}
ACC = {"acc100": 1.0, "accB73": 0.73, "accA3_70": 0.70, "acc50": 0.5}
PI = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
LAB_FRAC, LAB_ACC = 0.30, 0.70

def gen(dens, accname, pi, rep, N=None, m_target=None):
    N = N or NN[dens]
    seed = int(f"{dens}{int(round(pi*10)):02d}{rep:02d}")  # same graph+true signs across acc levels; noise seeded by acc too
    rng = np.random.default_rng(seed)
    block = rng.permutation(np.r_[np.zeros(N // 2, int), np.ones(N - N // 2, int)])
    act = rng.lognormal(0, 1, N); p = act / act.sum()
    m_target = m_target or MM[dens]
    # oversample then dedupe; endpoints in same block w.p. 0.5 -> draw a, then b from same/other block by activity
    a = rng.choice(N, 3 * m_target, p=p)
    same = rng.random(len(a)) < 0.5
    b = np.empty_like(a)
    # simple vectorised version: target block per draw, then sample inside that block
    tb = np.where(same, block[a], 1 - block[a])
    for blk in (0, 1):
        pool = np.flatnonzero(block == blk); pp = act[pool] / act[pool].sum()
        k = np.flatnonzero(tb == blk); b[k] = rng.choice(pool, len(k), p=pp)
    ok = a != b
    lo, hi = np.minimum(a, b)[ok], np.maximum(a, b)[ok]
    key = pd.unique(lo.astype(np.int64) * N + hi)[:m_target]
    lo, hi = key // N, key % N
    g = sp.coo_matrix((np.ones(len(lo)), (lo, hi)), shape=(N, N))
    _, lab = connected_components(g, directed=False)
    big = np.argmax(np.bincount(lab[np.r_[lo, hi]]))
    keep = lab[lo] == big; lo, hi = lo[keep], hi[keep]
    k = 1 + rng.poisson(0.71, len(lo))
    pair = np.repeat(np.arange(len(lo)), k)
    src = np.where(rng.random(len(pair)) < 0.5, lo[pair], hi[pair]); tgt = np.where(src == lo[pair], hi[pair], lo[pair])
    consistent = np.where(block[src] == block[tgt], 1, -1)
    rnd = rng.choice([-1, 1], len(pair))
    true = np.where(rng.random(len(pair)) < pi, consistent, rnd)
    nrng = np.random.default_rng(seed * 10 + int(ACC[accname] * 100))
    obs = np.where(nrng.random(len(pair)) < ACC[accname], true, -true)
    R = pd.DataFrame({"source": src.astype(str), "target": tgt.astype(str), "s": obs.astype(float), "s_true": true})
    return R, block, rng
