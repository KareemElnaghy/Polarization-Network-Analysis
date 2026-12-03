"""RQ III arm 'B A3 signs': B's own scorer (rq3.run.signed_row: R=20 sign shuffles, 10 restarts, frustration seed 0) on the B reply set with edge signs from A3
(stored logprobs, soft = (p_agree - p_disagree)(1 - p_neutral); hard sensitivity). Rules: results/postfreeze_summaries/a3signs/RULES.md. POST-FREEZE, EXPLORATORY.
usage: a3_signed_b.py --size 5 --stage point|split --seeds 0,1 --workers 3. Resumable (one parquet per task). BELOW_NORMAL priority."""
import argparse, sys, time
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, r"D:\analysis_v3\repo"); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np, pandas as pd
from w6_timescale import REP
W = Path(r"D:\SNA_final\a3signs"); OUT = W / "scores"; STOP = Path(r"D:\SNA_final\_jobs\STOP_w6")
_R = {}


def replies(size):
    if size not in _R:
        r = pd.read_parquet(REP[size]); r["week"] = r.week.astype(str)
        a = pd.read_csv(W / ("a3_probs_v2.csv.gz" if size == "20" else "a3_probs.csv.gz")).drop_duplicates("h")
        n0 = len(r); r = r.merge(a, on="h", how="left")
        r["has_a3"] = r.a3.notna()
        _R[size] = r
    return _R[size]


def task(t):
    import psutil
    try: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception: pass
    from rq3 import run as RR, core as C
    size, week, variant, stage, seed = t
    f = OUT / f"{size}__{variant}__{stage}__{week}" ; f = Path(str(f) + ("" if seed is None else f"__s{seed}") + ".parquet")
    if f.exists(): return 0
    if STOP.exists(): return -1
    t0 = time.time()
    R = replies(size); r = R[R.week == week]; cover = float(r.has_a3.mean()); r = r[r.has_a3].copy()
    if variant == "soft":
        r["p_agree"], r["p_disagree"], r["p_neutral"] = r.p_yes, r.p_no, r.p_dk; arm = "llm_cont"
    else:
        r["f_agreement"] = r.a3.map({"yes": "agree", "no": "disagree", "dont_know": "neutral"}); arm = "llm_bin"
    r = r.reset_index(drop=True)
    if stage == "split":
        th = np.sort(r.link_id.unique()); h1 = set(np.random.default_rng(C.stable_seed("split", week, seed)).permutation(th)[: len(th) // 2])
        halves = {0: r[r.link_id.isin(h1)].reset_index(drop=True), 1: r[~r.link_id.isin(h1)].reset_index(drop=True)}
    else: halves = {None: r}
    rows = []
    for half, rr in halves.items():
        row, _, _ = RR.signed_row(rr, week, arm, 20, 10, 0)
        rows.append({"size": size, "week": week, "variant": variant, "stage": stage, "seed": seed, "half": half, "a3_coverage": cover, **row})
    d = pd.DataFrame(rows); d["seconds"] = time.time() - t0; d["tag"] = "post-freeze, exploratory"
    OUT.mkdir(parents=True, exist_ok=True); d.to_parquet(str(f) + ".tmp"); Path(str(f) + ".tmp").replace(f)
    return 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--size", default="5"); ap.add_argument("--stage", default="point"); ap.add_argument("--variants", default="soft")
    ap.add_argument("--seeds", default="0"); ap.add_argument("--workers", type=int, default=3); a = ap.parse_args()
    r = replies(a.size); weeks = sorted(r.week.unique())
    seeds = [None] if a.stage == "point" else [int(x) for x in a.seeds.split(",")]
    tasks = [(a.size, w, v, a.stage, s) for s in seeds for v in a.variants.split(",") for w in weeks]
    with Pool(a.workers) as p:
        for i, x in enumerate(p.imap_unordered(task, tasks)):
            if i % 10 == 0: print(i, len(tasks), time.strftime("%T"), flush=True)
    print("done")


if __name__ == "__main__":
    main()
