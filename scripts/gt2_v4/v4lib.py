"""Worker code for the GT2 v4 compute bundle (importable, so Windows spawn workers can unpickle task functions).

Reuses scripts/gt2_v3/gt2lib.py (tokeniser, Matcher, typed_means, seeds, unit definition) and
scripts/gt2_v3_thread/thlib.py (thread_demean, entry_index) unchanged. CPU only.

Stage 0 ``build_week``: one week of edges -> compact per-reply table of the labelled unit (exactly v3's unit:
venue = politics + PoliticalDiscussion, both ends labelled with set=main, heavy posters of the week unlabelled),
plus per-week side counts (S6) and per-word accumulators (S5). s20 = the same rows filtered to the 20% sample ids.
Stages S1/S3/S4/S5 per-week workers read the compact table; S2 reads all weeks of one measure.
"""
from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import html  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import zlib  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT / "scripts" / "gt2_v3"), str(ROOT / "scripts" / "gt2_v3_thread")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import gt2lib as G  # noqa: E402
import thlib as TH  # noqa: E402

MEASURES = G.MEASURES          # dict, contro, vote
QN = ("half_L", "half_R", "gap", "abs_gap")
TYPES = ("LL", "LR", "RL", "RR")
BELOW_NORMAL = 0x4000


def belownormal() -> None:
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        try:
            import ctypes
            k = ctypes.windll.kernel32
            k.SetPriorityClass(k.GetCurrentProcess(), BELOW_NORMAL)
        except Exception:
            pass


f2 = G.f2
write_json_atomic = G.write_json_atomic
peak_gb = G.peak_gb


# ============================================================================ text helpers (same steps as G.tokenize)
def clean_lower(text) -> str:
    if not isinstance(text, str) or not text:
        return ""
    t = text.lower().replace("’", "'").replace("‘", "'")
    t = "\n".join(line for line in t.split("\n") if not line.lstrip().startswith(">"))
    t = G.URL_RE.sub(" ", t)
    return G.REMOVED_RE.sub(" ", t)


def unm_regex(unm: list[str]):
    if not unm:
        return None
    alts = "|".join(re.escape(w) for w in sorted(unm, key=len, reverse=True))
    return re.compile(r"(?<![a-z0-9'])(?:" + alts + r")(?![a-z0-9'])")


def texts_of(d):
    bc = d["body_clean"]
    miss = bc.isna()
    if miss.any():
        bc = bc.copy()
        bc[miss] = d.loc[miss, "body"].map(lambda x: html.unescape(x) if isinstance(x, str) else "")
    return bc


# ============================================================================ stage 0: compact table
def compact_paths(cdir: Path, tag: str, week: str) -> dict:
    d = Path(cdir) / tag
    return {"pq": d / f"{week}.parquet", "words": d / f"{week}.words.npz", "meta": d / f"{week}.meta.json"}


