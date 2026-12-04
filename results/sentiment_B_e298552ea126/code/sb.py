"""Sentiment-B shared code: paths, labels -> B inputs, scoring tasks (B's own scorer rq3.run.signed_row, unchanged, imported from
D:\\analysis_v3\\repo). Post-freeze, exploratory, not part of the frozen results. GT package sha256 e298552ea126553b...fc6b."""
import glob
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

TAG = "post-freeze, exploratory, not part of the frozen results; GT package sha256 e298552ea126553b2fd09fd0e62a0a4d9494a4de0f0156c5699a4f7fad34fc6b"
SHA12 = "e298552ea126"
REPO = Path(r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis")
OUT = REPO / f"results/sentiment_B_{SHA12}"
W = Path(rf"D:\sentiment_B_{SHA12}")
WK = W / "work"
RQ3REPO = Path(r"D:\analysis_v3\repo")
TOXPY = Path(r"D:\SNA_gt\tox_venv\Scripts\python.exe")
INFER = OUT / "code/infer.py"
SUITE = Path(r"D:\SNA_gt\sentiment_suite\scores")
REPLIES = {"5pct": Path(r"D:\analysis_v3\rq3_5pct\edges\replies.parquet"), "20pct": Path(r"D:\analysis_v3\rq3_20pct\edges\replies.parquet")}
RQ3W = {"5pct": Path(r"D:\analysis_v3\rq3_5pct\weekly"), "20pct": Path(r"D:\analysis_v3\rq3_20pct\weekly")}
BFULL = Path(r"D:\analysis_v3\rq124_5pct\bfull")
B20_UNION = Path(r"D:\analysis_v3\rq124_5pct\b20\b20_labels_union.parquet")
MARKERS = REPO / "results/labelling_v3/markers"
PARTIAL = ["2015-12-28", "2016-12-26"]
CUTOFF = pd.Timestamp("2026-12-05 17:30:00")  # was Fri 04 05:00; lifted by Yasmina 4 Dec (labelling stopped), Josh 08:3x       # Cairo local time (this PC's clock)
CUTOFF_NEW_WORK = pd.Timestamp("2026-12-05 16:30:00")  # 20% graph tasks take ~10 min
STOP, PAUSE = W / "STOP", W / "PAUSE"
# arm -> (model, B arm name used by rq3: llm_cont = soft weight (p_a - p_d)(1 - p_n), llm_bin = hard +1/0/-1)
ARMS = {"rob_soft": ("roberta", "llm_cont"), "rob_hard": ("roberta", "llm_bin"), "vader_soft": ("vader", "llm_cont"),
        "tox_soft": ("toxicity", "llm_cont"), "tox_hard": ("toxicity", "llm_bin"), "vader3": ("vader", "vader3"),
        "llm_cont": ("llm", "llm_cont"), "llm_bin": ("llm", "llm_bin")}
MODEL_COLS = {"roberta": ["negative", "neutral", "positive"], "toxicity": ["toxicity"]}


def now():
    return pd.Timestamp.now()


def log(msg, f=None):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    with open(f or (W / "logs/chain.log"), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return line


def write_json(obj, p):
    p = Path(p)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, p)


def atomic_parquet(df, p):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, p)


def weeks_all(size="5pct"):
    return sorted(pd.read_parquet(REPLIES["5pct"], columns=["week"]).week.astype(str).unique())


def weeks_full():
    return [w for w in weeks_all() if w not in PARTIAL]


def b_full_done():
    return sorted(Path(f).name.split("__")[0] for f in glob.glob(str(MARKERS / "*__B__full.json")))


