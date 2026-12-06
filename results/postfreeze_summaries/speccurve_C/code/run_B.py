"""B spec curve scoring. usage: run_B.py 5pct|20pct workers [deadline_epoch]. Resume-safe: one json per (spec, input, week) in res/B_<size>/, skipped if present. No new task starts after the deadline or if res/STOP exists."""
import sys; sys.path.insert(0, "/home/group01/sna_final/speccurve/code")
from sc_lib import *
import time
from rq3 import core as C
from multiprocessing import Pool
size = sys.argv[1]; NW = int(sys.argv[2]); DEAD = float(sys.argv[3]) if len(sys.argv) > 3 else 1e18
OUT = RES / f"B_{size}"; OUT.mkdir(parents=True, exist_ok=True)
WK = weeks(); CACHE = {}; PAN = None; PI = None


def init():
    global PAN, PI
    os.nice(10); PAN = panel(26); PI = pis()


def wk(w):
    if w not in CACHE:
        r = pd.read_parquet(ROOT / f"weeks_{size}/{w}.parquet")
        v2 = (r.p_agree - r.p_disagree).to_numpy(float); v1 = ((r.p_agree - r.p_disagree) * (1 - r.p_neutral)).to_numpy(float)   # = rq3.core.base_signs llm_cont
        CACHE[w] = dict(r=r[["source", "target"]], v1=v1, v2=v2, link=r.link_id.to_numpy(), us=r.uid_s.to_numpy(), ut=r.uid_t.to_numpy(), tk=None, sm=sidemap(w))
    return CACHE[w]


def jf(t): return OUT / t["tag"] / t["input"] / f"{t['week']}.json"


def run(t):
    f = jf(t)
    if f.exists(): return "skip"
    if time.time() > DEAD or (RES / "STOP").exists(): return "late"
    t0 = time.time(); d = wk(t["week"]); sp = t["spec"]
    if sp["f5"] and d["tk"] is None: d["tk"] = trim_keep(d["link"], d["r"].source.to_numpy(), d["r"].target.to_numpy())
    keep, s = select(sp, t["input"], d["us"], d["ut"], d["link"], d["v1"], d["v2"], d["tk"], PAN, d["sm"], PI)
    row = {"spec": t["tag"], "week": t["week"], "input": t["input"], "R": t["R"], "restarts": t["restarts"]}
    if keep.sum() < 10:
        row |= {"P_B": np.nan}
    else:
        rr = d["r"][keep].reset_index(drop=True); ss = s[keep]
        top = C.topology(rr); w = C.pair_weights(top, ss, "sum" if sp["f3"] else "mean")
        if sp["f4"]: n = top["count"]; w = w * n / (n + K_SHRINK)
        res, _ = C.score_signed(top, w, t["R"], t["restarts"], 0, C.stable_seed("null", t["week"], "llm_cont"), with_eig=False)
        row |= {k: float(res[k]) for k in ("P_B", "F_obs", "A", "F_null_mean", "F_null_sd")} | {"n_users": len(top["nodes"]), "n_edges": len(top["u"]), "n_replies": int((top["pidx"] >= 0).sum())}
    row["seconds"] = time.time() - t0
    f.parent.mkdir(parents=True, exist_ok=True); json.dump(row, open(f.with_suffix(".tmp"), "w")); os.replace(f.with_suffix(".tmp"), f)
    return "done"


def tasks():
    S = specs(); T = []
    def add(sp, tag, inputs, R, rs):
        for inp in inputs:
            for w in WK: T.append({"spec": sp, "tag": tag, "input": inp, "week": w, "R": R, "restarts": rs})
    add(S[0], S[0]["id"], ("base", "T2", "T3"), 20, 10)                      # baseline R=20 as RQ III
    add(S[0], "BASE_R5_r3", ("base",), 5, 3); add(S[0], "BASE_R5_r10", ("base",), 5, 10)
    for sp in S[1:]: add(sp, sp["id"], ("base", "T2", "T3"), 5, 3)
    return T


if __name__ == "__main__":
    T = tasks(); print(size, "tasks", len(T), flush=True); cnt = {}; t0 = time.time()
    with Pool(NW, initializer=init) as p:
        for i, r in enumerate(p.imap(run, T, chunksize=1)):
            cnt[r] = cnt.get(r, 0) + 1
            if i % 25 == 0 or r == "late" and cnt[r] == 1:
                json.dump({"size": size, "tasks": len(T), "counts": cnt, "elapsed_s": time.time() - t0, "now": time.strftime("%F %T")}, open(OUT / "progress.json", "w"))
    json.dump({"size": size, "tasks": len(T), "counts": cnt, "elapsed_s": time.time() - t0, "now": time.strftime("%F %T"), "finished": True}, open(OUT / "progress.json", "w"))
    print("finished", cnt, flush=True)
