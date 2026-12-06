"""P_B on synthetic SBM graphs. usage: run_pb.py --time | --run [--workers 4]"""
import sys, time, json, argparse
sys.path.insert(0, r"D:\analysis_v3\repo"); sys.path.insert(0, r"D:\SNA_final\sbm")
import numpy as np, pandas as pd
from multiprocessing import Pool
from pathlib import Path
from rq3.core import topology, pair_weights, score_signed
import sbm_gen as G
OUT = Path(r"D:\SNA_final\sbm"); REPS = 6

def task(t):
    dens, acc, pi, rep = t
    R, block, _ = G.gen(dens, acc, pi, rep)
    top = topology(R); w = pair_weights(top, R.s.to_numpy(), "mean")
    t0 = time.time()
    out, _ = score_signed(top, w, R=5, restarts=3, seed=rep, null_seed=1000 + rep, with_eig=False)
    return dict(dens=dens, acc=acc, pi=pi, rep=rep, n=len(top["nodes"]), m=len(top["u"]), P_B=out["P_B"], F_obs=out["F_obs"],
                F_null=out["F_null_mean"], F_over_A=out["F_over_A"], sec=round(time.time() - t0, 1))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--time", action="store_true"); ap.add_argument("--run", action="store_true"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.time:
        print(task(("5", "accB73", 0.6, 0)))
    if a.run:
        f = OUT / "pb_results.csv"
        done = set(map(tuple, pd.read_csv(f)[["dens", "acc", "pi", "rep"]].astype(str).values)) if f.exists() else set()
        tasks = [(d, ac, p, r) for d in G.DEG for ac in G.ACC for p in G.PI for r in range(REPS) if (d, ac, str(p), str(r)) not in done]
        print(len(tasks), "tasks", flush=True)
        with Pool(a.workers) as pool, open(f, "a") as fh:
            for i, r in enumerate(pool.imap_unordered(task, tasks)):
                pd.DataFrame([r]).to_csv(fh, header=(fh.tell() == 0), index=False); fh.flush()
                if i % 20 == 0: print(i, r, flush=True)
