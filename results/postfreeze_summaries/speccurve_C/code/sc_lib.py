"""Spec curve for pipelines B and C (RULES.md + RULES_CB_impl.md in D:/SNA_final/speccurve). POST-FREEZE, EXPLORATORY. Shared library (4080)."""
import os, sys, json, hashlib
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[k] = "1"
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.expanduser("~/analysis_v3/rq124_5pct/cache/numba"))
sys.path.insert(0, os.path.expanduser("~/analysis_v3/repo"))
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

ROOT = Path(os.path.expanduser("~/sna_final/speccurve")); INP = ROOT / "inputs"; RES = ROOT / "res"
K_SHRINK = 2; TRIM = 0.01
RP = {"5pct": "~/analysis_v3/rq3_5pct/edges/replies.parquet", "20pct": "~/analysis_v3/rq3_20pct/edges/replies.parquet"}
uid_of = lambda s: int(hashlib.sha1(str(s).encode()).hexdigest()[:15], 16)


def specs():
    """24 distinct specifications in the fixed run order (F2, F3, F4, F5, F1 lexicographic, first level first). Baseline = first."""
    out = []
    for f2 in (0, 1):
        for f3 in (0, 1):
            for f4 in (0, 1):
                for f5 in (0, 1):
                    for f1 in (0, 1):
                        if f2 == 1 and f1 == 1:
                            continue
                        out.append({"f1": f1, "f2": f2, "f3": f3, "f4": f4, "f5": f5,
                                    "id": f"F2{'sh'[f2]}_F3{'ea'[f3]}_F4{'ns'[f4]}_F5{'nt'[f5]}_F1{'12'[f1]}"})
    return out


def targets():
    return pd.read_csv(INP / "targets_all.csv", dtype={"week": str})


def weeks():
    return list(targets().week)


def panel(lvl):
    return np.sort(pd.read_parquet(INP / f"panel{lvl}.parquet").uid.to_numpy())


def sidemap(week):
    d = pd.read_parquet(INP / f"side_{week}.parquet"); return pd.Series(d.side.to_numpy(float), index=d.uid.to_numpy())


def pis():
    j = json.load(open(INP / "pi.json")); return j["pi_side0"], j["pi_side1"]


def trim_keep(link, src, tgt):
    """False for replies in the 1% largest threads of the week (thread size = distinct users, ranked by size desc then id; ceil(1% of threads) removed)."""
    d = pd.DataFrame({"l": np.r_[link, link], "u": np.r_[src, tgt]}).drop_duplicates()
    sz = d.groupby("l").size().rename("n").reset_index().sort_values(["n", "l"], ascending=[False, True])
    k = int(np.ceil(TRIM * len(sz)))
    return ~pd.Series(link).isin(set(sz.l.iloc[:k])).to_numpy()


def select(spec, inp, uid_s, uid_t, link, v1, v2, tkeep, pan, sm, pi):
    """Reply selection and per-reply value for a spec x input (base: T0/T1; T2: panel replies; T3: labelled authors, mix-fixed weights). Returns keep, s."""
    keep = np.ones(len(link), bool)
    if spec["f5"]:
        keep &= tkeep
    if inp == "T2":
        keep &= np.isin(uid_s, pan) & np.isin(uid_t, pan)
    s = np.sign(v1) if spec["f2"] else (v2 if spec["f1"] else v1)
    if inp == "T3":
        a = pd.Series(uid_s).map(sm).to_numpy(float)
        keep &= np.isfinite(a)
        n0, n1 = int((a[keep] == 0).sum()), int((a[keep] == 1).sum())
        if n0 == 0 or n1 == 0:
            return keep & False, s
        c = np.where(a == 0, pi[0] * (n0 + n1) / n0, pi[1] * (n0 + n1) / n1)
        s = s * np.where(np.isfinite(a), c, 0.0)
    return keep, s


def s1_score(ns, nt, s, mp, spec):
    ok = ns != nt
    a = np.minimum(ns, nt)[ok]; b = np.maximum(ns, nt)[ok]
    if len(a) == 0:
        return {"S1": np.nan, "n_pairs": 0}
    g = pd.DataFrame({"a": a, "b": b, "s": s[ok]}).groupby(["a", "b"]).s.agg(["sum", "count"]).reset_index()
    n = len(mp)
    _, comp = connected_components(sp.coo_matrix((np.ones(len(g)), (g.a, g.b)), shape=(n, n)), directed=False)
    big = np.bincount(comp[g.a.to_numpy()]).argmax(); g = g[comp[g.a.to_numpy()] == big]
    w = (g["sum"] if spec["f3"] else g["sum"] / g["count"]).to_numpy()
    if spec["f4"]:
        c = g["count"].to_numpy(); w = w * c / (c + K_SHRINK)
    pu, pv = mp[g.a.to_numpy()], mp[g.b.to_numpy()]; x = pu * (1 - pv) + pv * (1 - pu)
    den = np.abs(w).sum()
    return {"S1": float(1 - (x * np.maximum(w, 0) + (1 - x) * np.maximum(-w, 0)).sum() / den) if den > 0 else np.nan, "n_pairs": int(len(g)), "n_replies": int(ok.sum())}
