"""Worker code for the within-thread GT2 v3 robustness check (importable for spawn workers).

Reuses scripts/gt2_v3/gt2lib.py unchanged: Matcher/tokenize (dictionary rate), null_and_boot (100 label
permutations, 200 user-bootstrap draws), the shard layout (score, controversiality, active authors) and the
labelled-reply unit. Reading code below is copied from gt2lib.analyse_week so the reply set, labels, direction
types and active-author counts are identical; the only addition is link_id and thread demeaning.
"""
from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import html
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in (str(ROOT / "scripts" / "gt2_v3"),):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import gt2lib as G  # noqa: E402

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


def thread_demean(link: np.ndarray, v: np.ndarray, min_n: int = 2):
    """Within-thread demeaned values; NaN where v is NaN or the thread has < min_n valid replies."""
    ok = np.isfinite(v)
    codes, inv = np.unique(link, return_inverse=True)
    n = np.bincount(inv[ok], minlength=len(codes))
    s = np.bincount(inv[ok], weights=v[ok], minlength=len(codes))
    with np.errstate(all="ignore"):
        mean = s / n
    keep = ok & (n[inv] >= min_n)
    d = np.full(len(v), np.nan)
    d[keep] = v[keep] - mean[inv[keep]]
    return d, int((n >= min_n).sum()), int(keep.sum())


def entry_index(words):
    """token -> dictionary entry index (exact match first, then longest matching prefix), as Matcher.hit decides."""
    exact, prefixes, names = {}, {}, []
    for w in words:
        w = str(w).strip().lower()
        if not w:
            continue
        names.append(w)
        if w.endswith("*"):
            prefixes.setdefault(len(w) - 1, {})[w[:-1]] = len(names) - 1
        else:
            exact[w] = len(names) - 1
    lens = sorted(prefixes, reverse=True)
    cache = {}

    def look(tok):
        r = cache.get(tok)
        if r is None:
            r = exact.get(tok, -1)
            if r < 0:
                for k in lens:
                    if len(tok) >= k and tok[:k] in prefixes[k]:
                        r = prefixes[k][tok[:k]]
                        break
            cache[tok] = r
        return r
    return names, look


