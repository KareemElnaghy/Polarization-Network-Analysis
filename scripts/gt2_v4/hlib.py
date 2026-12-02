"""S7c workers for GT2 v4: hypothesis tests, weekly (per week) and pooled over the year (per measure).
Uses the v4lib engine (same permutation / bootstrap machinery as v3). CPU only."""
from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import numpy as np  # noqa: E402

import v4lib as L  # noqa: E402

f2 = L.f2


def summ(rv, pv=None, bv=None) -> dict:
    """value; null mean/sd, excess, z from permutation values pv; bootstrap 95% band from bv."""
    out = {"value": f2(rv)}
    with np.errstate(all="ignore"):
        if pv is not None and np.isfinite(pv).sum() > 1:
            nm, ns = np.nanmean(pv), np.nanstd(pv, ddof=1)
            out.update({"null_mean": f2(nm), "null_sd": f2(ns), "excess": f2(rv - nm),
                        "z": f2((rv - nm) / ns) if ns > 0 else None})
        if bv is not None and np.isfinite(bv).any():
            lo, hi = np.nanpercentile(bv, [2.5, 97.5])
            out.update({"boot_lo": f2(lo), "boot_hi": f2(hi)})
    return out


def derive(arr: dict) -> dict:
    """arr: name -> (real[4], perms[n,4], boots[n,4]); quads 0 half_L, 1 half_R, 2 gap, 3 abs_gap."""
    res = {}

    def g(n, q=2):
        r, p, b = arr[n]
        return r[q], p[:, q], b[:, q]
    for m in L.MEASURES:
        if f"{m}_main" in arr:
            res[f"gap_{m}"] = summ(*g(f"{m}_main"))
        if f"{m}_main" in arr and f"{m}_thread" in arr:
            a, t = g(f"{m}_main"), g(f"{m}_thread")
            res[f"H1_between_{m}"] = summ(a[0] - t[0], a[1] - t[1], a[2] - t[2])
            res[f"gap_thread_{m}"] = summ(*t)
            with np.errstate(all="ignore"):
                res[f"H1_share_within_{m}"] = summ(t[0] / a[0], None, t[2] / a[2])
            for si in (0, 1):
                if f"{m}_main_sub{si}" in arr and f"{m}_thread_sub{si}" in arr:
                    a2, t2 = g(f"{m}_main_sub{si}"), g(f"{m}_thread_sub{si}")
                    with np.errstate(all="ignore"):
                        res[f"H1_share_within_{m}_sub{si}"] = summ(t2[0] / a2[0], None, t2[2] / a2[2])
                    res[f"gap_{m}_sub{si}"] = summ(*a2)
    for n in ("dict_main", "dict_parent", "dict_thread"):
        if n in arr:
            r, p, b = arr[n]
            res[f"H2_LmR_{n}"] = summ(r[0] - r[1], p[:, 0] - p[:, 1], b[:, 0] - b[:, 1])
            res[f"H2_halfL_{n}"] = summ(r[0], p[:, 0], b[:, 0])
            res[f"H2_halfR_{n}"] = summ(r[1], p[:, 1], b[:, 1])
    if "vote_t1" in arr and "vote_t3" in arr:
        a, c = g("vote_t1"), g("vote_t3")
        res["H3_tercile_diff"] = summ(c[0] - a[0], c[1] - a[1], c[2] - a[2])
        for k in ("vote_t1", "vote_t2", "vote_t3"):
            if k in arr:
                res[f"H3_gap_{k}"] = summ(*g(k))
    return res


def h_values(df, link_codes, n_links, par_codes, n_par, cuts, measures, sub=None, with_subs=False):
    V, dyn = {}, {}
    for m in measures:
        if m == "dict":
            nt_ = df["ntok"].to_numpy().astype(float)
            with np.errstate(all="ignore"):
                v = np.where(nt_ > 0, df["nmatch"].to_numpy() / nt_, np.nan)
        else:
            v = df[m].to_numpy().astype(float)
        ok = np.isfinite(v)
        cnt = np.bincount(link_codes[ok], minlength=n_links)
        thr = L.demean(link_codes, v, ok & (cnt[link_codes] >= 2), n_links)   # as thlib.thread_demean (min 2)
        V[f"{m}_main"], V[f"{m}_thread"] = v, thr
        if with_subs:
            for si in (0, 1):
                msk = sub == si
                V[f"{m}_main_sub{si}"] = np.where(msk, v, np.nan)
                V[f"{m}_thread_sub{si}"] = np.where(msk, thr, np.nan)
        if m == "dict":
            dyn["dict_parent"] = L.both_types_demean(par_codes, n_par, v)
        if m == "vote" and cuts is not None:
            tn = df["thread_n_all"].to_numpy()
            V["vote_t1"] = np.where(tn <= cuts[0], v, np.nan)
            V["vote_t2"] = np.where((tn > cuts[0]) & (tn <= cuts[1]), v, np.nan)
            V["vote_t3"] = np.where(tn > cuts[1], v, np.nan)
    return V, dyn


def as_arrays(out: dict) -> dict:
    names, real, perms, boots = out.pop("_arrays")
    return {n: (real[i], perms[:, i, :], boots[:, i, :]) for i, n in enumerate(names)}