def build_week(job: dict) -> dict:
    """Edges of one week -> compact labelled-unit table (full and s20), side counts, word accumulators."""
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq

    belownormal()
    t0 = time.time()
    week = job["week"]
    pf = compact_paths(job["cdir"], "full", week)
    ps = compact_paths(job["cdir"], "s20", week)
    if pf["meta"].exists() and ps["meta"].exists() and not job.get("dry"):
        return json.loads(pf["meta"].read_text(encoding="utf-8"))
    words, top, unm = job["dict_words"], set(job["top_words"]), job["unm"]

    lab = pd.read_parquet(job["labels_path"], columns=["author", "side"])
    side_map = dict(zip(lab["author"].astype(str), (lab["side"] == "rep").astype(np.int8)))
    heavy = set(pd.read_parquet(job["heavy_path"], filters=[("week_start", "==", week)], columns=["author"])["author"])
    cols = ["comment_id", "parent_comment_id", "link_id", "source", "target", "created_utc", "subreddit", "body_clean", "body"]
    venue = pq.read_table(job["edge_path"], columns=cols, filters=[("subreddit", "in", list(G.VENUE))]).to_pandas()
    sub = (venue["subreddit"] == "PoliticalDiscussion").to_numpy().astype(np.int8)

    # ---- raw shards: score, controversiality, active authors (as v3) ----
    sroot = Path(job["shard_root"])
    files = sorted((sroot / "venue" / f"week={week}").glob("*.parquet"))
    raw = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else \
        pd.DataFrame({"id": [], "sub": [], "score": [], "contro": []})
    raw = raw.drop_duplicates("id").set_index("id")
    afiles = sorted((sroot / "authors" / f"week={week}").glob("*.parquet"))
    au = pd.concat([pd.read_parquet(f) for f in afiles], ignore_index=True).drop_duplicates() if afiles else \
        pd.DataFrame({"sub": [], "author": []})
    active = au.groupby("sub")["author"].nunique().to_dict()
    score = venue["comment_id"].map(raw["score"]).astype("float64").to_numpy()
    contro = venue["comment_id"].map(raw["contro"]).astype("float64").to_numpy()
    del raw
    denom = np.where(sub == 0, active.get(0, np.nan), active.get(1, np.nan)).astype(float)
    with np.errstate(all="ignore"):
        vote = score / denom

    # ---- thread size and score percentile within thread (all venue replies of the week) ----
    link = venue["link_id"].astype(str).to_numpy()
    lcodes, linv = np.unique(link, return_inverse=True)
    thread_n_all = np.bincount(linv, minlength=len(lcodes))[linv].astype(np.int32)
    sc = pd.Series(score)
    okv = sc.notna().to_numpy()
    nvalid_t = np.bincount(linv[okv], minlength=len(lcodes))[linv]
    pct = sc.groupby(linv).rank(pct=True, method="average").to_numpy(dtype=float, copy=True)
    pct[nvalid_t < 2] = np.nan   # a percentile inside a one-reply thread carries no information

    # ---- S6 side counts on all venue replies (raw labels, no heavy exclusion) ----
    s_raw = venue["source"].map(side_map).to_numpy(dtype=float)
    t_raw = venue["target"].map(side_map).to_numpy(dtype=float)
    meta: dict = {"week": week, "n_venue": int(len(venue))}
    au_side = au["author"].astype(str).map(side_map)
    for si, sname in ((None, "all"), (0, "politics"), (1, "PoliticalDiscussion")):
        msk = np.ones(len(venue), bool) if si is None else (sub == si)
        am = np.ones(len(au), bool) if si is None else (au["sub"].to_numpy() == si)
        aus = au.loc[am, ["author"]].assign(side=au_side[am].to_numpy()).drop_duplicates("author")
        d = {"active_all": int(len(aus)), "active_L": int((aus["side"] == 0).sum()), "active_R": int((aus["side"] == 1).sum())}
        for nm, arr in (("auth", s_raw), ("tgt", t_raw)):
            a = arr[msk]
            d[f"replies_{nm}_L"] = int((a == 0).sum())
            d[f"replies_{nm}_R"] = int((a == 1).sum())
            d[f"replies_{nm}_U"] = int(np.isnan(a).sum())
        a = s_raw[msk]
        for side, code in (("L", 0), ("R", 1)):
            mm = a == code
            for vn, vv in (("score", score[msk]), ("contro", contro[msk])):
                ok = mm & np.isfinite(vv)
                d[f"sum_{vn}_{side}"] = float(vv[ok].sum())
                d[f"n_{vn}_{side}"] = int(ok.sum())
        # replies per thread by author side (threads with at least one labelled-author reply)
        li = linv[msk]
        nl = np.bincount(li[a == 0], minlength=len(lcodes))
        nr = np.bincount(li[a == 1], minlength=len(lcodes))
        anyt = (nl + nr) > 0
        d["threads_with_labelled"] = int(anyt.sum())
        d["sum_thread_L"] = int(nl[anyt].sum())
        d["sum_thread_R"] = int(nr[anyt].sum())
        d["threads_L_majority"] = int((nl > nr).sum())
        d["threads_R_majority"] = int((nr > nl).sum())
        meta[sname] = d
    meta["active_politics"], meta["active_PoliticalDiscussion"] = int(active.get(0, 0)), int(active.get(1, 0))
    del au

    # ---- labelled unit exactly as v3 (heavy posters of the week count as unlabelled at both ends) ----
    src_s = venue["source"]
    tgt_s = venue["target"]
    s_side = pd.Series(s_raw).where(~src_s.isin(heavy).to_numpy())
    t_side = pd.Series(t_raw).where(~tgt_s.isin(heavy).to_numpy())
    lab_mask = (s_side.notna() & t_side.notna()).to_numpy()
    idx = np.flatnonzero(lab_mask)
    V = venue.iloc[idx].reset_index(drop=True)
    ss = s_side.to_numpy()[idx].astype(np.int8)
    ts = t_side.to_numpy()[idx].astype(np.int8)
    typ = 2 * ss.astype(np.int64) + ts
    subl = sub[idx]

    # ---- dictionary counts per reply + word accumulators ----
    mt = G.Matcher(words)
    names, look = TH.entry_index(words)
    E = len(names)
    rx = unm_regex(unm)
    n = len(V)
    ntok = np.zeros(n, np.int32)
    nmatch = np.zeros(n, np.int32)
    ntop = np.zeros(n, np.int32)
    nunm = np.zeros(n, np.int32)
    acc_rate = np.zeros((2, 4, E))
    acc_cnt = np.zeros((2, 4, E))
    den_rep = np.zeros((2, 4))
    den_tok = np.zeros((2, 4))
    for i, x in enumerate(texts_of(V)):
        toks = G.tokenize(x)
        k = len(toks)
        ntok[i] = k
        if rx is not None:
            nunm[i] = len(rx.findall(clean_lower(x)))
        if not k:
            continue
        s_i, t_i = subl[i], typ[i]
        den_rep[s_i, t_i] += 1
        den_tok[s_i, t_i] += k
        for tk in toks:
            if mt.hit(tk):
                nmatch[i] += 1
                if tk in top:
                    ntop[i] += 1
                e = look(tk)
                if e >= 0:
                    acc_rate[s_i, t_i, e] += 1.0 / k
                    acc_cnt[s_i, t_i, e] += 1.0
    created = V["created_utc"]
    month = created.dt.strftime("%Y-%m").to_numpy() if hasattr(created, "dt") else np.full(n, week[:7])
    out = pd.DataFrame({
        "comment_id": V["comment_id"].astype(str).to_numpy(), "parent_comment_id": V["parent_comment_id"].astype(str).to_numpy(),
        "link_id": V["link_id"].astype(str).to_numpy(), "source": V["source"].astype(str).to_numpy(),
        "target": V["target"].astype(str).to_numpy(), "sub": subl, "s_side": ss, "t_side": ts, "month": month,
        "ntok": ntok, "nmatch": nmatch, "ntop": ntop, "nunm": nunm, "score": score[idx], "contro": contro[idx],
        "vote": vote[idx], "score_pct": pct[idx], "thread_n_all": thread_n_all[idx]})
    cnt = np.bincount(typ, minlength=4)
    meta.update({"n_labelled": int(n), **{f"n_{t}": int(cnt[j]) for j, t in enumerate(TYPES)},
                 "n_heavy_users": len(heavy)})

    # ---- 20% sample: same rows, filtered to the sampled comment ids ----
    sp = Path(job["s20_edge_path"])
    s20_ids = set(pq.read_table(sp, columns=["comment_id"], filters=[("subreddit", "in", list(G.VENUE))])
                  .column(0).to_pylist()) if sp.exists() else set()
    in20 = out["comment_id"].isin(s20_ids).to_numpy()
    meta["s20_ids_venue"] = len(s20_ids)
    meta["s20_rows"] = int(in20.sum())
    meta["seconds"] = round(time.time() - t0, 1)
    meta["peak_gb"] = peak_gb()
    if job.get("dry"):
        return {"meta": meta, "df": out, "in20": in20, "acc": (names, acc_rate, acc_cnt, den_rep, den_tok)}
    for tag, frame in (("full", out), ("s20", out[in20].reset_index(drop=True))):
        p = compact_paths(job["cdir"], tag, week)
        p["pq"].parent.mkdir(parents=True, exist_ok=True)
        tmp = p["pq"].with_suffix(".tmp")
        pq.write_table(pa.Table.from_pandas(frame, preserve_index=False), tmp)
        os.replace(tmp, p["pq"])
    np.savez(compact_paths(job["cdir"], "full", week)["words"].with_suffix(".tmp.npz"),
             rate=acc_rate, cnt=acc_cnt, den_rep=den_rep, den_tok=den_tok)
    os.replace(compact_paths(job["cdir"], "full", week)["words"].with_suffix(".tmp.npz"), pf["words"])
    write_json_atomic({"names": names}, Path(job["cdir"]) / "full" / "word_names.json")
    write_json_atomic({"week": week, "n_labelled": int(in20.sum())}, ps["meta"])
    write_json_atomic(meta, pf["meta"])
    return meta