def analyse_week(job: dict) -> dict:
    import pandas as pd
    import pyarrow.parquet as pq

    belownormal()
    t0 = time.time()
    week, tag, out = job["week"], job["tag"], Path(job["out_dir"])
    measures = list(job["measures"])
    words = job.get("dict_words")
    if not words and "dict" in measures:
        measures.remove("dict")
    need_raw = any(m in measures for m in ("contro", "vote"))

    # ---- copied from gt2lib.analyse_week (same unit) ----
    lab = pd.read_parquet(job["labels_path"], columns=["author", "side"])
    side_map = dict(zip(lab["author"].astype(str), (lab["side"] == "rep").astype(np.int8)))
    heavy = set(pd.read_parquet(job["heavy_path"], filters=[("week_start", "==", week)], columns=["author"])["author"])
    tbl = pq.read_table(job["edge_path"], columns=["comment_id", "link_id", "source", "target", "subreddit", "body_clean", "body"],
                        filters=[("subreddit", "in", list(G.VENUE))])
    venue = tbl.to_pandas()
    del tbl

    def texts(d):
        bc = d["body_clean"]
        miss = bc.isna()
        if miss.any():
            bc = bc.copy()
            bc[miss] = d.loc[miss, "body"].map(lambda x: html.unescape(x) if isinstance(x, str) else "")
        return bc

    s_raw = venue["source"].map(side_map)
    t_raw = venue["target"].map(side_map)
    s_side = s_raw.where(~venue["source"].isin(heavy))
    t_side = t_raw.where(~venue["target"].isin(heavy))
    lab_mask = (s_side.notna() & t_side.notna()).to_numpy()
    venue = venue[lab_mask].reset_index(drop=True)   # only the labelled unit is needed here
    s_side, t_side = s_side[lab_mask].reset_index(drop=True), t_side[lab_mask].reset_index(drop=True)

    vals: dict[str, np.ndarray] = {}
    words_out = None
    if "dict" in measures:
        mt = G.Matcher(words)
        vt = texts(venue)
        vals["dict"] = np.fromiter((mt.rate(x) for x in vt), float, len(vt))
        if job.get("word_drivers"):
            names, look = entry_index(words)
            rows, cols, wts = [], [], []
            ntok = np.zeros(len(vt))
            for i, x in enumerate(vt):
                toks = G.tokenize(x)
                ntok[i] = len(toks)
                if not toks:
                    continue
                for tk in toks:
                    if mt.hit(tk):
                        e = look(tk)
                        rows.append(i); cols.append(e); wts.append(1.0 / len(toks))
            words_out = (names, np.array(rows, int), np.array(cols, int), np.array(wts), ntok)
        del vt
    if need_raw:
        sroot = Path(job["shard_root"])
        files = sorted((sroot / "venue" / f"week={week}").glob("*.parquet"))
        raw = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else \
            pd.DataFrame({"id": [], "sub": [], "score": [], "contro": []})
        raw = raw.drop_duplicates("id").set_index("id")
        afiles = sorted((sroot / "authors" / f"week={week}").glob("*.parquet"))
        if afiles:
            au = pd.concat([pd.read_parquet(f) for f in afiles], ignore_index=True).drop_duplicates()
            active = au.groupby("sub")["author"].nunique().to_dict()
            del au
        else:
            active = {}
        score = venue["comment_id"].map(raw["score"]).astype("float64").to_numpy()
        contro = venue["comment_id"].map(raw["contro"]).astype("float64").to_numpy()
        del raw
        if "contro" in measures:
            vals["contro"] = contro
        if "vote" in measures:
            denom = venue["subreddit"].map({"politics": active.get(0, np.nan), "PoliticalDiscussion": active.get(1, np.nan)})
            with np.errstate(all="ignore"):
                vals["vote"] = score / denom.astype("float64").to_numpy()
    # ---- end of copied part ----

    L_src = venue["source"].to_numpy().astype(str)
    L_tgt = venue["target"].to_numpy().astype(str)
    link = venue["link_id"].astype(str).to_numpy()
    n = len(L_src)
    base = {"week": week, "tag": tag, "n_labelled_replies": n}
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    if n:
        users, inv = np.unique(np.concatenate([L_src, L_tgt]), return_inverse=True)
        u_src, u_tgt = inv[:n], inv[n:]
        side_u = np.zeros(len(users), np.int8)
        side_u[u_src] = s_side.to_numpy().astype(np.int8)
        side_u[u_tgt] = t_side.to_numpy().astype(np.int8)
        typ = 2 * side_u[u_src].astype(np.int64) + side_u[u_tgt]
        base["n_threads_any"] = int(len(np.unique(link)))
        D, info = {}, {}
        for m in measures:
            d, nth, nrep = thread_demean(link, vals[m])
            D[m] = d
            ok = np.isfinite(d)
            cnt = np.bincount(typ[ok], minlength=4)
            # plain (not demeaned) gap on the same unit, to check equality with the main run
            plain = G.gap_of(G.typed_means(typ, vals[m], np.isfinite(vals[m])))
            info[m] = {"n_threads": nth, "n_replies": nrep, "n_LL": int(cnt[0]), "n_LR": int(cnt[1]),
                       "n_RL": int(cnt[2]), "n_RR": int(cnt[3]), "plain_gap_check": G.f2(plain)}
        res = G.null_and_boot(u_src, u_tgt, side_u, D, "thread:" + week)
        for m in measures:
            r = res[m]
            r.update(info[m])
            r["z"] = G.f2(r["excess"] / r["null_sd"]) if r.get("excess") is not None and r.get("null_sd") else None
            r["outside_null_z"] = bool(abs(r["z"]) > 2) if r["z"] is not None else None
        if words_out is not None:
            names, rr, cc, ww, ntok = words_out
            okd = ntok > 0
            num = np.zeros((4, len(names)))
            np.add.at(num, (typ[rr], cc), ww)
            den = np.bincount(typ[okd], minlength=4)
            np.save(out / f"{week}.words_num.npy", num)
            G.write_json_atomic({"names": names, "den": den.tolist()}, out / f"{week}.words_meta.json")
    base["seconds"] = round(time.time() - t0, 1)
    base["peak_gb"] = G.peak_gb()
    out.mkdir(parents=True, exist_ok=True)
    for m in measures:
        r = res.get(m, {"week": week})
        r["week"] = week
        G.write_json_atomic(r, out / f"{week}.{m}.json")
    G.write_json_atomic(base, out / f"{week}.base.json")
    return base
