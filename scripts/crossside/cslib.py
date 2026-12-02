"""Per-week cross-side reply statistics (worker module; importable by spawn workers).

Unit (GT2 v3/v4, read from D:\\SNA_gt\\tmp\\gt2_v4\\compact): replies in r/politics (sub 0) + r/PoliticalDiscussion (sub 1)
with author (source) and target both labelled (set=main; 0 = dem = L, 1 = rep = R; heavy posters of the week unlabelled).
Types LL, LR, RL, RR = author side -> target side. Thread = link_id within the week.

Series (value per week):
  reply_share      E / (E + I), E = LR + RL replies, I = LL + RR      (also per subreddit: reply_share_politics/_PD)
  reply_index      (E - I) / (E + I) = 2 * reply_share - 1
  thread_eq/prop/sqrt/cap   weighted mean over threads of p_t = cross_t / labelled_t with weights 1, n_t, sqrt(n_t),
                   min(n_t, weekly 95th percentile of n_t); threads with >= 1 labelled reply (prop == reply_share exactly)
  thread_eq_min2   extra: equal weights over threads with >= 2 labelled replies
  mixed_share      share of threads with >= 2 labelled replies whose participants (authors and targets of labelled replies)
                   include both sides
  mixed_cross      extra: share of those threads with at least one cross-side reply
Null: labels permuted among users (group sizes kept), 100 draws; band: repliers resampled with replacement (200 draws, each
reply weighted by its author's draw count), as scripts/gt2_v4/v4lib.engine. Seeds from crc32("crossside:<week>").
"""
import guard  # noqa: F401

import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = guard.ROOT
COMPACT = Path(r"D:\SNA_gt\tmp\gt2_v4\compact")
EDGES05 = ROOT / "data/processed/edges_sampled/rate=0.05"
VENUE = ["politics", "PoliticalDiscussion"]
N_PERM, N_BOOT = 100, 200
SERIES = ["reply_share", "reply_index", "reply_share_politics", "reply_share_PD", "thread_eq", "thread_prop", "thread_sqrt",
          "thread_cap", "thread_eq_min2", "mixed_share", "mixed_cross"]
WEIGHTINGS = ["eq", "prop", "sqrt", "cap"]


def init_worker():
    guard.set_below_normal()


def load(week, tag):
    cols = ["comment_id", "link_id", "source", "target", "sub", "s_side", "t_side"]
    base = "s20" if tag == "s20" else "full"
    df = pd.read_parquet(COMPACT / base / f"{week}.parquet", columns=cols)
    if tag == "s05":
        ids = pq.read_table(EDGES05 / f"week={week}" / "part.parquet", columns=["comment_id"],
                            filters=[("subreddit", "in", VENUE)]).column("comment_id").to_pylist()
        df = df[df["comment_id"].isin(set(ids))]
    elif tag in ("odd", "even"):
        par = np.fromiter((zlib.crc32(x.encode()) & 1 for x in df["comment_id"].astype(str)), np.int8, len(df))
        df = df[par == (1 if tag == "odd" else 0)]
    return df.reset_index(drop=True)


def arrays(df):
    """As v4lib.unit_arrays: user index over sources and targets, side per user."""
    src, tgt = df["source"].to_numpy().astype(str), df["target"].to_numpy().astype(str)
    n = len(src)
    users, inv = np.unique(np.concatenate([src, tgt]), return_inverse=True)
    u_src, u_tgt = inv[:n], inv[n:]
    side_u = np.zeros(len(users), np.int8)
    side_u[u_src] = df["s_side"].to_numpy().astype(np.int8)
    side_u[u_tgt] = df["t_side"].to_numpy().astype(np.int8)
    _, t_idx = np.unique(df["link_id"].to_numpy().astype(str), return_inverse=True)
    return u_src, u_tgt, side_u, t_idx, df["sub"].to_numpy().astype(np.int8)