# ============================================================================ statistics engine
def quads(m: np.ndarray) -> np.ndarray:
    hl = m[1] - m[0]
    hr = m[2] - m[3]
    return np.array([hl, hr, (hl + hr) / 2, (abs(hl) + abs(hr)) / 2])


def demean(groups: np.ndarray, v: np.ndarray, keep: np.ndarray, ngroups: int) -> np.ndarray:
    n = np.bincount(groups[keep], minlength=ngroups)
    s = np.bincount(groups[keep], weights=v[keep], minlength=ngroups)
    out = np.full(len(v), np.nan)
    with np.errstate(all="ignore"):
        out[keep] = v[keep] - (s / n)[groups[keep]]
    return out


def both_types_demean(groups: np.ndarray, ngroups: int, v: np.ndarray, min_each: int = 1):
    """Label-dependent variant: keep groups with >= min_each cross-side and same-side valid replies, demean within."""
    ok = np.isfinite(v)

    def f(t):
        cross = (t == 1) | (t == 2)
        nc = np.bincount(groups[ok & cross], minlength=ngroups)
        ns = np.bincount(groups[ok & ~cross], minlength=ngroups)
        keep = ok & (nc[groups] >= min_each) & (ns[groups] >= min_each)
        return demean(groups, v, keep, ngroups)
    return f


