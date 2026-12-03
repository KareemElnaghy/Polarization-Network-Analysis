"""RQ II perturbations (W5), stage 1: B 5% only. Rules: results/postfreeze_summaries/perturb/RULES.md. POST-FREEZE, EXPLORATORY.
Perturbs the weekly B graph (llm_cont pair weights, giant component) then rescoring P_B with R=5 sign shuffles, 3 restarts (effect sizes only); baseline reference = unperturbed R=20.
usage: w5_perturb.py --time | --run [--reps 5] [--workers 3] [--families a,b] | --summary"""
import argparse, sys, time, os
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, r"D:\analysis_v3\repo"); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np, pandas as pd, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
OUT = Path(r"D:\SNA_final\perturb"); (OUT / "scores").mkdir(parents=True, exist_ok=True)
STOP = Path(r"D:\SNA_final\_jobs\STOP_w6"); SCR = Path("C:/Users/admin/sna_final_scratch")
REP5 = r"D:\analysis_v3\rq3_5pct\edges\replies.parquet"
R_PERT, RS_PERT = 5, 3
SETTINGS = ([("none", 0)] + [("dropout", p) for p in (10, 30, 50, 70, 90)] + [("rewire", 1), ("cluster", -50), ("cluster", 50), ("signshuffle", 1), ("flipwithin", 1),
            ("tophubs", 1), ("topthreads", 1), ("window", 2), ("window", 4)])
_C = {}


def sides():
    if "side" not in _C:
        r5 = pd.read_parquet(REP5, columns=["comment_id", "week", "source", "target"])
        e = pd.read_parquet(SCR / "A_edges_final_5pct.parquet", columns=["comment_id", "parent_comment_id", "stance_r", "stance_p"]).merge(r5, on="comment_id")
        c = pd.concat([e[["comment_id", "week", "source", "stance_r"]].set_axis(["cid", "week", "u", "s"], axis=1),
                       e[["parent_comment_id", "week", "target", "stance_p"]].set_axis(["cid", "week", "u", "s"], axis=1)]).drop_duplicates(["cid"])
        c = c[c.s.isin(["democratic", "republican"])]
        g = c.assign(v=np.where(c.s == "democratic", 1, -1), week=c.week.astype(str)).groupby(["week", "u"]).v.sum()
        _C["side"] = {w: np.sign(d.droplevel(0)[d.droplevel(0) != 0]) for w, d in g.groupby(level=0)}
    return _C["side"]


def replies():
    if "r" not in _C:
        r = pd.read_parquet(REP5); r["week"] = r.week.astype(str); _C["r"] = r
    return _C["r"]


def regraph(nodes, u, v, w):
    """Keep the giant component of the edge list; relabel. Returns top-like dict and weights."""
    n = len(nodes)
    if len(u) == 0: return None, None
    A = sp.coo_matrix((np.ones(len(u)), (u, v)), shape=(n, n))
    _, lab = connected_components(A, directed=False)
    big = np.argmax(np.bincount(lab[np.r_[u, v]]))
    k = lab[u] == big
    keepn = np.unique(np.r_[u[k], v[k]]); nm = -np.ones(n, int); nm[keepn] = np.arange(len(keepn))
    return {"nodes": nodes[keepn], "u": nm[u[k]], "v": nm[v[k]], "count": np.ones(k.sum())}, w[k]


def swap_rewire(u, v, rng, steps, target_dir=0, goal=None):
    """Degree-preserving double-edge swaps on the edge slots (weights stay with slot). target_dir: 0 random; +1/-1 greedy toward more/less triangles
    until triangles reach goal*initial (or steps exhausted). Returns new u, v, achieved triangle ratio."""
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
        if target_dir and dT * target_dir < 0:  # wrong direction: revert
            adj[a].discard(d); adj[d].discard(a); adj[c].discard(b); adj[b].discard(c)
            adj[a].add(b); adj[b].add(a); adj[c].add(d); adj[d].add(c); continue
        T += dT; u[i], v[i], u[j], v[j] = a, d, c, b
    return u, v, T / T0


