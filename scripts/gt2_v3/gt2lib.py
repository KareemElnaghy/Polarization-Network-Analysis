"""Worker code for ground truth #2 v3 (importable, so Windows spawn workers can unpickle the task functions).

Pass 1 ``extract_month``: stream one raw month (.bz2, line by line), keep the shared-venue comments
(id, subreddit, score, controversiality) in per-week shards, and the distinct non-deleted authors per
(week, subreddit) for the active-author counts. Checkpoint = shards/done/<month>.json.

Pass 2 ``analyse_week``: one week of edges (full or sampled) -> per-measure JSON checkpoints with the
direction-type means, gap, shuffled-label null, user bootstrap and label-free overall value.
"""
from __future__ import annotations

import bz2
import datetime as dt
import html
import json
import os
import re
import time
import zlib
from pathlib import Path

import numpy as np

VENUE = ("politics", "PoliticalDiscussion")
CALM = "NeutralPolitics"
FIRST_WEEK, LAST_WEEK = "2015-12-28", "2016-12-26"
MEASURES = ("dict", "contro", "vote")
N_PERM, N_BOOT = 100, 200
FLUSH_ROWS = 300_000


# ----------------------------------------------------------------------------- small helpers
def lowprio() -> None:
    try:
        import psutil
        psutil.Process().nice(psutil.IDLE_PRIORITY_CLASS if os.name == "nt" else 19)
    except Exception:
        pass


def peak_gb() -> float:
    try:
        import psutil
        mi = psutil.Process().memory_info()
        return round(getattr(mi, "peak_wset", mi.rss) / 1e9, 3)
    except Exception:
        return float("nan")


def write_json_atomic(obj, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=_json_default), encoding="utf-8")
    os.replace(tmp, path)


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return [_json_default(x) if not isinstance(x, (int, float)) else x for x in o.tolist()]
    return str(o)