def unit_arrays(df):
    src = df["source"].to_numpy().astype(str)
    tgt = df["target"].to_numpy().astype(str)
    n = len(src)
    users, inv = np.unique(np.concatenate([src, tgt]), return_inverse=True)
    u_src, u_tgt = inv[:n], inv[n:]
    side_u = np.zeros(len(users), np.int8)
    side_u[u_src] = df["s_side"].to_numpy().astype(np.int8)
    side_u[u_tgt] = df["t_side"].to_numpy().astype(np.int8)
    return u_src, u_tgt, side_u


def engine(u_src, u_tgt, side_u, V: dict, seed_key: str, W: dict | None = None, dyn: dict | None = None,
           store_perms: bool = False, n_perm: int = G.N_PERM, n_boot: int = G.N_BOOT, return_arrays: bool = False) -> dict:
    """Shuffled-label null and user bootstrap as gt2lib.null_and_boot (same seeds and draws), but returning the
    four quantities half_L, half_R, gap, abs_gap. V: label-free values; W: optional base weights per name;
    dyn: label-dependent values f(typ) -> array (recomputed in every permutation; fixed at the real labels in
    the bootstrap)."""
    W = W or {}
    dyn = dyn or {}
    typ = 2 * side_u[u_src].astype(np.int64) + side_u[u_tgt]
    names = list(V) + list(dyn)

    def ev(t, vals, bw=None):
        res = np.full((len(names), 4), np.nan)
        means = np.full((len(names), 4), np.nan)
        for j, k in enumerate(names):
            v = vals[k]
            ok = np.isfinite(v)
            w = W.get(k)
            if bw is not None:
                w = bw if w is None else w * bw
            m = G.typed_means(t, v, ok, w)
            means[j] = m
            res[j] = quads(m)
        return res, means

    real_vals = dict(V)
    for k, f in dyn.items():
        real_vals[k] = f(typ)
    real, real_means = ev(typ, real_vals)
    base = zlib.crc32(seed_key.encode())
    rng = np.random.default_rng([base, 1])
    perms = np.full((n_perm, len(names), 4), np.nan)
    for p in range(n_perm):
        sp = rng.permutation(side_u)
        tp = 2 * sp[u_src].astype(np.int64) + sp[u_tgt]
        vals = dict(V)
        for k, f in dyn.items():
            vals[k] = f(tp)
        perms[p] = ev(tp, vals)[0]
    rngb = np.random.default_rng([base, 2])
    rep_ids, rep_inv = np.unique(u_src, return_inverse=True)
    R = len(rep_ids)
    boots = np.full((n_boot, len(names), 4), np.nan)
    for b in range(n_boot):
        cnt = np.bincount(rngb.integers(0, R, R), minlength=R).astype(float)
        boots[b] = ev(typ, real_vals, cnt[rep_inv])[0]
    out = {}
    with np.errstate(all="ignore"):
        for j, k in enumerate(names):
            ok = np.isfinite(real_vals[k])
            c = np.bincount(typ[ok], minlength=4)
            r = {"n_valid": int(ok.sum()), **{f"n_{t}": int(c[i]) for i, t in enumerate(TYPES)},
                 **{t: f2(real_means[j][i]) for i, t in enumerate(TYPES)}}
            for qi, q in enumerate(QN):
                pj = perms[:, j, qi]
                g = real[j, qi]
                nm = np.nanmean(pj) if np.isfinite(pj).any() else np.nan
                ns = np.nanstd(pj, ddof=1) if np.isfinite(pj).sum() > 1 else np.nan
                bj = boots[:, j, qi]
                lo, hi = (np.nanpercentile(bj, [2.5, 97.5]) if np.isfinite(bj).any() else (np.nan, np.nan))
                ex = g - nm
                r.update({q: f2(g), f"{q}_null_mean": f2(nm), f"{q}_null_sd": f2(ns), f"{q}_excess": f2(ex),
                          f"{q}_z": f2(ex / ns) if ns and np.isfinite(ns) and ns > 0 else None,
                          f"{q}_boot_lo": f2(lo), f"{q}_boot_hi": f2(hi)})
                if store_perms:
                    r[f"{q}_perms"] = [f2(x) for x in pj]
            out[k] = r
    if return_arrays:
        out["_arrays"] = (names, real, perms, boots)
    return out


