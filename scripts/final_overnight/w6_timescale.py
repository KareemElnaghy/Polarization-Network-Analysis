"""W6 timescale (post-freeze, exploratory). Rescore P_A (5%), P_B (5%, 20%) from the reply level on biweekly and monthly windows.
rq3.core and chowdhury.weekly UNCHANGED. Resumable per task, one process. usage: w6_timescale.py [--test R] [--deadline HH:MM]"""
import sys, os, time, json, zlib, argparse
from pathlib import Path
sys.path.insert(0, r"D:\analysis_v3\repo")
import numpy as np, pandas as pd, psutil
OUT = Path(r"D:\SNA_final\timescale")
SCR = Path(r"C:\Users\admin\sna_final_scratch")
REP = {"5": r"D:\analysis_v3\rq3_5pct\edges\replies.parquet", "20": r"D:\analysis_v3\rq3_20pct\edges\replies.parquet"}
GTP = r"D:\analysis_v3\rq124_5pct\gt_cache\e298552ea126\gt_table.csv"
STOP = Path(r"D:\SNA_final\_jobs\STOP_w6")


def low():
    try: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception: pass


def windows():
    gt = pd.read_csv(GTP)
    weeks = sorted(gt[~gt.partial.astype(str).str.lower().eq("true")].week)
    bi = {f"bw{i+1:02d}_{weeks[2*i]}": weeks[2*i:2*i+2] for i in range(len(weeks) // 2)}
    mo = {}
    for w in weeks:
        mo.setdefault("m" + w[5:7] + "_2016", []).append(w)
    return weeks, {"biweekly": bi, "monthly": mo}


def half_of(link_id, seed=0):
    return zlib.crc32(f"{seed}|{link_id}".encode()) & 1


def task_pb(size, kind, win, wk, half, R):
    from rq3 import core as Cr
    t0 = time.time()
    r = pd.read_parquet(REP[size], filters=[("week", "in", wk)])
    r["week"] = r.week.astype(str)
    if half >= 0:
        r = r[np.array([half_of(x) for x in r.link_id.values]) == half]
    s, _ = Cr.arm_signs(r, "llm_cont", win)
    top = Cr.topology(r)
    w = Cr.pair_weights(top, s, "mean")
    res, _ = Cr.score_signed(top, w, R, 10, 0, Cr.stable_seed("null", win, "llm_cont"), with_eig=False)
    return dict(size=size, kind=kind, win=win, half=half, P_B=res["P_B"], F_obs=res["F_obs"], F_null_mean=res["F_null_mean"],
                n_replies=len(r), n_nodes=len(top["nodes"]), n_pairs=len(top["u"]), R=R, seconds=round(time.time() - t0, 1))


def p_a_all(wins):
    from src.algorithms.pipeline_a import chowdhury as C
    e = pd.read_parquet(SCR / "A_edges_final_5pct.parquet")
    e["week"] = e.week.astype(str)
    rows = []
    for kind, d in wins.items():
        m = {w: k for k, ws in d.items() for w in ws}
        for half in (-1, 0, 1):
            ee = e[e.week.isin(m)].copy()
            if half >= 0:
                ee = ee[np.array([half_of(x) for x in ee.link_id.values]) == half]
            ee["week"] = ee.week.map(m)
            wk = C.weekly(ee).set_index("week")
            for k in d:
                if k in wk.index:
                    rows.append(dict(size="5", kind=kind, win=k, half=half, P_A=wk.loc[k, "P_A"], n_scored=wk.loc[k, "n_scored"], n_conv=wk.loc[k, "n_conversations"]))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=int, default=0)
    ap.add_argument("--R", type=int, default=10)
    ap.add_argument("--deadline", default="2026-12-02 11:40")
    a = ap.parse_args()
    low(); OUT.mkdir(exist_ok=True)
    weeks, wins = windows()
    if a.test:
        print(task_pb("5", "weekly", "2016-01-04", ["2016-01-04"], -1, a.test), "expected weekly P_B -0.010172 (R=20)", flush=True)
        return
    p_a_all(wins).to_csv(OUT / "P_A_windows.csv", index=False)
    print("P_A done", flush=True)
    tasks = []
    five = lambda kind, h: [("5", kind, k, wk, h) for k, wk in wins[kind].items()]
    tasks += five("monthly", -1)
    tasks += [("20", "monthly", k, wk, -1) for k, wk in wins["monthly"].items()]
    tasks += five("biweekly", -1) + five("monthly", 0) + five("monthly", 1)
    tasks += [("20", "biweekly", k, wk, -1) for k, wk in wins["biweekly"].items()]
    tasks += five("biweekly", 0) + five("biweekly", 1)
    done_f = OUT / "P_B_windows.csv"
    have = set()
    if done_f.exists():
        d = pd.read_csv(done_f); have = set(zip(d["size"].astype(str), d["kind"], d["win"], d["half"]))
    end = pd.Timestamp(a.deadline); dur = {}
    for i, t in enumerate(tasks):
        if (t[0], t[1], t[2], t[4]) in have:
            continue
        key = (t[0], t[1], t[4] >= 0)
        if STOP.exists() or pd.Timestamp.now() + pd.Timedelta(seconds=dur.get(key, 0)) > end:
            continue
        r = task_pb(*t, a.R); dur[key] = r["seconds"]
        pd.DataFrame([r]).to_csv(done_f, mode="a", header=not done_f.exists(), index=False)
        (OUT / "heartbeat.json").write_text(json.dumps({"updated": str(pd.Timestamp.now()), "i": i + 1, "of": len(tasks), "last": r}, default=float))
        print(i + 1, len(tasks), r["size"], r["kind"], r["win"], r["half"], round(r["P_B"], 4), r["seconds"], flush=True)
    print("compute finished", flush=True)


if __name__ == "__main__":
    main()