def perturb(family, level, r, week, rep, C):
    """returns (top, w, info) for the week's replies r."""
    rng = np.random.default_rng(C.stable_seed("pert", family, level, week, rep))
    if family == "topthreads":
        sz = r.groupby("link_id").source.nunique(); cut = max(1, int(np.ceil(0.01 * len(sz)))); drop = set(sz.sort_values(ascending=False).index[:cut])
        r = r[~r.link_id.isin(drop)].reset_index(drop=True)
    top = C.topology(r); s = C.base_signs(r, "llm_cont"); w = C.pair_weights(top, s, "mean"); nodes, u, v = top["nodes"], top["u"], top["v"]; info = {}
    if family in ("none", "topthreads"): return top, w, info
    if family == "dropout":
        k = rng.random(len(u)) >= level / 100.0; top2, w2 = regraph(nodes, u[k], v[k], w[k]); return top2, w2, info
    if family == "signshuffle": return top, rng.permutation(w), info
    if family == "rewire":
        u2, v2, _ = swap_rewire(u, v, rng, 10 * len(u)); top2, w2 = regraph(nodes, u2, v2, w); return top2, w2, info
    if family == "cluster":
        u2, v2, ach = swap_rewire(u, v, rng, 100 * len(u), 1 if level > 0 else -1, 1 + level / 100.0)
        top2, w2 = regraph(nodes, u2, v2, w); info["triangle_ratio_achieved"] = ach; return top2, w2, info
    if family == "flipwithin":
        sd = sides().get(week, pd.Series(dtype=float)).reindex(nodes).to_numpy(float)
        same = ~np.isnan(sd[u]) & ~np.isnan(sd[v]) & (sd[u] == sd[v]); f = same & (w < 0); w2 = w.copy(); w2[f] = -w2[f]; info["flipped_pairs"] = int(f.sum()); return top, w2, info
    if family == "tophubs":
        deg = np.bincount(np.r_[u, v], minlength=len(nodes)); cut = max(1, int(np.ceil(0.01 * len(nodes)))); drop = np.argsort(-deg, kind="stable")[:cut]
        k = ~(np.isin(u, drop) | np.isin(v, drop)); top2, w2 = regraph(nodes, u[k], v[k], w[k]); return top2, w2, info
    raise ValueError(family)


def task(t):
    import psutil
    try: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception: pass
    from rq3 import core as C
    family, level, rep, week = t
    f = OUT / "scores" / f"{family}_{level}__r{rep}__{week}.csv"
    if f.exists(): return 0
    if STOP.exists(): return -1
    t0 = time.time(); R = replies()
    if family == "window":  # week = first week of the block; block = level consecutive weeks
        wk = _C["weeks"]; i = wk.index(week); blk = wk[i:i + level]; r = R[R.week.isin(blk)].reset_index(drop=True); label = week
        top = C.topology(r); w = C.pair_weights(top, C.base_signs(r, "llm_cont"), "mean"); info = {"n_weeks": len(blk)}
    else:
        r = R[R.week == week].reset_index(drop=True); top, w, info = perturb(family, level, r, week, rep, C)
    if top is None or len(top["u"]) < 5:
        res = {"P_B": np.nan}
    else:
        res, _ = C.score_signed(top, w, R_PERT, RS_PERT, 0, C.stable_seed("null", week, "llm_cont", family, level, rep), with_eig=False)
    pd.DataFrame([{"family": family, "level": level, "rep": rep, "week": week, "P_B": res["P_B"], "n_nodes": 0 if top is None else len(top["nodes"]),
                   "n_edges": 0 if top is None else len(top["u"]), "seconds": time.time() - t0, **info}]).to_csv(f, index=False)
    return 1


def init():
    from rq3 import core  # noqa
    import eval_sb  # noqa
    _C["weeks"] = sorted(replies().week.unique())  # per-process


def weeks_F():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "results/sentiment_B_e298552ea126/code"))
    import eval_sb as E
    return E.sb.weeks_full()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--time", action="store_true"); ap.add_argument("--run", action="store_true"); ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--workers", type=int, default=3); ap.add_argument("--families", default=""); ap.add_argument("--week", default="2016-03-14"); a = ap.parse_args()
    F = weeks_F(); _C["weeks"] = list(F)
    fam = set(a.families.split(",")) if a.families else None
    if a.time:
        rows = []
        for (fm, lv) in SETTINGS:
            if fm == "window" and False: continue
            t0 = time.time(); task((fm, lv, 99, a.week)); rows.append((fm, lv, round(time.time() - t0, 1)))
            print(rows[-1], flush=True)
        per_week = sum(x[2] for x in rows); print("one week, all settings (s):", round(per_week, 1))
        print(f"extrapolation: 51 weeks x {a.reps} reps (window settings run on blocks, ~same cost per block) = {per_week * 51 * a.reps / 3600:.1f} CPU-h; with 3 workers {per_week * 51 * a.reps / 3600 / 3:.1f} h")
        return
    tasks = []
    for rep in range(a.reps):
        for fm, lv in SETTINGS:
            if fam and fm not in fam: continue
            wks = F if fm != "window" else F[::lv] if False else [w for i, w in enumerate(F) if i % lv == 0 and i + lv <= len(F)]
            tasks += [(fm, lv, rep, w) for w in wks]
    with Pool(a.workers, initializer=init) as p:
        for i, x in enumerate(p.imap_unordered(task, tasks, chunksize=4)):
            if i % 100 == 0: print(i, len(tasks), time.strftime("%T"), flush=True)
    print("done")


if __name__ == "__main__":
    main()