# ---------------------------------------------------------------- sentiment -> B label columns (fixed mapping, PLAN.md)
def labels(model, s: pd.DataFrame) -> pd.DataFrame:
    """s: comment_id + model columns (roberta: negative, neutral, positive; toxicity: toxicity; vader: vader). Returns comment_id, p_agree,
    p_neutral, p_disagree, f_agreement (and vader for the vader3 arm)."""
    o = pd.DataFrame({"comment_id": s.comment_id.to_numpy()})
    if model == "roberta":
        P = s[["positive", "neutral", "negative"]].to_numpy(float)
        o["p_agree"], o["p_neutral"], o["p_disagree"] = P[:, 0], P[:, 1], P[:, 2]
        o["f_agreement"] = np.array(["agree", "neutral", "disagree"])[P.argmax(1)]
    elif model == "toxicity":
        t = s.toxicity.to_numpy(float)
        o["p_agree"], o["p_neutral"], o["p_disagree"] = 1 - t, 0.0, t
        o["f_agreement"] = np.where(t > 0.5, "disagree", "agree")
    elif model == "vader":
        c = s.vader.to_numpy(float)
        o["p_agree"], o["p_neutral"], o["p_disagree"] = np.maximum(c, 0), 1 - np.abs(c), np.maximum(-c, 0)
        o["f_agreement"] = np.select([c >= 0.05, c <= -0.05], ["agree", "disagree"], "neutral")
        o["vader"] = c
    else:
        raise ValueError(model)
    return o


def sent_path(model, size, week):
    return WK / f"sent/{model}/{size}/{week}.parquet"


def week_replies(size, week):
    """B's reply rows for one week (no labels swapped yet)."""
    if size == "full":
        return pd.read_parquet(WK / f"full/{week}.parquet")
    r = pd.read_parquet(REPLIES[size], filters=[("week", "==", week)])
    r["week"] = r.week.astype(str)
    return r.reset_index(drop=True)


def swapped(size, week, arm):
    """Reply table with B's label columns replaced by the arm's sentiment labels (llm arms: unchanged)."""
    model, barm = ARMS[arm]
    r = week_replies(size, week)
    if model == "llm":
        return r, barm
    s = r[["comment_id", "vader"]].copy() if model == "vader" else pd.read_parquet(sent_path(model, size, week))
    lab = labels(model, s).drop(columns=["vader"], errors="ignore")
    r = r.drop(columns=[c for c in ("p_agree", "p_neutral", "p_disagree", "f_agreement") if c in r.columns])
    r = r.merge(lab, on="comment_id", how="left", validate="1:1")
    if r.p_agree.isna().any():
        raise RuntimeError(f"{size} {week} {arm}: {int(r.p_agree.isna().sum())} replies without a sentiment label (week not scored)")
    return r, barm


def score_path(size, arm, stage, week, seed=None):
    return WK / (f"score/{size}/{arm}/{stage}__{week}" + ("" if seed is None else f"__s{seed}") + ".parquet")


def score_task(t):
    """One (size, week, arm, stage, seed) task: B's scorer rq3.run.signed_row (20 sign-shuffle nulls, 10 restarts, frustration seed 0), the
    rq3.run split draw for stage split. Same call as RQ III point / split20 / density_b."""
    import psutil
    try:
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass
    sys.path.insert(0, str(RQ3REPO))
    from rq3 import run as RR
    from rq3 import core as C
    size, week, arm, stage, seed = t["size"], t["week"], t["arm"], t["stage"], t.get("seed")
    t0 = time.time()
    r, barm = swapped(size, week, arm)
    rows = []
    if stage == "split":
        th = np.sort(r.link_id.unique())
        rng = np.random.default_rng(C.stable_seed("split", week, seed))
        h1 = set(rng.permutation(th)[: len(th) // 2])
        halves = {0: r[r.link_id.isin(h1)].reset_index(drop=True), 1: r[~r.link_id.isin(h1)].reset_index(drop=True)}
    else:
        halves = {None: r}
    for half, rr in halves.items():
        row, _, _ = RR.signed_row(rr, week, barm, 20, 10, 0)
        rows.append({"size": size, "week": week, "arm": arm, "b_arm": barm, "stage": stage, "seed": seed, "half": half, **row})
    df = pd.DataFrame(rows)
    df["seconds"] = time.time() - t0
    df["peak_rss_gb"] = psutil.Process().memory_info().rss / 1e9
    df["tag"] = TAG
    atomic_parquet(df, score_path(size, arm, stage, week, seed))
    return t, time.time() - t0
