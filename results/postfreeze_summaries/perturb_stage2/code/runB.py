"""B 20% perturbations, stage 2. usage: runB.py --time [week] | --run [--reps 5] [--shard-workers 1]. Resume-safe per-task csv, atomic claims; start more copies to add workers.
No new task after 21:30 Sun 6 Dec or if STOP exists."""
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))) if (os := __import__("os")) else None
from p2_common import *
sys.path.insert(0, os.path.expanduser("~/analysis_v3/repo"))
from rq3 import core as C
OUT = ROOT / "scores_B20"; OUT.mkdir(parents=True, exist_ok=True)
R_PERT, RS_PERT = 5, 3
F = weeks20(); _R = {}
def wk(w):
    if w not in _R: _R[w] = pd.read_parquet(SW / f"weeks_20pct/{w}.parquet")
    return _R[w]


def perturb(family, level, r, week, rep):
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
        m = pd.concat([pd.Series(r.uid_s.to_numpy(), index=r.source.to_numpy()), pd.Series(r.uid_t.to_numpy(), index=r.target.to_numpy())]); m = m[~m.index.duplicated()]
        sd = pd.Series(nodes).map(m).map(side_of(week)).to_numpy(float)
        same = ~np.isnan(sd[u]) & ~np.isnan(sd[v]) & (sd[u] == sd[v]); f = same & (w < 0); w2 = w.copy(); w2[f] = -w2[f]; info["flipped_pairs"] = int(f.sum()); return top, w2, info
    if family == "tophubs":
        deg = np.bincount(np.r_[u, v], minlength=len(nodes)); cut = max(1, int(np.ceil(0.01 * len(nodes)))); drop = np.argsort(-deg, kind="stable")[:cut]
        k = ~(np.isin(u, drop) | np.isin(v, drop)); top2, w2 = regraph(nodes, u[k], v[k], w[k]); return top2, w2, info
    raise ValueError(family)


def task(t, force=False):
    family, level, rep, week = t
    f = OUT / f"{family}_{level}__r{rep}__{week}.csv"
    if f.exists(): return 0
    if not force and ((ROOT / "STOP").exists() or time.time() > DEAD): return -1
    if not claim(f): return 0
    t0 = time.time()
    if family == "window":
        i = F.index(week); blk = F[i:i + level]; r = pd.concat([wk(w) for w in blk], ignore_index=True)
        top = C.topology(r); w = C.pair_weights(top, C.base_signs(r, "llm_cont"), "mean"); info = {"n_weeks": len(blk)}
    else:
        top, w, info = perturb(family, level, wk(week), week, rep)
    if top is None or len(top["u"]) < 5: res = {"P_B": np.nan}
    else: res, _ = C.score_signed(top, w, R_PERT, RS_PERT, 0, C.stable_seed("null", week, "llm_cont", family, level, rep), with_eig=False)
    pd.DataFrame([{"family": family, "level": level, "rep": rep, "week": week, "P_B": res["P_B"], "n_nodes": 0 if top is None else len(top["nodes"]),
                   "n_edges": 0 if top is None else len(top["u"]), "seconds": time.time() - t0, **info}]).to_csv(str(f) + ".tmp", index=False)
    os.replace(str(f) + ".tmp", f); return 1


def tasks(reps):
    T = []
    for rep in range(reps):
        for fm, lv in SETTINGS:
            wks = F if fm != "window" else [w for i, w in enumerate(F) if i % lv == 0 and i + lv <= len(F)]
            T += [(fm, lv, rep, w) for w in wks]
    return T


if __name__ == "__main__":
    if sys.argv[1] == "--time":
        wkk = sys.argv[2] if len(sys.argv) > 2 else "2016-03-14"; ROOT_T = OUT
        for fm, lv in SETTINGS:
            t0 = time.time(); r = None
            try:
                if fm == "window":
                    i = F.index(wkk); blk = F[i:i + lv]; rr = pd.concat([wk(w) for w in blk], ignore_index=True); top = C.topology(rr); w = C.pair_weights(top, C.base_signs(rr, "llm_cont"), "mean")
                else: top, w, _ = perturb(fm, lv, wk(wkk), wkk, 99)
                if top is not None: C.score_signed(top, w, R_PERT, RS_PERT, 0, 1, with_eig=False)
            except Exception as e: print("ERR", fm, lv, repr(e))
            print(fm, lv, round(time.time() - t0, 1), flush=True)
    else:
        reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 5
        os.nice(10); T = tasks(reps); n = 0
        for t in T:
            try: r = task(t)
            except Exception as e:
                import traceback; f_ = (OUT / f"{t[0]}_{t[1]}__r{t[2]}__{t[3]}.csv"); open(str(f_) + ".err", "a").write(traceback.format_exc()); 
                try: os.remove(str(f_) + ".lock")
                except OSError: pass
                print("ERR", t, repr(e), flush=True); continue
            if r == -1: print("stop/deadline"); break
            n += r
            if r == 1 and n % 20 == 0: print(n, time.strftime("%T"), flush=True)
        print("worker done", n, flush=True)