def h_week(job: dict) -> dict:
    L.belownormal()
    t0 = time.time()
    out = Path(job["out"])
    if out.exists() and not job.get("dry"):
        return json.loads(out.read_text(encoding="utf-8"))
    df = job["df"] if job.get("dry") else L.load_compact(job["cdir"], "full", job["week"])
    res = {"week": job["week"]}
    if len(df):
        u_src, u_tgt, side_u = L.unit_arrays(df)
        lc, li = np.unique(df["link_id"].to_numpy().astype(str), return_inverse=True)
        pc, pi = np.unique(df["parent_comment_id"].to_numpy().astype(str), return_inverse=True)
        V, dyn = h_values(df, li, len(lc), pi, len(pc), job.get("cuts"), L.MEASURES, sub=df["sub"].to_numpy(), with_subs=True)
        r = L.engine(u_src, u_tgt, side_u, V, "h:" + job["week"], dyn=dyn, return_arrays=True)
        res["derived"] = derive(as_arrays(r))
    res["seconds"] = round(time.time() - t0, 1)
    res["peak_gb"] = L.peak_gb()
    if not job.get("dry"):
        L.write_json_atomic(res, out)
    return res


def r2_decomp(y, typ, grp) -> dict:
    """Reply-level R-squared: direction type alone, thread fixed effects alone, both, and type added after threads."""
    ok = np.isfinite(y)
    y, t, g = y[ok], typ[ok], grp[ok]
    ybar = y.mean()
    sst = ((y - ybar) ** 2).sum()
    tm = np.bincount(t, y, minlength=4) / np.maximum(np.bincount(t, minlength=4), 1)
    r2_side = ((tm[t] - ybar) ** 2).sum() / sst
    _, gi = np.unique(g, return_inverse=True)
    ng = np.bincount(gi)
    gm = np.bincount(gi, y) / ng
    yd = y - gm[gi]
    r2_thr = 1 - (yd ** 2).sum() / sst
    X = np.stack([(t == k).astype(float) for k in (1, 2, 3)], 1)
    Xd = X - np.stack([np.bincount(gi, X[:, j]) / ng for j in range(3)], 1)[gi]
    beta = np.linalg.lstsq(Xd, yd, rcond=None)[0]
    r2_both = 1 - ((yd - Xd @ beta) ** 2).sum() / sst
    return {"r2_side": f2(r2_side), "r2_thread": f2(r2_thr), "r2_both": f2(r2_both),
            "r2_side_added_after_threads": f2(r2_both - r2_thr), "n": int(len(y)), "n_threads": int(len(ng)),
            "n_singleton_threads": int((ng == 1).sum())}


def h_pooled(job: dict) -> dict:
    """Whole year pooled for one measure: labels permuted among all users of the year (100), users resampled (200)."""
    import pandas as pd
    L.belownormal()
    t0 = time.time()
    out = Path(job["out"])
    if out.exists() and not job.get("dry"):
        return json.loads(out.read_text(encoding="utf-8"))
    m = job["measure"]
    cols = ["source", "target", "s_side", "t_side", "sub", "link_id", "parent_comment_id", "thread_n_all"] + \
        (["ntok", "nmatch"] if m == "dict" else [m])
    aidx = pd.Index(pd.read_parquet(job["labels_path"], columns=["author"])["author"].astype(str))
    parts, li_all, pi_all, us, ut = [], [], [], [], []
    off_l = off_p = 0
    for w in job["weeks"]:
        d = job["df"][cols] if job.get("dry") else L.load_compact(job["cdir"], "full", w, cols)
        if not len(d):
            continue
        _, li = np.unique(d["link_id"].to_numpy().astype(str), return_inverse=True)
        _, pi = np.unique(d["parent_comment_id"].to_numpy().astype(str), return_inverse=True)
        li_all.append(li + off_l)
        pi_all.append(pi + off_p)
        off_l += int(li.max()) + 1
        off_p += int(pi.max()) + 1
        us.append(aidx.get_indexer(d["source"].astype(str)))
        ut.append(aidx.get_indexer(d["target"].astype(str)))
        parts.append(d.drop(columns=["source", "target", "link_id", "parent_comment_id"]))
    df = pd.concat(parts, ignore_index=True)
    del parts
    li, pi = np.concatenate(li_all), np.concatenate(pi_all)
    s_idx, t_idx = np.concatenate(us), np.concatenate(ut)
    n = len(s_idx)
    uids, inv = np.unique(np.concatenate([s_idx, t_idx]), return_inverse=True)
    u_src, u_tgt = inv[:n], inv[n:]
    side_u = np.zeros(len(uids), np.int8)
    side_u[u_src] = df["s_side"].to_numpy().astype(np.int8)
    side_u[u_tgt] = df["t_side"].to_numpy().astype(np.int8)
    V, dyn = h_values(df, li, off_l, pi, off_p, job.get("cuts") if m == "vote" else None, (m,),
                      sub=df["sub"].to_numpy(), with_subs=True)
    typ = 2 * side_u[u_src].astype(np.int64) + side_u[u_tgt]
    r2 = r2_decomp(V[f"{m}_main"], typ, li)
    sub = df["sub"].to_numpy()
    r2_sub = {f"sub{si}": r2_decomp(np.where(sub == si, V[f"{m}_main"], np.nan), typ, li) for si in (0, 1)}
    r = L.engine(u_src, u_tgt, side_u, V, "hpool:" + m, dyn=dyn, return_arrays=True,
                 n_perm=job.get("n_perm", 100), n_boot=job.get("n_boot", 200))
    arr = as_arrays(r)
    res = {"measure": m, "n_replies": int(n), "n_users": int(len(uids)), "r2": r2, "r2_by_sub": r2_sub,
           "derived": derive(arr), "seconds": round(time.time() - t0, 1), "peak_gb": L.peak_gb()}
    if not job.get("dry"):
        L.write_json_atomic(res, out)
    return res
