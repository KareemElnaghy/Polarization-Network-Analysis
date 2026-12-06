"""Spec curve C/B: inputs for the 4080 (hashed user ids, no names). POST-FREEZE, EXPLORATORY. Reads GT tables only, no pipeline score.
Writes D:/SNA_final/speccurve/inputs_CB/: targets_all.csv (T0..T3), panel26.parquet, panel13.parquet (uid), side_<week>.parquet (uid, side of GT-labelled authors),
labcounts.csv (labelled authors per side per week), pi.json."""
import sys, json, hashlib
sys.path.insert(0, r"D:\SNA_final\speccurve\code")
import numpy as np, pandas as pd
import targets as T
from pathlib import Path
OUT = Path(r"D:\SNA_final\speccurve\inputs_CB"); F = T.F
uid = lambda s: int(hashlib.sha1(str(s).encode()).hexdigest()[:15], 16)
tw = pd.read_csv(r"D:\SNA_final\speccurve\targets_weekly.csv", dtype={"week": str}).set_index("week").reindex(F)
G = T.E.gt().reindex(F); y = G.gt2_vote_polarization.to_numpy(float)
ctl = pd.read_csv(T.E.sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str}); ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(F)
rk = lambda v: pd.Series(v).rank().to_numpy()
X = np.c_[np.ones(len(F)), rk(ctl.left_share.to_numpy(float)), rk(np.log(ctl.n_replies.to_numpy(float)))]
t1 = rk(y) - X @ np.linalg.lstsq(X, rk(y), rcond=None)[0]
W = {w: T.load(w) for w in F}
act = pd.Series(0, dtype=int)
for w, d in W.items():
    u = pd.unique(np.r_[d.source.to_numpy(), d.target.to_numpy()]); act = act.add(pd.Series(1, index=u), fill_value=0)
act = act.astype(int)
for lvl in (26, 13):
    pd.DataFrame({"uid": [uid(u) for u in act.index[act >= lvl]]}).to_parquet(OUT / f"panel{lvl}.parquet", index=False)
    print("panel", lvl, int((act >= lvl).sum()))
tot = pd.concat([d.s_side for d in W.values()]).value_counts(); pi = [float(tot[0] / tot.sum()), float(tot[1] / tot.sum())]
json.dump({"pi_side0": pi[0], "pi_side1": pi[1]}, open(OUT / "pi.json", "w"))
rows = []
for w, d in W.items():
    s = d[["source", "s_side"]].drop_duplicates("source"); s = s[np.isfinite(s.s_side)]
    pd.DataFrame({"uid": [uid(u) for u in s.source], "side": s.s_side.astype(int).to_numpy()}).to_parquet(OUT / f"side_{w}.parquet", index=False)
    c = s.s_side.value_counts(); rows.append({"week": w, "n_side0": int(c.get(0, 0)), "n_side1": int(c.get(1, 0))})
L = pd.DataFrame(rows).set_index("week"); L.to_csv(OUT / "labcounts.csv")
t3ok = (L.n_side0 >= 30) & (L.n_side1 >= 30)
R = pd.DataFrame({"week": F, "T0": y, "T1": t1, "T2": tw.T2_panel.to_numpy(), "T3": np.where(t3ok.reindex(F).to_numpy(), tw.T3_poststrat.to_numpy(), np.nan), "T3_eligible": t3ok.reindex(F).to_numpy()})
R.to_csv(OUT / "targets_all.csv", index=False)
print(R.describe().round(5).to_string()); print("pi", pi, "T3 weeks without value", int((~t3ok).sum()), "T0 pkg vs recomputed ok")
