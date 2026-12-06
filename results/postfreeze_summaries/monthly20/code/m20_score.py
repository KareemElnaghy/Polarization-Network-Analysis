"""Monthly 20% scoring (post-freeze, exploratory; rules monthly20/RULES.md on D: SNA_final timescale). Arms: B_llm, B_a3 (soft A3 signs), B_vader (soft), B_rob (soft), plus secondary vader3 / rob_hard (point only).
Reply-level pooling per calendar month (monthly_windows.json); rq3.core unchanged (arm_signs/topology/pair_weights/score_signed, restarts 10, solver seed 0, null seed stable_seed('null', month, arm)); same call as w6_timescale / w6_monthly_halves.
One parquet per task (resumable). usage: m20_score.py --R 10 --Rsplit 5 --seeds 2 --workers 5 [--test]"""
import argparse, json, os, sys, time
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"): os.environ[k] = "1"
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, r"D:\analysis_v3\repo")
import numpy as np, pandas as pd
OUT = Path(r"D:\SNA_final\timescale\monthly20"); TASKS = OUT / "tasks"; TASKS.mkdir(exist_ok=True)
REP = r"D:\analysis_v3\rq3_20pct\edges\replies.parquet"; SENT = Path(r"D:\sentiment_B_e298552ea126\work\sent"); A3 = r"D:\SNA_final\a3signs\a3_probs_v2.csv.gz"
MON = json.load(open(r"D:\SNA_final\timescale\monthly_windows.json"))
STOP = Path(r"D:\SNA_final\_jobs\STOP_m20")
ARMS = {"B_llm": "llm_cont", "B_a3": "llm_cont", "B_vader": "llm_cont", "B_rob": "llm_cont", "B_vader3": "vader3", "B_rob_hard": "llm_bin"}
SPLIT_ARMS = ["B_llm", "B_a3", "B_vader", "B_rob"]
_A3 = None


def labels(model, s):  # copy of sb.labels (D:\sentiment_B_e298552ea126 code, read only)
    o = pd.DataFrame({"comment_id": s.comment_id.to_numpy()})
    if model == "roberta":
        P = s[["positive", "neutral", "negative"]].to_numpy(float)
        o["p_agree"], o["p_neutral"], o["p_disagree"] = P[:, 0], P[:, 1], P[:, 2]
        o["f_agreement"] = np.array(["agree", "neutral", "disagree"])[P.argmax(1)]
    else:
        c = s.vader.to_numpy(float)
        o["p_agree"], o["p_neutral"], o["p_disagree"] = np.maximum(c, 0), 1 - np.abs(c), np.maximum(-c, 0)
        o["f_agreement"] = np.select([c >= 0.05, c <= -0.05], ["agree", "disagree"], "neutral")
    return o


def month_replies(arm, mkey):
    global _A3
    wk = MON[mkey]
    r = pd.read_parquet(REP, filters=[("week", "in", wk)]); r["week"] = r.week.astype(str)
    cover = {"weeks": wk, "n_replies_all": len(r)}
    if arm in ("B_vader", "B_vader3"):
        if arm == "B_vader":
            lab = labels("vader", r[["comment_id", "vader"]]); r = r.drop(columns=["p_agree", "p_neutral", "p_disagree", "f_agreement"]).merge(lab, on="comment_id", validate="1:1")
    elif arm in ("B_rob", "B_rob_hard"):
        s = pd.concat([pd.read_parquet(SENT / f"roberta/20pct/{w}.parquet") for w in wk], ignore_index=True)
        lab = labels("roberta", s); r = r.drop(columns=["p_agree", "p_neutral", "p_disagree", "f_agreement"]).merge(lab, on="comment_id", how="left", validate="1:1")
        assert r.p_agree.notna().all(), "roberta labels missing"
    elif arm == "B_a3":
        if _A3 is None: _A3 = pd.read_csv(A3).drop_duplicates("h")
        r = r.merge(_A3, on="h", how="left"); cover["a3_coverage"] = float(r.a3.notna().mean()); r = r[r.a3.notna()].copy()
        r["p_agree"], r["p_disagree"], r["p_neutral"] = r.p_yes, r.p_no, r.p_dk
    return r.reset_index(drop=True), cover


def task(t):
    import psutil
    try: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception: pass
    from rq3 import core as Cr
    arm, mkey, stage, seed, R = t
    f = TASKS / f"{arm}__{mkey}__{stage}{'' if seed is None else '__s%d' % seed}.json"
    if f.exists(): return 0
    if STOP.exists(): return -1
    t0 = time.time(); r, cover = month_replies(arm, mkey); barm = ARMS[arm]
    if stage == "split":
        th = np.sort(r.link_id.unique()); h1 = set(np.random.default_rng(Cr.stable_seed("split", mkey, seed)).permutation(th)[: len(th) // 2])
        parts = {0: r[r.link_id.isin(h1)].reset_index(drop=True), 1: r[~r.link_id.isin(h1)].reset_index(drop=True)}
    else: parts = {-1: r}
    rows = []
    for half, rr in parts.items():
        s, _ = Cr.arm_signs(rr, barm, mkey); top = Cr.topology(rr); w = Cr.pair_weights(top, s, "mean")
        res, _ = Cr.score_signed(top, w, R, 10, 0, Cr.stable_seed("null", mkey, barm), with_eig=False)
        rows.append(dict(arm=arm, month=mkey, stage=stage, seed=seed, half=half, P_B=res["P_B"], n_replies=len(rr), n_pairs=len(top["u"]), R=R, **{k: v for k, v in cover.items() if k != "weeks"}, n_weeks=len(cover["weeks"])))
    for x in rows: x["seconds"] = round(time.time() - t0, 1)
    tmp = Path(str(f) + ".tmp"); tmp.write_text(json.dumps(rows, default=float)); tmp.replace(f)
    return 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--R", type=int, default=10); ap.add_argument("--Rsplit", type=int, default=5); ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--workers", type=int, default=5); ap.add_argument("--test", default=""); a = ap.parse_args()
    if a.test:
        arm, m = a.test.split(":"); print(task((arm, m, "point", None, a.R))); return
    ks = list(MON); T = [(arm, m, "point", None, a.R) for m in ks for arm in ARMS]
    for s in range(a.seeds): T += [(arm, m, "split", s, a.Rsplit) for m in ks for arm in SPLIT_ARMS]
    # point tasks first, then seed-major splits; within a stage the big months first
    with Pool(a.workers) as p:
        for i, x in enumerate(p.imap(task, T, chunksize=1)):
            if i % 5 == 0: print(i, len(T), time.strftime("%T"), flush=True)
    print("done")


if __name__ == "__main__": main()