def stats(side, u_src, u_tgt, t_idx, sub, nt, w=None, detail=False):
    """All series for one labelling (side per user) and reply weights w (None = 1)."""
    w = np.ones(len(u_src)) if w is None else w
    ss, st = side[u_src], side[u_tgt]
    cross = (ss != st).astype(float)
    out = {}
    W = w.sum()
    out["reply_share"] = (w * cross).sum() / W if W > 0 else np.nan
    out["reply_index"] = 2 * out["reply_share"] - 1
    for code, name in ((0, "politics"), (1, "PD")):
        m = sub == code
        Wm = w[m].sum()
        out[f"reply_share_{name}"] = (w[m] * cross[m]).sum() / Wm if Wm > 0 else np.nan
    n_t = np.bincount(t_idx, weights=w, minlength=nt)
    c_t = np.bincount(t_idx, weights=w * cross, minlength=nt)
    v = n_t > 0
    p = np.where(v, c_t / np.where(v, n_t, 1), 0.0)
    cap = np.percentile(n_t[v], 95) if v.any() else np.nan
    wts = {"eq": v.astype(float), "prop": n_t, "sqrt": np.sqrt(n_t), "cap": np.minimum(n_t, cap)}
    for k, wt in wts.items():
        out[f"thread_{k}"] = (wt * p).sum() / wt.sum() if wt.sum() > 0 else np.nan
    m2 = n_t >= 2
    out["thread_eq_min2"] = p[m2].mean() if m2.any() else np.nan
    hasL = np.bincount(t_idx, weights=w * ((ss == 0) | (st == 0)), minlength=nt) > 0
    hasR = np.bincount(t_idx, weights=w * ((ss == 1) | (st == 1)), minlength=nt) > 0
    out["mixed_share"] = (hasL & hasR)[m2].mean() if m2.any() else np.nan
    out["mixed_cross"] = (c_t > 0)[m2].mean() if m2.any() else np.nan
    if detail:
        d = {"cap95": float(cap), "n_threads": int(v.sum()), "n_threads_min2": int(m2.sum())}
        order = np.argsort(-n_t, kind="stable")
        nv = int(v.sum())
        for k, wt in wts.items():
            contrib = wt * p
            tot = contrib.sum()
            for frac, lab in ((0.01, "top1"), (0.10, "top10")):
                top = order[:max(1, int(np.ceil(frac * nv)))]
                d[f"{k}_share_{lab}"] = float(contrib[top].sum() / tot) if tot > 0 else np.nan
                d[f"{k}_weight_{lab}"] = float(wt[top].sum() / wt.sum()) if wt.sum() > 0 else np.nan
        d["replies_top1"] = d["prop_weight_top1"]
        d["replies_top10"] = d["prop_weight_top10"]
        return out, d
    return out


def cell(week, tag):
    t0 = time.time()
    df = load(week, tag)
    res = {"week_start": week, "tag": tag, "n_replies": int(len(df))}
    if len(df) == 0:
        return res
    u_src, u_tgt, side, t_idx, sub = arrays(df)
    nt = int(t_idx.max()) + 1
    res.update({"n_users": int(len(side)), "n_users_L": int((side == 0).sum()), "n_users_R": int((side == 1).sum()),
                "n_repliers": int(len(np.unique(u_src))), "n_replies_politics": int((sub == 0).sum()),
                "n_replies_PD": int((sub == 1).sum())})
    real, detail = stats(side, u_src, u_tgt, t_idx, sub, nt, detail=True)
    res["detail"] = detail
    base = zlib.crc32(f"crossside:{week}".encode())
    rng = np.random.default_rng([base, 1])
    perms = {k: np.empty(N_PERM) for k in SERIES}
    for b in range(N_PERM):
        r = stats(rng.permutation(side), u_src, u_tgt, t_idx, sub, nt)
        for k in SERIES:
            perms[k][b] = r[k]
    rngb = np.random.default_rng([base, 2])
    rep_ids, rep_inv = np.unique(u_src, return_inverse=True)
    R = len(rep_ids)
    boots = {k: np.empty(N_BOOT) for k in SERIES}
    for b in range(N_BOOT):
        cnt = np.bincount(rngb.integers(0, R, R), minlength=R).astype(float)
        r = stats(side, u_src, u_tgt, t_idx, sub, nt, w=cnt[rep_inv])
        for k in SERIES:
            boots[k][b] = r[k]
    res["series"] = {}
    for k in SERIES:
        pk, bk = perms[k], boots[k]
        nm = float(np.nanmean(pk))
        ns = float(np.nanstd(pk, ddof=1))
        ex = real[k] - nm
        lo, hi = np.nanpercentile(bk, [2.5, 97.5]) if np.isfinite(bk).any() else (np.nan, np.nan)
        res["series"][k] = {"real": float(real[k]), "null_mean": nm, "null_sd": ns, "excess": float(ex),
                            "z": float(ex / ns) if ns > 0 else np.nan, "band_lo": float(lo), "band_hi": float(hi),
                            "outside_null": bool(ns > 0 and abs(ex) > 2 * ns)}
    res["seconds"] = round(time.time() - t0, 1)
    return res