def load_compact(cdir, tag: str, week: str, columns=None):
    import pandas as pd
    return pd.read_parquet(compact_paths(cdir, tag, week)["pq"], columns=columns)


def measure_values(df) -> dict:
    ntok = df["ntok"].to_numpy().astype(float)
    with np.errstate(all="ignore"):
        d = np.where(ntok > 0, df["nmatch"].to_numpy() / ntok, np.nan)
    return {"dict": d, "contro": df["contro"].to_numpy().astype(float), "vote": df["vote"].to_numpy().astype(float)}


def _done(job) -> Path:
    return Path(job["out"])


# ============================================================================ S1: halves
def s1_week(job: dict) -> dict:
    belownormal()
    t0 = time.time()
    out = _done(job)
    if out.exists() and not job.get("dry"):
        return json.loads(out.read_text(encoding="utf-8"))
    if job.get("dry"):
        df = job["df"]
    elif job["tag"] in ("odd", "even"):
        df = load_compact(job["cdir"], "full", job["week"])
        par = np.fromiter((zlib.crc32(x.encode()) & 1 for x in df["comment_id"].astype(str)), np.int8, len(df))
        df = df[par == (1 if job["tag"] == "odd" else 0)].reset_index(drop=True)
    else:
        df = load_compact(job["cdir"], job["tag"], job["week"])
    res = {"week": job["week"], "tag": job["tag"], "n_labelled": int(len(df))}
    if len(df):
        u_src, u_tgt, side_u = unit_arrays(df)
        res["n_labelled_users"] = int(len(side_u))
        res["n_repliers"] = int(len(np.unique(u_src)))
        res["measures"] = engine(u_src, u_tgt, side_u, measure_values(df), job["week"], store_perms=True)
    res["seconds"] = round(time.time() - t0, 1)
    res["peak_gb"] = peak_gb()
    if not job.get("dry"):
        write_json_atomic(res, out)
    return res


