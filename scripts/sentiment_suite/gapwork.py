"""Per-week cross-side gap worker (importable so spawn workers can unpickle it). Uses the GT2 v4 engine unchanged:
scripts/gt2_v4/v4lib.py engine() + unit_arrays() (100 label permutations, 200 user-bootstrap draws, halves, gap, abs_gap).

job = {"model", "week", "tag" in full/odd/even, "inp" (gap-input parquet), "out" (json), "measures" [names]}
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT / "scripts" / "gt2_v4"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def gap_task(job: dict) -> dict:
    import numpy as np
    import pandas as pd
    import v4lib as L
    L.belownormal()
    t0 = time.time()
    out = Path(job["out"])
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    cols = ["comment_id", "source", "target", "s_side", "t_side", "par"] + list(job["measures"])
    df = pd.read_parquet(job["inp"], columns=cols, filters=[("week", "==", job["week"])])
    if job["tag"] in ("odd", "even"):
        df = df[df["par"] == (1 if job["tag"] == "odd" else 0)].reset_index(drop=True)
    res = {"week": job["week"], "tag": job["tag"], "model": job["model"], "n_labelled": int(len(df))}
    if len(df):
        u_src, u_tgt, side_u = L.unit_arrays(df)
        res["n_labelled_users"] = int(len(side_u))
        res["n_users_L"] = int((side_u == 0).sum())
        res["n_repliers"] = int(len(np.unique(u_src)))
        V = {m: df[m].to_numpy().astype(float) for m in job["measures"]}
        res["measures"] = L.engine(u_src, u_tgt, side_u, V, f"sentiment_suite:{job['model']}:{job['week']}")
    res["seconds"] = round(time.time() - t0, 1)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, default=float), encoding="utf-8")
    os.replace(tmp, out)
    return res
