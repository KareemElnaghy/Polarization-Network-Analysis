"""C "stored side map" arm, stage 2: the perturbed graph is scored with the STORED side map of the chosen config (no retraining, no side-map refit; S1 on the perturbed pair graph).
This isolates the aggregation step of C (graph + stored map -> S1); it does not measure how the GCN reacts. 5% and 20%. Rules: RULES_stage2.md.
usage: runCs.py 5pct|20pct [--reps 5]. Resume-safe per-task csv, atomic claims."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p2_common import *
sys.path.insert(0, str(GC / "code"))
import gcn_train as G
import runC
SIZE = sys.argv[1]
OUT = ROOT / f"scores_Cs{SIZE[:-3]}"; OUT.mkdir(parents=True, exist_ok=True)
ch = json.load(open(GC / f"out/{SIZE}/chosen.json")); c = ch["config"]
CELL = f"C_signed__h{c['hidden']}_l{c['layers']}_d{c['dropout']}_{c['weight']}" + ("_lt" if c["label_trick"] == "on" else "")
F = weeks5() if SIZE == "5pct" else weeks20()
SET_C = [s for s in SETTINGS if s[0] != "window"]


def task(t):
    family, level, rep, week = t
    f = OUT / f"{family}_{level}__r{rep}__{week}.csv"
    if f.exists(): return 0
    if (ROOT / "STOP").exists() or time.time() > DEAD: return -1
    if not claim(f): return 0
    t0 = time.time()
    N = pd.read_parquet(GC / f"cache/{SIZE}/nodes_{week}.parquet"); E = pd.read_parquet(GC / f"cache/{SIZE}/edges_{week}.parquet")
    N2, E2, info = runC.perturb(family, level, N, E, week, rep)
    mp = np.load(GC / f"out/{SIZE}/{ch['train_id']}/{CELL}/{week}.npz")["full"].astype(float)
    g = E2[E2.ns != E2.nt]; S1 = np.nan; npair = 0
    if len(g) >= 5:
        PW = G.pair_graph(g, len(N)); pu, pv = mp[PW.a.to_numpy()], mp[PW.b.to_numpy()]; cc = pu * (1 - pv) + pv * (1 - pu); w = PW.w.to_numpy(); npair = len(PW)
        S1 = float(1 - (cc * np.maximum(w, 0) + (1 - cc) * np.maximum(-w, 0)).sum() / np.abs(w).sum())
    pd.DataFrame([{"family": family, "level": level, "rep": rep, "week": week, "S1": S1, "n_pairs_giant": npair, "n_nodes": len(N), "seconds": time.time() - t0, **info}]).to_csv(str(f) + ".tmp", index=False)
    os.replace(str(f) + ".tmp", f); return 1


if __name__ == "__main__":
    reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 5
    os.nice(10); n = 0
    T = [(fm, lv, rep, w) for rep in range(reps) for fm, lv in SET_C for w in F if not (rep > 0 and fm in ("none", "flipwithin", "tophubs", "topthreads"))]
    for t in T:
        try: r = task(t)
        except Exception as e:
            import traceback; f_ = OUT / f"{t[0]}_{t[1]}__r{t[2]}__{t[3]}.csv"; open(str(f_) + ".err", "a").write(traceback.format_exc())
            try: os.remove(str(f_) + ".lock")
            except OSError: pass
            print("ERR", t, repr(e), flush=True); continue
        if r == -1: print("stop/deadline"); break
        n += r
        if r == 1 and n % 20 == 0: print(n, time.strftime("%T"), flush=True)
    print("worker done", n, flush=True)
