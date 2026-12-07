"""C (frozen chosen GCN config, 5%) perturbations, stage 2. The per-model GCN weights are NOT stored (only the output side maps), so inference-only is impossible:
the chosen config (C_signed h16 l2 d0.3 soft label trick, 5 folds x 5 seeds, same training settings) is retrained on each perturbed week. Rules: RULES_stage2.md.
usage: runC.py --run [--reps 1]. Resume-safe per-task csv, atomic claims; start more copies to add workers. No new task after 21:30 or if STOP exists."""
import sys, os, hashlib, shutil, tempfile; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p2_common import *
sys.path.insert(0, str(GC / "code"))
import gcn_train as G
SIZE = os.environ.get("C_SIZE", "5pct")
OUT = ROOT / ("scores_C5" if SIZE == "5pct" else "scores_C20"); OUT.mkdir(parents=True, exist_ok=True)
ch = json.load(open(GC / f"out/{SIZE}/chosen.json"))["config"]
CFG = G.config(SIZE); TR = CFG["train"]
sseed = lambda *p: int(hashlib.sha1("|".join(map(str, p)).encode()).hexdigest()[:8], 16)   # = rq3.core.stable_seed
SET_C = [s for s in SETTINGS if s[0] != "window"]
F = weeks5() if SIZE == "5pct" else weeks20()
PRIO = ["none", "signshuffle", "rewire", "dropout50", "dropout90", "tophubs", "topthreads"]


def perturb(family, level, N, E, week, rep):
    """returns (N2, E2, info). Perturbs user pairs exactly as stage 1; the replies of a pair move/stay/flip with it."""
    rng = np.random.default_rng(sseed("pert", family, level, week, rep)); info = {}
    if family == "none": return N, E, info
    E = E.reset_index(drop=True)
    if family == "topthreads":
        sz = pd.DataFrame({"l": np.r_[E.link_id, E.link_id], "u": np.r_[E.ns, E.nt]}).drop_duplicates().groupby("l").size()
        cut = max(1, int(np.ceil(0.01 * len(sz)))); drop = set(sz.sort_values(ascending=False, kind="stable").index[:cut]); E = E[~E.link_id.isin(drop)].reset_index(drop=True)
    ok = (E.ns != E.nt).to_numpy(); E = E[ok].reset_index(drop=True)
    a = np.minimum(E.ns, E.nt).to_numpy(); b = np.maximum(E.ns, E.nt).to_numpy()
    codes, uniq = pd.factorize(pd.MultiIndex.from_arrays([a, b])); m = len(uniq)
    u = np.array([x[0] for x in uniq]); v = np.array([x[1] for x in uniq])
    wp = np.bincount(codes, weights=E.w.to_numpy(float), minlength=m) / np.bincount(codes, minlength=m)   # pair mean weight (as P_B / S1)
    src = np.arange(m); mult = np.ones(m); keep = np.ones(m, bool); u2, v2 = u, v
    if family == "dropout": keep = rng.random(m) >= level / 100.0
    elif family == "signshuffle": src = rng.permutation(m)
    elif family == "rewire": u2, v2, _ = swap_rewire(u, v, rng, 10 * m)
    elif family == "cluster":
        u2, v2, ach = swap_rewire(u, v, rng, 100 * m, 1 if level > 0 else -1, 1 + level / 100.0); info["triangle_ratio_achieved"] = ach
    elif family == "flipwithin":
        sd = np.where(N.label_final.isna(), np.nan, np.where(N.label_final == 0, 1.0, -1.0)); same = ~np.isnan(sd[u]) & ~np.isnan(sd[v]) & (sd[u] == sd[v])
        f = same & (wp < 0); mult[f] = -1; info["flipped_pairs"] = int(f.sum())
    elif family == "tophubs":
        deg = np.bincount(np.r_[u, v], minlength=len(N)); nn = int((deg > 0).sum()); cut = max(1, int(np.ceil(0.01 * nn))); drop = np.argsort(-deg, kind="stable")[:cut]
        keep = ~(np.isin(u, drop) | np.isin(v, drop))
    elif family != "topthreads": raise ValueError(family)
    order = np.argsort(codes, kind="stable"); cnt = np.bincount(codes, minlength=m); off = np.r_[0, np.cumsum(cnt)]
    new = np.flatnonzero(keep); s = src[new]
    idx = np.concatenate([order[off[x]:off[x + 1]] for x in s]) if len(new) else np.array([], int)
    slot = np.repeat(new, cnt[s])
    E2 = E.iloc[idx].reset_index(drop=True).copy(); E2["ns"] = u2[slot]; E2["nt"] = v2[slot]; E2["w"] = E2.w.to_numpy(float) * mult[slot]
    N2 = N.copy(); deg = np.bincount(np.r_[E2.ns, E2.nt], minlength=len(N)); N2["log_deg"] = np.log1p(deg)
    info["n_pairs_after"] = int(len(new)); return N2, E2, info