# ============================================================================ S3: vote variants (weekly)
def s3_week(job: dict) -> dict:
    belownormal()
    t0 = time.time()
    out = _done(job)
    if out.exists() and not job.get("dry"):
        return json.loads(out.read_text(encoding="utf-8"))
    df = job["df"] if job.get("dry") else load_compact(job["cdir"], "full", job["week"])
    res = {"week": job["week"]}
    if len(df):
        u_src, u_tgt, side_u = unit_arrays(df)
        vote = df["vote"].to_numpy().astype(float)
        link = df["link_id"].to_numpy().astype(str)
        thr, nth, nrep = TH.thread_demean(link, vote)
        par = df["parent_comment_id"].to_numpy().astype(str)
        pcodes, pinv = np.unique(par, return_inverse=True)
        okv = np.isfinite(vote)
        npar = np.bincount(pinv[okv], minlength=len(pcodes))
        par_loose = demean(pinv, vote, okv & (npar[pinv] >= 2), len(pcodes))
        tn = df["thread_n_all"].to_numpy().astype(float)
        x = np.log(tn)
        ok = okv & np.isfinite(x)
        resid = np.full(len(vote), np.nan)
        beta = [np.nan, np.nan]
        if ok.sum() > 10:
            beta = np.polyfit(x[ok], vote[ok], 1)
            resid[ok] = vote[ok] - (beta[0] * x[ok] + beta[1])
        V = {"vote_main": vote, "vote_thread": thr, "vote_parent_loose": par_loose,
             "vote_pct": df["score_pct"].to_numpy().astype(float), "vote_resid_threadsize": resid}
        dyn = {"vote_parent": both_types_demean(pinv, len(pcodes), vote),
               "vote_user_week": both_types_demean(u_src, len(side_u), vote)}
        # seed "thread:<week>" = the v3 within-thread run, so vote_thread reproduces it exactly
        r = engine(u_src, u_tgt, side_u, V, "thread:" + job["week"], dyn=dyn)
        r["vote_resid_threadsize"]["beta_logsize"] = f2(beta[0])
        r["vote_thread"]["n_threads"] = nth
        n_par_both = dyn["vote_parent"](2 * side_u[u_src].astype(np.int64) + side_u[u_tgt])
        r["vote_parent"]["n_parents"] = int(len(np.unique(pinv[np.isfinite(n_par_both)])))
        res["variants"] = r
    res["seconds"] = round(time.time() - t0, 1)
    res["peak_gb"] = peak_gb()
    if not job.get("dry"):
        write_json_atomic(res, out)
    return res


# ============================================================================ S4: thread-size weights
def s4_week(job: dict) -> dict:
    belownormal()
    t0 = time.time()
    out = _done(job)
    if out.exists() and not job.get("dry"):
        return json.loads(out.read_text(encoding="utf-8"))
    df = job["df"] if job.get("dry") else load_compact(job["cdir"], "full", job["week"])
    res = {"week": job["week"]}
    if len(df):
        u_src, u_tgt, side_u = unit_arrays(df)
        typ = 2 * side_u[u_src].astype(np.int64) + side_u[u_tgt]
        link = df["link_id"].to_numpy().astype(str)
        lcodes, linv = np.unique(link, return_inverse=True)
        vals = measure_values(df)
        V, W, shares = {}, {}, {}
        sgn = np.array([-1.0, 1.0, 1.0, -1.0])
        for m in MEASURES:
            d, _, _ = TH.thread_demean(link, vals[m])
            ok = np.isfinite(d)
            nt = np.bincount(linv[ok], minlength=len(lcodes)).astype(float)
            nti = np.where(nt[linv] > 0, nt[linv], 1.0)
            for wn, w in (("reply", None), ("thread", 1.0 / nti), ("sqrt", 1.0 / np.sqrt(nti))):
                key = f"{m}_{wn}"
                V[key] = d
                if w is not None:
                    W[key] = np.where(ok, w, 0.0)
                # contribution of each thread to this week's gap (real labels)
                ww = np.ones(len(d)) if w is None else W[key]
                Wt = np.bincount(typ[ok], weights=ww[ok], minlength=4)
                with np.errstate(all="ignore"):
                    c = np.where(ok, 0.5 * sgn[typ] * ww * np.nan_to_num(d) / Wt[typ], 0.0)
                ct = np.bincount(linv, weights=c, minlength=len(lcodes))
                order = np.argsort(-nt, kind="stable")
                nthr = int((nt > 0).sum())
                tot = ct.sum()
                sh = {"n_threads": nthr}
                for frac in (0.01, 0.10):
                    kk = max(1, int(np.ceil(frac * nthr)))
                    sh[f"share_top{int(frac * 100)}"] = f2(ct[order[:kk]].sum() / tot) if tot else None
                    sh[f"replies_top{int(frac * 100)}"] = f2(nt[order[:kk]].sum() / nt.sum()) if nt.sum() else None
                shares[key] = sh
        r = engine(u_src, u_tgt, side_u, V, "thread:" + job["week"], W=W)
        for k, sh in shares.items():
            r[k].update(sh)
        res["weights"] = r
    res["seconds"] = round(time.time() - t0, 1)
    res["peak_gb"] = peak_gb()
    if not job.get("dry"):
        write_json_atomic(res, out)
    return res