def f2(x):
    """float or None (JSON-safe)."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if np.isnan(x) else x


_DAY_WEEK: dict[int, str] = {}


def monday_of(ts: int) -> str:
    day = ts // 86400
    w = _DAY_WEEK.get(day)
    if w is None:
        d = day - ((day + 3) % 7)  # 1970-01-01 was a Thursday
        w = (dt.date(1970, 1, 1) + dt.timedelta(days=int(d))).isoformat()
        _DAY_WEEK[day] = w
    return w


# ----------------------------------------------------------------------------- tokeniser + dictionary
URL_RE = re.compile(r"(?:https?://|www\.)\S+")
REMOVED_RE = re.compile(r"\[(?:removed|deleted)\]")
TOKEN_RE = re.compile(r"[a-z']+")


def tokenize(text) -> list[str]:
    if not isinstance(text, str) or not text:
        return []
    t = text.lower().replace("’", "'").replace("‘", "'")
    t = "\n".join(line for line in t.split("\n") if not line.lstrip().startswith(">"))
    t = URL_RE.sub(" ", t)
    t = REMOVED_RE.sub(" ", t)
    out = []
    for w in TOKEN_RE.findall(t):
        w = w.strip("'")
        if w:
            out.append(w)
    return out


class Matcher:
    def __init__(self, words: list[str]) -> None:
        self.exact: set[str] = set()
        self.prefixes: dict[int, set[str]] = {}
        for w in words:
            w = str(w).strip().lower()
            if not w:
                continue
            if w.endswith("*"):
                p = w[:-1]
                self.prefixes.setdefault(len(p), set()).add(p)
            else:
                self.exact.add(w)
        self.cache: dict[str, bool] = {}

    def hit(self, tok: str) -> bool:
        r = self.cache.get(tok)
        if r is None:
            r = tok in self.exact or any(len(tok) >= k and tok[:k] in s for k, s in self.prefixes.items())
            self.cache[tok] = r
        return r

    def rate(self, text) -> float:
        toks = tokenize(text)
        if not toks:
            return np.nan
        return sum(1 for t in toks if self.hit(t)) / len(toks)

    def detail(self, text):
        toks = tokenize(text)
        m = [t for t in toks if self.hit(t)]
        return toks, m


def unmatchable(words: list[str]) -> list[str]:
    """Entries the locked tokeniser (letters and apostrophes only) can never produce."""
    bad = []
    for w in words:
        w = str(w).strip().lower().rstrip("*")
        if w and not re.fullmatch(r"[a-z']+", w):
            bad.append(w)
    return bad


# ----------------------------------------------------------------------------- pass 1
def extract_month(job: dict) -> dict:
    import pyarrow as pa
    import pyarrow.parquet as pq

    lowprio()
    month, raw_path, root = job["month"], Path(job["raw_path"]), Path(job["shard_root"])
    done = root / "done" / f"{month}.json"
    if done.exists():
        return json.loads(done.read_text(encoding="utf-8"))
    t0 = time.time()
    for p in list(root.glob(f"venue/week=*/m={month}_*")) + list(root.glob(f"authors/week=*/m={month}*")):
        p.unlink()
    prog = root / "progress" / f"{month}.json"
    size = os.path.getsize(raw_path)
    buf: dict[str, dict[str, list]] = {}
    authors: dict[tuple[str, int], set] = {}
    state = {"nbuf": 0, "part": 0}
    n_lines = n_venue = n_out = 0
    pats = (b'"subreddit":"politics"', b'"subreddit":"PoliticalDiscussion"')

    def flush():
        for w, b in buf.items():
            d = root / "venue" / f"week={w}"
            d.mkdir(parents=True, exist_ok=True)
            t = pa.table({"id": pa.array(b["id"], pa.string()), "sub": pa.array(b["sub"], pa.int8()),
                          "score": pa.array(b["score"], pa.int32()), "contro": pa.array(b["contro"], pa.int8())})
            final = d / f"m={month}_{state['part']:03d}.parquet"
            tmp = d / f"m={month}_{state['part']:03d}.tmp"
            pq.write_table(t, tmp)
            os.replace(tmp, final)
        buf.clear()
        state["nbuf"] = 0
        state["part"] += 1

    with open(raw_path, "rb") as fraw, bz2.BZ2File(fraw) as fh:
        for line in fh:
            n_lines += 1
            if n_lines % 500_000 == 0:
                write_json_atomic({"frac": fraw.tell() / size, "lines": n_lines, "t": time.time(), "t0": t0}, prog)
            if pats[0] not in line and pats[1] not in line:
                continue
            d = json.loads(line)
            s = d.get("subreddit")
            if s not in VENUE:
                continue
            w = monday_of(int(d["created_utc"]))
            if w < FIRST_WEEK or w > LAST_WEEK:
                n_out += 1
                continue
            si = 0 if s == "politics" else 1
            b = buf.get(w)
            if b is None:
                b = buf[w] = {"id": [], "sub": [], "score": [], "contro": []}
            b["id"].append(d.get("id"))
            b["sub"].append(si)
            sc = d.get("score")
            b["score"].append(int(sc) if sc is not None else None)
            c = d.get("controversiality")
            b["contro"].append(int(c) if c is not None else None)
            a = d.get("author")
            if a and a != "[deleted]":
                authors.setdefault((w, si), set()).add(a)
            n_venue += 1
            state["nbuf"] += 1
            if state["nbuf"] >= FLUSH_ROWS:
                flush()
    flush()
    per_week: dict[str, tuple[list, list]] = {}
    for (w, si), names in authors.items():
        subs, auth = per_week.setdefault(w, ([], []))
        subs.extend([si] * len(names))
        auth.extend(names)
    for w, (subs, auth) in per_week.items():
        d = root / "authors" / f"week={w}"
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f"m={month}.tmp"
        pq.write_table(pa.table({"sub": pa.array(subs, pa.int8()), "author": pa.array(auth, pa.string())}), tmp)
        os.replace(tmp, d / f"m={month}.parquet")
    res = {"month": month, "lines": n_lines, "venue_rows": n_venue, "out_of_range": n_out,
           "weeks": sorted(per_week), "seconds": round(time.time() - t0, 1), "peak_gb": peak_gb(),
           "bytes": size}
    write_json_atomic(res, done)
    prog.unlink(missing_ok=True)
    return res


# ----------------------------------------------------------------------------- stats
def typed_means(typ: np.ndarray, vals: np.ndarray, ok: np.ndarray, w: np.ndarray | None = None) -> np.ndarray:
    t = typ[ok]
    v = vals[ok]
    if w is None:
        num = np.bincount(t, weights=v, minlength=4)
        den = np.bincount(t, minlength=4).astype(float)
    else:
        ww = w[ok]
        num = np.bincount(t, weights=v * ww, minlength=4)
        den = np.bincount(t, weights=ww, minlength=4)
    with np.errstate(all="ignore"):
        return num / den


def gap_of(m: np.ndarray) -> float:
    """((L->R - L->L) + (R->L - R->R)) / 2 with types 0 LL, 1 LR, 2 RL, 3 RR."""
    return ((m[1] - m[0]) + (m[2] - m[3])) / 2


def null_and_boot(u_src, u_tgt, side_u, V: dict[str, np.ndarray], seed_key: str):
    """Shuffled-label null (N_PERM) and user bootstrap (N_BOOT) for every measure in V."""
    names = list(V)
    oks = {k: ~np.isnan(V[k]) for k in names}
    typ = 2 * side_u[u_src].astype(np.int64) + side_u[u_tgt]
    real = {k: typed_means(typ, V[k], oks[k]) for k in names}
    base = zlib.crc32(seed_key.encode())
    rng = np.random.default_rng([base, 1])
    perms = np.full((N_PERM, len(names)), np.nan)
    for p in range(N_PERM):
        sp = rng.permutation(side_u)
        tp = 2 * sp[u_src].astype(np.int64) + sp[u_tgt]
        for j, k in enumerate(names):
            perms[p, j] = gap_of(typed_means(tp, V[k], oks[k]))
    rngb = np.random.default_rng([base, 2])
    rep_ids, rep_inv = np.unique(u_src, return_inverse=True)
    R = len(rep_ids)
    boots = np.full((N_BOOT, len(names)), np.nan)
    for b in range(N_BOOT):
        cnt = np.bincount(rngb.integers(0, R, R), minlength=R).astype(float)
        w = cnt[rep_inv]
        for j, k in enumerate(names):
            boots[b, j] = gap_of(typed_means(typ, V[k], oks[k], w))
    out = {}
    for j, k in enumerate(names):
        g = gap_of(real[k])
        pj = perms[:, j]
        nm, ns = np.nanmean(pj), np.nanstd(pj, ddof=1)
        lo, hi = np.nanpercentile(boots[:, j], [2.5, 97.5])
        p_lo, p_hi = np.nanpercentile(pj, [2.5, 97.5])
        out[k] = {"LL": f2(real[k][0]), "LR": f2(real[k][1]), "RL": f2(real[k][2]), "RR": f2(real[k][3]),
                  "gap": f2(g), "null_mean": f2(nm), "null_sd": f2(ns), "excess": f2(g - nm),
                  "boot_lo": f2(lo), "boot_hi": f2(hi),
                  "outside_null": bool(abs(g - nm) > 2 * ns) if np.isfinite(g) and np.isfinite(ns) else None,
                  "outside_pct": bool(g < p_lo or g > p_hi) if np.isfinite(g) else None,
                  "n_valid": int(oks[k].sum()), "perms": [f2(x) for x in pj]}
    return out


# ----------------------------------------------------------------------------- pass 2
def analyse_week(job: dict) -> dict:
    import pandas as pd
    import pyarrow.parquet as pq

    lowprio()
    t0 = time.time()
    week, tag, out = job["week"], job["tag"], Path(job["out_dir"])
    measures = list(job["measures"])
    words = job.get("dict_words")
    if not words and "dict" in measures:
        measures.remove("dict")
    need_raw = any(m in measures for m in ("contro", "vote"))

    lab = pd.read_parquet(job["labels_path"], columns=["author", "side"])
    side_map = dict(zip(lab["author"].astype(str), (lab["side"] == "rep").astype(np.int8)))
    heavy = set(pd.read_parquet(job["heavy_path"], filters=[("week_start", "==", week)], columns=["author"])["author"]) \
        if job.get("exclude_heavy", True) else set()

    tbl = pq.read_table(job["edge_path"], columns=["comment_id", "source", "target", "subreddit", "body_clean", "body"],
                        filters=[("subreddit", "in", list(VENUE) + [CALM])])
    df = tbl.to_pandas()
    del tbl
    is_venue = df["subreddit"].isin(VENUE).to_numpy()
    venue = df[is_venue].reset_index(drop=True)
    calm = df[df["subreddit"] == CALM].reset_index(drop=True)
    del df

    def texts(d):
        bc = d["body_clean"]
        miss = bc.isna()
        if miss.any():
            bc = bc.copy()
            bc[miss] = d.loc[miss, "body"].map(lambda x: html.unescape(x) if isinstance(x, str) else "")
        return bc

    # sides (heavy posters of this week count as unlabelled, both as author and as target)
    s_raw = venue["source"].map(side_map)
    t_raw = venue["target"].map(side_map)
    both_raw = s_raw.notna() & t_raw.notna()
    s_side = s_raw.where(~venue["source"].isin(heavy))
    t_side = t_raw.where(~venue["target"].isin(heavy))
    lab_mask = (s_side.notna() & t_side.notna()).to_numpy()
    n_heavy_removed = int(both_raw.sum() - lab_mask.sum())

    base = {"week": week, "tag": tag, "n_overall": int(len(venue)), "n_neutralpolitics": int(len(calm)),
            "n_labelled_replies": int(lab_mask.sum()), "n_heavy_removed": n_heavy_removed,
            "n_heavy_users": len(heavy)}

    vals_all: dict[str, np.ndarray] = {}
    extra: dict[str, dict] = {m: {} for m in measures}
    if "dict" in measures:
        mt = Matcher(words)
        vt = texts(venue)
        vals_all["dict"] = np.fromiter((mt.rate(x) for x in vt), float, len(vt))
        ct = texts(calm)
        np_rates = np.fromiter((mt.rate(x) for x in ct), float, len(ct))
        extra["dict"]["neutralpolitics"] = f2(np.nanmean(np_rates)) if np.isfinite(np_rates).any() else None
        extra["dict"]["n_np_with_tokens"] = int(np.isfinite(np_rates).sum())
        extra["dict"]["n_zero_token_replies"] = int(np.isnan(vals_all["dict"]).sum())
        if job.get("examples"):
            rng = np.random.default_rng(zlib.crc32(("ex" + week).encode()))
            ex = []
            for i in rng.permutation(len(vt)):
                toks, m = mt.detail(vt.iloc[i])
                if len(m) >= 2 and 12 <= len(toks) <= 120:
                    ex.append({"subreddit": venue["subreddit"].iloc[i], "text": vt.iloc[i][:600], "n_tokens": len(toks),
                               "matched": m, "rate": len(m) / len(toks)})
                if len(ex) >= 5:
                    break
            extra["dict"]["examples"] = ex
        del vt, ct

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
        base["raw_match_share"] = f2(np.isfinite(score).mean()) if len(score) else None
        base["n_raw_week_rows"] = int(len(raw))
        base["active_politics"] = int(active.get(0, 0))
        base["active_PoliticalDiscussion"] = int(active.get(1, 0))
        del raw
        if "contro" in measures:
            vals_all["contro"] = contro
        if "vote" in measures:
            denom = venue["subreddit"].map({"politics": active.get(0, np.nan), "PoliticalDiscussion": active.get(1, np.nan)})
            with np.errstate(all="ignore"):
                vals_all["vote"] = score / denom.astype("float64").to_numpy()

    for m in measures:
        v = vals_all[m]
        extra[m]["overall"] = f2(np.nanmean(v)) if np.isfinite(v).any() else None
        extra[m]["n_overall_valid"] = int(np.isfinite(v).sum())

    # labelled unit
    L_src = venue["source"].to_numpy()[lab_mask].astype(str)
    L_tgt = venue["target"].to_numpy()[lab_mask].astype(str)
    n = len(L_src)
    if n:
        users, inv = np.unique(np.concatenate([L_src, L_tgt]), return_inverse=True)
        u_src, u_tgt = inv[:n], inv[n:]
        side_u = np.zeros(len(users), np.int8)
        side_u[u_src] = s_side.to_numpy()[lab_mask].astype(np.int8)
        side_u[u_tgt] = t_side.to_numpy()[lab_mask].astype(np.int8)
        typ = 2 * side_u[u_src].astype(np.int64) + side_u[u_tgt]
        cnt = np.bincount(typ, minlength=4)
        base.update({"n_LL": int(cnt[0]), "n_LR": int(cnt[1]), "n_RL": int(cnt[2]), "n_RR": int(cnt[3]),
                     "n_labelled_users": int(len(users)), "n_repliers": int(len(np.unique(u_src))),
                     "n_self_replies": int((L_src == L_tgt).sum())})
        V = {m: vals_all[m][lab_mask] for m in measures}
        res = null_and_boot(u_src, u_tgt, side_u, V, week) if V else {}
    else:
        base.update({"n_LL": 0, "n_LR": 0, "n_RL": 0, "n_RR": 0, "n_labelled_users": 0, "n_repliers": 0, "n_self_replies": 0})
        res = {}

    base["seconds"] = round(time.time() - t0, 1)
    base["peak_gb"] = peak_gb()
    for m in measures:
        r = res.get(m, {})
        r.update(extra[m])
        r["week"] = week
        write_json_atomic(r, out / f"{week}.{m}.json")
    if not job.get("dict_only"):
        write_json_atomic(base, out / f"{week}.base.json")
    return base


# ----------------------------------------------------------------------------- self-test (synthetic, no data)
def selftest() -> str:
    rng = np.random.default_rng(0)
    nu, n = 400, 20000
    side_u = rng.integers(0, 2, nu).astype(np.int8)
    u_src, u_tgt = rng.integers(0, nu, n), rng.integers(0, nu, n)
    cross = side_u[u_src] != side_u[u_tgt]
    V = {"a": rng.normal(0, 1, n) + 0.5 * cross, "b": rng.normal(0, 1, n)}
    V["b"][::7] = np.nan
    r = null_and_boot(u_src, u_tgt, side_u, V, "2016-01-04")
    assert abs(r["a"]["gap"] - 0.5) < 0.1 and r["a"]["outside_null"], r["a"]
    assert abs(r["a"]["null_mean"]) < 0.1 and r["a"]["boot_lo"] < r["a"]["gap"] < r["a"]["boot_hi"]
    assert abs(r["b"]["gap"]) < 0.1
    mt = Matcher(["gop", "kill*", "lie"])
    toks, m = mt.detail("> quoted gop line\nThe GOP's killers LIE at https://x.com/gop [removed] don’t")
    assert toks == ["the", "gop's", "killers", "lie", "at", "don't"], toks
    assert m == ["killers", "lie"], m
    assert monday_of(1451606408) == "2015-12-28" and monday_of(1475452802) == "2016-10-03"
    return f"selftest ok: gap_a={r['a']['gap']:.3f} null_sd_a={r['a']['null_sd']:.4f} gap_b={r['b']['gap']:.3f}"