def task(t, force=False):
    family, level, rep, week = t
    f = OUT / f"{family}_{level}__r{rep}__{week}.csv"
    if f.exists(): return 0
    if not force and ((ROOT / "STOP").exists() or time.time() > DEAD): return -1
    if not claim(f): return 0
    t0 = time.time()
    N = pd.read_parquet(GC / f"cache/{SIZE}/nodes_{week}.parquet"); E = pd.read_parquet(GC / f"cache/{SIZE}/edges_{week}.parquet")
    N2, E2, info = perturb(family, level, N, E, week, rep)
    tmp = Path(tempfile.mkdtemp(prefix="p2c_", dir=str(ROOT))); (tmp / f"cache/{SIZE}").mkdir(parents=True)
    try:
        if len(E2[E2.ns != E2.nt]) < 5: res = {"S1": np.nan}
        else:
            N2.to_parquet(tmp / f"cache/{SIZE}/nodes_{week}.parquet", index=False); E2.to_parquet(tmp / f"cache/{SIZE}/edges_{week}.parquet", index=False)
            G.ROOT = tmp
            p = str(tmp / "out.npz")
            G.run_task((SIZE, "C_signed", ch["hidden"], ch["layers"], ch["dropout"], ch["weight"], ch["label_trick"], week, TR, p))
            res = json.loads(str(np.load(p)["info"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    pd.DataFrame([{"family": family, "level": level, "rep": rep, "week": week, "S1": res.get("S1", np.nan), "S1_pred": res.get("S1_pred", np.nan), "auc": res.get("auc", np.nan),
                   "n_nodes": len(N), "n_edges": int((E2.ns != E2.nt).sum()), "seconds": time.time() - t0, **info}]).to_csv(str(f) + ".tmp", index=False)
    os.replace(str(f) + ".tmp", f); return 1


def tasks(reps):
    if SIZE == "5pct":
        return [(fm, lv, rep, w) for rep in range(reps) for fm, lv in SET_C for w in F if not (rep > 0 and fm in ("none", "flipwithin", "tophubs", "topthreads"))]
    nu = {w: len(pd.read_parquet(GC / f"cache/{SIZE}/nodes_{w}.parquet", columns=["uid"])) for w in F}
    Fs = sorted(F, key=lambda w: -nu[w])   # largest weeks first, so no long task is left for the end
    key = lambda s: PRIO.index(s[0] + (str(s[1]) if s[0] == "dropout" else "")) if (s[0] + (str(s[1]) if s[0] == "dropout" else "")) in PRIO else 99
    return [(fm, lv, rep, w) for rep in range(reps) for fm, lv in sorted(SET_C, key=key) for w in Fs
            if not (rep > 0 and fm in ("none", "flipwithin", "tophubs", "topthreads"))]


if __name__ == "__main__":
    reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 1
    os.nice(10); n = 0
    for t in tasks(reps):
        try: r = task(t)
        except Exception as e:
            import traceback; f_ = (OUT / f"{t[0]}_{t[1]}__r{t[2]}__{t[3]}.csv"); open(str(f_) + ".err", "a").write(traceback.format_exc()); 
            try: os.remove(str(f_) + ".lock")
            except OSError: pass
            print("ERR", t, repr(e), flush=True); continue
        if r == -1: print("stop/deadline"); break
        n += r
        if r == 1 and n % 10 == 0: print(n, time.strftime("%T"), flush=True)
    print("worker done", n, flush=True)