# ============================================================================ S5: dictionary variants (weekly)
def s5_week(job: dict) -> dict:
    belownormal()
    t0 = time.time()
    out = _done(job)
    if out.exists() and not job.get("dry"):
        return json.loads(out.read_text(encoding="utf-8"))
    df = job["df"] if job.get("dry") else load_compact(job["cdir"], "full", job["week"])
    res = {"week": job["week"]}
    if len(df):
        u_src, u_tgt, side_u = unit_arrays(df)
        ntok = df["ntok"].to_numpy().astype(float)
        nm, nt, nu = (df[c].to_numpy().astype(float) for c in ("nmatch", "ntop", "nunm"))
        with np.errstate(all="ignore"):
            V = {"dict_main": np.where(ntok > 0, nm / ntok, np.nan),
                 "dict_no_top10": np.where(ntok > 0, (nm - nt) / ntok, np.nan),
                 "dict_no_unmatchable": np.where(ntok > 0, nm / ntok, np.nan),
                 "dict_hyphen_aware": np.where(ntok > 0, (nm + nu) / ntok, np.nan)}
        # same seed as v3 (the week) -> dict_main reproduces the v3 dictionary null
        res["variants"] = engine(u_src, u_tgt, side_u, V, job["week"])
        res["n_replies_with_unmatchable_entry"] = int((nu > 0).sum())
        res["n_unmatchable_occurrences"] = int(nu.sum())
    res["seconds"] = round(time.time() - t0, 1)
    res["peak_gb"] = peak_gb()
    if not job.get("dry"):
        write_json_atomic(res, out)
    return res


