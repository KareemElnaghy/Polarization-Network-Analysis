"""Monthly split-half reliability for P_B (5% and 20%), same method as the weekly reliability: threads of the window split in two by the
rq3 split draw (rng seeded with stable_seed("split", window, seed), first half of the permuted sorted thread list), P_B on each half, Spearman across the 12
months between the halves, Spearman-Brown, mean over seeds. POST-FREEZE, EXPLORATORY. Windows = W6 monthly windows (w6_timescale.windows()).
Score = pre-registered P_B (llm_cont), rq3.core unchanged; R sign shuffles and 10 restarts as set below (default R = 5: compute limit, stated in the report).
Resumable per task; seed-major order so that finished seeds are usable. usage: w6_monthly_halves.py [--R 5] [--seeds 5] [--sizes 5,20] [--test]"""
import argparse, sys, time, json
from pathlib import Path
sys.path.insert(0, r"D:\analysis_v3\repo")
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np, pandas as pd, psutil
from rq3 import core as Cr
from rq3 import stats as S
from w6_timescale import windows, REP

OUT = Path(r"D:\SNA_final\timescale"); STOP = Path(r"D:\SNA_final\_jobs\STOP_w6")
F = OUT / "P_B_monthly_halves.csv"


def task(size, win, wk, seed, R, restarts):
    t0 = time.time()
    r = pd.read_parquet(REP[size], filters=[("week", "in", wk)]); r["week"] = r.week.astype(str)
    th = np.sort(r.link_id.unique())
    h1 = set(np.random.default_rng(Cr.stable_seed("split", win, seed)).permutation(th)[: len(th) // 2])
    rows = []
    for half, rr in ((0, r[r.link_id.isin(h1)].reset_index(drop=True)), (1, r[~r.link_id.isin(h1)].reset_index(drop=True))):
        s, _ = Cr.arm_signs(rr, "llm_cont", win); top = Cr.topology(rr); w = Cr.pair_weights(top, s, "mean")
        res, _ = Cr.score_signed(top, w, R, restarts, 0, Cr.stable_seed("null", win, "llm_cont"), with_eig=False)
        rows.append(dict(size=size, win=win, seed=seed, half=half, P_B=res["P_B"], n_replies=len(rr), n_pairs=len(top["u"]), R=R, restarts=restarts, seconds=0))
    for x in rows:
        x["seconds"] = round(time.time() - t0, 1)
    return rows


def reliability():
    d = pd.read_csv(F); out = []
    for size, g in d.groupby("size"):
        per = []
        for seed, gg in g.groupby("seed"):
            t = gg.pivot(index="win", columns="half", values="P_B").dropna()
            if len(t) == 12:
                per.append(S.rho(t[0].values, t[1].values))
        if per:
            out.append(dict(size=size, n_windows=12, seeds_complete=len(per), mean_r_half=float(np.mean(per)), per_seed=[round(x, 3) for x in per], reliability_SB=float(S.spearman_brown(np.mean(per)))))
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--R", type=int, default=5); ap.add_argument("--restarts", type=int, default=10)
    ap.add_argument("--seeds", type=int, default=5); ap.add_argument("--sizes", default="5,20"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--deadline", default="2026-12-04 04:50")
    a = ap.parse_args()
    try: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception: pass
    weeks, wins = windows(); mo = wins["monthly"]
    if a.test:
        k = "m05_2016"; print(task("5", k, mo[k], 0, a.R, a.restarts)); return
    have = set()
    if F.exists():
        d = pd.read_csv(F); have = set(zip(d["size"].astype(str), d.win, d.seed))
    end = pd.Timestamp(a.deadline)
    for size in a.sizes.split(","):
        for seed in range(a.seeds):
            for k, wk in mo.items():
                if (size, k, seed) in have: continue
                if STOP.exists() or pd.Timestamp.now() > end: print("stopped"); reliability().to_csv(OUT / "P_B_monthly_reliability.csv", index=False); return
                rows = task(size, k, wk, seed, a.R, a.restarts)
                pd.DataFrame(rows).to_csv(F, mode="a", header=not F.exists(), index=False)
                print(size, seed, k, [round(x["P_B"], 4) for x in rows], rows[0]["seconds"], flush=True)
            reliability().to_csv(OUT / "P_B_monthly_reliability.csv", index=False)
    print("done"); print(reliability().to_string())


if __name__ == "__main__":
    main()
