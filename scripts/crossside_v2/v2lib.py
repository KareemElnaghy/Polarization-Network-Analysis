"""Workers for cross-side v2 (importable by spawn workers). load/arrays copied from scripts/crossside/cslib.py.

Unit: GT2 v3/v4 labelled replies (D:\\SNA_gt\\tmp\\gt2_v4\\compact), r/politics (sub 0) + r/PoliticalDiscussion (sub 1);
side 0 = dem = L, 1 = rep = R; types author side -> target side; thread = link_id.

Series per labelling (side per user) and reply weights w:
  assort        Newman assortativity on the 2x2 directed reply matrix e (weighted counts / total; rows = author side,
                cols = target side): r = (sum_i e_ii - sum_i a_i b_i) / (1 - sum_i a_i b_i), a = row sums, b = col sums.
                Positive = replies stay within side more than group sizes imply (separation).
  share_cross   E / (E + I); ei_index = (E - I) / (E + I)   (as scripts/crossside)
  mixed_share   share of threads with >= 2 labelled replies whose participants include both sides (as scripts/crossside)
  bridge_any    among authors with >= 2 labelled replies (label-free eligibility), share with >= 1 cross-side reply
  bridge_major  ... share whose replies are more than 50% cross-side; _L / _R = among left / right authors
Nulls: 'std' = labels permuted among all users of the unit (group sizes kept), as before; 'act' = permuted within activity
strata (users with 0 replies written; then quintiles of replies written among the others, by rank).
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
EDGES = ROOT / "data/processed/edges_clean"
EDGES05 = ROOT / "data/processed/edges_sampled/rate=0.05"
DAYS = guard.TMP / "days"
VENUE = ["politics", "PoliticalDiscussion"]
N_PERM, N_BOOT, N_PERM_WIN = 100, 200, 100
SERIES = ["assort", "share_cross", "ei_index", "mixed_share", "bridge_any", "bridge_major", "bridge_any_L", "bridge_any_R",
          "bridge_major_L", "bridge_major_R"]
WIN_SERIES = ["assort", "ei_index", "mixed_share", "bridge_any"]


def init_worker():
    guard.set_below_normal()


# ------------------------------------------------------------------ loading (copied from scripts/crossside/cslib.py)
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
    elif tag == "s20r":   # random 20% of replies (new): crc32("r20:" + id) mod 5 == 0, independent of the odd/even split
        h = np.fromiter((zlib.crc32(("r20:" + x).encode()) % 5 for x in df["comment_id"].astype(str)), np.int8, len(df))
        df = df[h == 0]
    return df.reset_index(drop=True)


def arrays(df):
    src, tgt = df["source"].to_numpy().astype(str), df["target"].to_numpy().astype(str)
    n = len(src)
    users, inv = np.unique(np.concatenate([src, tgt]), return_inverse=True)
    u_src, u_tgt = inv[:n], inv[n:]
    side_u = np.zeros(len(users), np.int8)
    side_u[u_src] = df["s_side"].to_numpy().astype(np.int8)
    side_u[u_tgt] = df["t_side"].to_numpy().astype(np.int8)
    _, t_idx = np.unique(df["link_id"].to_numpy().astype(str), return_inverse=True)
    return users, u_src, u_tgt, side_u, t_idx


def strata(u_src, n_users):
    """Activity strata per user: 0 = no replies written; 1..5 = quintiles of replies written (by rank) among the others."""
    cnt = np.bincount(u_src, minlength=n_users)
    s = np.zeros(n_users, np.int64)
    pos = cnt > 0
    r = pd.Series(cnt[pos]).rank(method="first").to_numpy()
    s[pos] = 1 + np.minimum(4, ((r - 1) * 5 // pos.sum()).astype(np.int64))
    return s


def perm_within(rng, side, st):
    out = side.copy()
    for k in np.unique(st):
        idx = np.flatnonzero(st == k)
        out[idx] = side[rng.permutation(idx)]
    return out


# ------------------------------------------------------------------ statistics
def stats(side, u_src, u_tgt, t_idx, nt, elig, n_auth, w=None, uw=None):
    """All SERIES for one labelling. elig: users with >= 2 replies written (label-free); n_auth: replies written per user;
    w: reply weights (bootstrap) and uw: user weights (bootstrap draw counts)."""
    w = np.ones(len(u_src)) if w is None else w
    ss, st = side[u_src], side[u_tgt]
    cross = ss != st
    W = w.sum()
    out = {}
    e = np.array([[w[(ss == i) & (st == j)].sum() for j in (0, 1)] for i in (0, 1)]) / W
    a, b = e.sum(1), e.sum(0)
    ab = (a * b).sum()
    out["assort"] = (np.trace(e) - ab) / (1 - ab) if ab < 1 else np.nan
    out["share_cross"] = (w * cross).sum() / W
    out["ei_index"] = 2 * out["share_cross"] - 1
    n_t = np.bincount(t_idx, weights=w, minlength=nt)
    m2 = n_t >= 2
    hasL = np.bincount(t_idx, weights=w * ((ss == 0) | (st == 0)), minlength=nt) > 0
    hasR = np.bincount(t_idx, weights=w * ((ss == 1) | (st == 1)), minlength=nt) > 0
    out["mixed_share"] = (hasL & hasR)[m2].mean() if m2.any() else np.nan
    n_users = len(side)
    ncross = np.bincount(u_src, weights=cross.astype(float), minlength=n_users)
    anyc = ncross >= 1
    major = ncross / np.maximum(n_auth, 1) > 0.5
    uwt = elig.astype(float) if uw is None else elig * uw
    for suf, msk in (("", np.ones(n_users, bool)), ("_L", side == 0), ("_R", side == 1)):
        ww = uwt * msk
        tot = ww.sum()
        out["bridge_any" + suf] = (ww * anyc).sum() / tot if tot > 0 else np.nan
        out["bridge_major" + suf] = (ww * major).sum() / tot if tot > 0 else np.nan
    return out


def summarise(real, perms, boots=None):
    res = {}
    for k in real:
        pk = np.asarray(perms[k], float)
        nm, ns = float(np.nanmean(pk)), float(np.nanstd(pk, ddof=1))
        ex = real[k] - nm
        row = {"real": float(real[k]), "null_mean": nm, "null_sd": ns, "excess": float(ex), "z": float(ex / ns) if ns > 0 else np.nan,
               "outside_null": bool(ns > 0 and abs(ex) > 2 * ns)}
        if boots is not None:
            bk = np.asarray(boots[k], float)
            lo, hi = np.nanpercentile(bk, [2.5, 97.5]) if np.isfinite(bk).any() else (np.nan, np.nan)
            row.update({"band_lo": float(lo), "band_hi": float(hi)})
        res[k] = row
    return res


def gt1_like(users, u_src, u_tgt, side, t_idx, n_perm, seed=0):
    """GT1's dissimilarity_index (src/ground_truth/dissimilarity.py, unchanged; variant b = its own thread weighting) on the
    participants (authors and targets) of the labelled replies in each thread."""
    from src.ground_truth.dissimilarity import dissimilarity_index
    rows = pd.DataFrame({"thread": np.concatenate([t_idx, t_idx]).astype(str),
                         "user": users[np.concatenate([u_src, u_tgt])],
                         "label": np.where(side[np.concatenate([u_src, u_tgt])] == 1, "rep", "dem")})
    r = dissimilarity_index(rows, n_perm=n_perm, seed=seed, min_users=50)
    return {"real": r["observed"], "null_mean": r["null_mean"], "null_sd": r["null_sd"], "excess": r["excess"],
            "z": r["excess"] / r["null_sd"] if r["null_sd"] and r["null_sd"] > 0 else np.nan,
            "outside_null": bool(r["null_sd"] and abs(r["excess"]) > 2 * r["null_sd"])}


def compute(df, seed_key, n_perm, n_boot, act_null, gt1):
    users, u_src, u_tgt, side, t_idx = arrays(df)
    nt = int(t_idx.max()) + 1
    n_auth = np.bincount(u_src, minlength=len(side))
    elig = n_auth >= 2
    args = (u_src, u_tgt, t_idx, nt, elig, n_auth)
    real = stats(side, *args)
    base = zlib.crc32(seed_key.encode())
    rng = np.random.default_rng([base, 1])
    perms = {k: [] for k in SERIES}
    for _ in range(n_perm):
        r = stats(rng.permutation(side), *args)
        for k in SERIES:
            perms[k].append(r[k])
    boots = None
    if n_boot:
        rngb = np.random.default_rng([base, 2])
        rep_ids, rep_inv = np.unique(u_src, return_inverse=True)
        R = len(rep_ids)
        boots = {k: [] for k in SERIES}
        for _ in range(n_boot):
            cnt = np.bincount(rngb.integers(0, R, R), minlength=R).astype(float)
            uw = np.zeros(len(side))
            uw[rep_ids] = cnt
            r = stats(side, *args, w=cnt[rep_inv], uw=uw)
            for k in SERIES:
                boots[k].append(r[k])
    out = {"std": summarise(real, perms, boots)}
    if act_null:
        st = strata(u_src, len(side))
        rnga = np.random.default_rng([base, 3])
        pa = {k: [] for k in SERIES}
        for _ in range(n_perm):
            r = stats(perm_within(rnga, side, st), *args)
            for k in SERIES:
                pa[k].append(r[k])
        out["act"] = summarise(real, pa)
    if gt1:
        out["gt1_like"] = gt1_like(users, u_src, u_tgt, side, t_idx, n_perm)
    meta = {"n_replies": int(len(df)), "n_users": int(len(side)), "n_users_L": int((side == 0).sum()), "n_users_R": int((side == 1).sum()),
            "n_authors": int((n_auth > 0).sum()), "n_eligible": int(elig.sum()), "n_threads": nt}
    return out, meta


def week_cell(week, tag):
    t0 = time.time()
    df = load(week, tag)
    res = {"week_start": week, "tag": tag}
    if len(df):
        out, meta = compute(df, f"crossside_v2:{week}", N_PERM, N_BOOT, act_null=True, gt1=True)
        res.update(meta)
        res["series"] = out
    res["seconds"] = round(time.time() - t0, 1)
    return res


# ------------------------------------------------------------------ daily
def day_table(week):
    """Compact rows of one week with their UTC day (from edges_clean created_utc), saved to scratch."""
    out = DAYS / f"{week}.parquet"
    if out.exists():
        return {"week": week, "rows": int(pq.ParquetFile(out).metadata.num_rows)}
    df = pd.read_parquet(COMPACT / "full" / f"{week}.parquet", columns=["comment_id", "link_id", "source", "target", "sub", "s_side", "t_side"])
    ts = pq.read_table(EDGES / f"week={week}" / "part.parquet", columns=["comment_id", "created_utc"],
                       filters=[("subreddit", "in", VENUE)]).to_pandas().drop_duplicates("comment_id")
    day = df["comment_id"].map(ts.set_index("comment_id")["created_utc"].dt.strftime("%Y-%m-%d"))
    df = df.assign(day=day.to_numpy())
    missing = int(df["day"].isna().sum())
    df = df[df["day"].notna()]
    DAYS.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    return {"week": week, "rows": int(len(df)), "missing_day": missing}


def window_cell(center, weeks_needed, gt1):
    """3-day window centred on ``center`` (center - 1 .. center + 1)."""
    t0 = time.time()
    c = pd.Timestamp(center)
    days = [(c + pd.Timedelta(days=k)).strftime("%Y-%m-%d") for k in (-1, 0, 1)]
    df = pd.concat([pd.read_parquet(DAYS / f"{w}.parquet") for w in weeks_needed], ignore_index=True)
    df = df[df["day"].isin(days)].reset_index(drop=True)
    res = {"center": center, "days": days}
    if len(df) == 0:
        return res
    out, meta = compute(df, f"crossside_v2_win:{center}", N_PERM_WIN, 0, act_null=False, gt1=gt1)
    res.update(meta)
    res["series"] = out
    res["seconds"] = round(time.time() - t0, 1)
    return res