# ============================================================================ S2: within-user (all weeks, one measure)
def s2_measure(job: dict) -> dict:
    import pandas as pd
    belownormal()
    t0 = time.time()
    out = _done(job)
    if out.exists() and not job.get("dry"):
        return json.loads(out.read_text(encoding="utf-8"))
    m = job["measure"]
    need = ["source", "target", "s_side", "t_side", "month"] + (["ntok", "nmatch"] if m == "dict" else [m])
    if job.get("dry"):
        df = job["df"][need]
    else:
        df = pd.concat([load_compact(job["cdir"], "full", w, need) for w in job["weeks"]], ignore_index=True)
    if m == "dict":
        nt_ = df["ntok"].to_numpy().astype(float)
        with np.errstate(all="ignore"):
            v = np.where(nt_ > 0, df["nmatch"].to_numpy() / nt_, np.nan)
    else:
        v = df[m].to_numpy().astype(float)
    u_src, u_tgt, side_u = unit_arrays(df)
    months = sorted(df["month"].unique())
    mi = pd.Categorical(df["month"], categories=months).codes.astype(np.int64)
    del df
    U, M = len(side_u), len(months)
    P = 1 + M
    ok = np.isfinite(v)
    us, ut, mo, vv = u_src[ok], u_tgt[ok], mi[ok], v[ok]

    def counts(sd):
        cross = (sd[us] != sd[ut]).astype(np.int64)
        kp = us * 2 + cross
        km = (us * M + mo) * 2 + cross
        cp = np.bincount(kp, minlength=2 * U).reshape(U, 1, 2)
        sp_ = np.bincount(kp, weights=vv, minlength=2 * U).reshape(U, 1, 2)
        cm = np.bincount(km, minlength=2 * U * M).reshape(U, M, 2)
        smm = np.bincount(km, weights=vv, minlength=2 * U * M).reshape(U, M, 2)
        return np.concatenate([cp, cm], 1).astype(float), np.concatenate([sp_, smm], 1)

    def agg(c, s, sd, k, wmode, bw=None):
        ns_, nc_ = c[..., 0], c[..., 1]
        q = (nc_ >= k) & (ns_ >= k)
        with np.errstate(all="ignore"):
            diff = np.where(q, s[..., 1] / np.where(nc_ > 0, nc_, 1) - s[..., 0] / np.where(ns_ > 0, ns_, 1), 0.0)
        wt = q * (1.0 if wmode == "users_equal" else np.minimum(nc_, ns_))
        if bw is not None:
            wt = wt * bw[:, None]
        res = {}
        for side, code in (("L", 0), ("R", 1)):
            msk = (sd == code)[:, None]
            num = (wt * diff * msk).sum(0)
            den = (wt * msk).sum(0)
            with np.errstate(all="ignore"):
                res[side] = num / den
            res[f"nu_{side}"] = (q * msk * (1 if bw is None else bw[:, None])).sum(0)
            res[f"nr_{side}"] = (q * msk * (nc_ + ns_) * (1 if bw is None else bw[:, None])).sum(0)
        res["avg"] = (res["L"] + res["R"]) / 2
        return res

    combos = [(k, wm) for k in job.get("ks", (3, 5)) for wm in ("users_equal", "min_n")]
    c_real, s_real = counts(side_u)
    real = {cb: agg(c_real, s_real, side_u, *cb) for cb in combos}
    # main (pooled) gap per period for comparison: typed means over all replies of the period
    typ = 2 * side_u[us].astype(np.int64) + side_u[ut]
    main_gap = np.full(P, np.nan)
    for p in range(P):
        sel = np.ones(len(vv), bool) if p == 0 else (mo == p - 1)
        main_gap[p] = G.gap_of(G.typed_means(typ[sel], vv[sel], np.ones(int(sel.sum()), bool)))
    n_perm, n_boot = job.get("n_perm", G.N_PERM), job.get("n_boot", G.N_BOOT)
    rng = np.random.default_rng([zlib.crc32(b"v4s2"), 1])
    perm = {cb: np.full((n_perm, 4, P), np.nan) for cb in combos}
    for p in range(n_perm):
        sd = rng.permutation(side_u)
        c, s = counts(sd)
        for cb in combos:
            a = agg(c, s, sd, *cb)
            perm[cb][p] = np.vstack([a["L"], a["R"], a["avg"], a["L"] - a["R"]])
    rngb = np.random.default_rng([zlib.crc32(b"v4s2"), 2])
    rep_ids = np.unique(us)
    boot = {cb: np.full((n_boot, 4, P), np.nan) for cb in combos}
    for b in range(n_boot):
        bw = np.bincount(rep_ids[rngb.integers(0, len(rep_ids), len(rep_ids))], minlength=U).astype(float)
        for cb in combos:
            a = agg(c_real, s_real, side_u, *cb, bw=bw)
            boot[cb][b] = np.vstack([a["L"], a["R"], a["avg"], a["L"] - a["R"]])
    rows = []
    periods = ["year"] + months
    with np.errstate(all="ignore"):
        for cb in combos:
            r = real[cb]
            for p, per in enumerate(periods):
                row = {"measure": m, "period": per, "min_replies": cb[0], "weighting": cb[1],
                       "main_gap_period": f2(main_gap[p])}
                r["LmR"] = r["L"] - r["R"]
                for qi, q in enumerate(("L", "R", "avg", "LmR")):
                    pj = perm[cb][:, qi, p]
                    bj = boot[cb][:, qi, p]
                    g = r[q][p]
                    nm = np.nanmean(pj) if np.isfinite(pj).any() else np.nan
                    ns = np.nanstd(pj, ddof=1) if np.isfinite(pj).sum() > 1 else np.nan
                    lo, hi = np.nanpercentile(bj, [2.5, 97.5]) if np.isfinite(bj).any() else (np.nan, np.nan)
                    nmq = {"L": "left_users", "R": "right_users", "avg": "avg", "LmR": "left_minus_right"}[q]
                    row.update({nmq: f2(g), f"{nmq}_null_mean": f2(nm), f"{nmq}_null_sd": f2(ns),
                                f"{nmq}_excess": f2(g - nm), f"{nmq}_z": f2((g - nm) / ns) if ns and ns > 0 else None,
                                f"{nmq}_boot_lo": f2(lo), f"{nmq}_boot_hi": f2(hi)})
                row.update({"n_users_L": int(r["nu_L"][p]), "n_users_R": int(r["nu_R"][p]),
                            "n_replies_L": int(r["nr_L"][p]), "n_replies_R": int(r["nr_R"][p])})
                rows.append(row)
    res = {"measure": m, "rows": rows, "n_users_unit": int(U), "n_replies_valid": int(ok.sum()),
           "seconds": round(time.time() - t0, 1), "peak_gb": peak_gb()}
    if not job.get("dry"):
        write_json_atomic(res, out)
    return res
