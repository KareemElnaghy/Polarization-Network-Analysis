"""Identity check: the wrapper with B's own labels (arm llm_cont / llm_bin / vader3) must reproduce RQ III point outputs exactly."""
import sys, time, os
sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd, sb
from pathlib import Path
wk = sys.argv[1] if len(sys.argv) > 1 else "2016-03-07"
for arm in ("llm_cont", "vader3", "vader_soft"):
    t = {"size": "5pct", "week": wk, "arm": arm, "stage": "point", "seed": None}
    p = sb.score_path(**{k: t[k] for k in ("size", "arm", "stage", "week")})
    p = p.with_name("SELFTEST_" + p.name)
    t0 = time.time()
    import importlib
    sb_score = sb.score_path
    sb.score_path = lambda *a, **k: p
    sb.score_task(t)
    sb.score_path = sb_score
    mine = pd.read_parquet(p).iloc[0]
    ref = f"D:/analysis_v3/rq3_5pct/weekly/week={wk}/point__{arm}.parquet"
    if os.path.exists(ref):
        r = pd.read_parquet(ref).iloc[0]
        print(arm, "mine P_B", mine.P_B, "rq3", r.P_B, "F", mine.F_obs, r.F_obs, "equal", abs(mine.P_B - r.P_B) < 1e-12, f"{time.time()-t0:.0f}s")
    else:
        print(arm, "P_B", mine.P_B, "neg_share", mine.neg_share, f"{time.time()-t0:.0f}s")
    os.remove(p)
