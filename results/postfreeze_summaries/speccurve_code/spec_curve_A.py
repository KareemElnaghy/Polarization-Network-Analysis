"""Specification curve, Pipeline A (5% and 20%). POST-FREEZE, EXPLORATORY. Rules: D:\\SNA_final\\speccurve\\RULES.md (+ 6 Dec amendment) and RULES_A_impl.md.
Input: per-edge tables built on the 4080 by a_extract.py (edges_<size>.parquet = scored A edges; sample_<size>.parquet = all sampled replies),
targets_weekly.csv (T0, T2, T3). 32 specs (F1 x F3 x F4 x F5 x F6, level 0 = baseline) x 4 targets x 2 sizes. Gate first: baseline must equal the existing series.
usage: spec_curve_A.py [outdir]"""
import sys, math, json, pickle, itertools, time
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import rankdata, spearmanr
import pyarrow.parquet as pq

ROOT = Path(r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis")
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\SNA_final\speccurve\A")
IN = Path(r"D:\SNA_final\speccurve\A"); SP = Path(r"D:\SNA_final\speccurve")
CP = Path(r"D:\SNA_gt\tmp\gt2_v4\compact\full")
K_SHRINK, TRIM, NB, BLOCK = 2, 0.01, 5000, 4
TAG = "post-freeze, exploratory"
sys.path.insert(0, r"D:\analysis_v3\repo")
from rq3 import stats as S3

T = pd.read_csv(SP / "targets_weekly.csv"); F = list(T.week)
pk = T.set_index("week")
# ---- targets
ctl = pd.read_csv(r"D:\sentiment_B_e298552ea126\ref\inputs\gt_final\e298552ea126\package\regression_control.csv", dtype={"week_start": str})
ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(F)
rk = lambda v: pd.Series(v).rank().to_numpy()
y0 = pk.T0_package.to_numpy(float)
Xc = np.c_[np.ones(len(F)), rk(ctl.left_share.to_numpy(float)), rk(np.log(ctl.n_replies.to_numpy(float)))]
y1 = rk(y0) - Xc @ np.linalg.lstsq(Xc, rk(y0), rcond=None)[0]
TARGET = {"T0": y0, "T1": y1, "T2": pk.T2_panel.to_numpy(float), "T3": pk.T3_poststrat.to_numpy(float)}
SETUP = {"T0": "base", "T1": "base", "T2": "T2", "T3": "T3"}

# ---- side map, panel, pi, trim sets (cached)
cache = IN / "prep.pkl"
if cache.exists():
    PREP = pickle.load(open(cache, "rb"))
else:
    lab = pd.read_parquet(ROOT / "data/processed/labels/venue=shared/set=main.parquet", columns=["author", "side"])
    side = dict(zip(lab.author, (lab.side == "rep").astype(int)))
    P = pickle.load(open(IN / "panel.pkl", "rb"))
    tot = pd.concat([pd.read_parquet(CP / f"{w}.parquet", columns=["s_side"]).s_side for w in F]).value_counts()
    pi = (tot[0] / tot.sum(), tot[1] / tot.sum())
    trim = {}
    for w in sorted(set(F) | {"2015-12-28", "2016-12-26"}):
        tu = pq.read_table(ROOT / f"data/processed/thread_user/week={w}/part.parquet", columns=["link_id", "author", "n_comments"]).to_pandas()
        size = tu.groupby("link_id").agg(users=("author", "nunique"), com=("n_comments", "sum")).reset_index()
        size = size.sort_values(["users", "com", "link_id"], ascending=[False, False, True])
        trim[w] = set(size.link_id.iloc[:math.ceil(TRIM * len(size))])
    PREP = {"side": side, "panel": P["p26"], "pi": pi, "trim": trim}
    pickle.dump(PREP, open(cache, "wb"))
SIDE, PANEL, PI, TRIMSET = PREP["side"], PREP["panel"], PREP["pi"], PREP["trim"]

# ---- bootstrap machinery (same draws as rq3.stats.block_boot, seed 0, block 4)
rng = np.random.default_rng(0); n = len(F)
IDX = np.stack([S3.block_idx(n, BLOCK, rng) for _ in range(NB)])


def rho(x, y):
    m = ~np.isnan(x) & ~np.isnan(y)
    return float(spearmanr(x[m], y[m])[0]) if m.sum() >= 5 and np.std(x[m]) > 0 and np.std(y[m]) > 0 else np.nan


def boot(x, y):
    """point rho on weeks with both values; CI by moving-block bootstrap over the 51-week calendar (NaN weeks removed after resampling, as block_boot)."""
    xb, yb = x[IDX], y[IDX]
    if np.isnan(xb).any() or np.isnan(yb).any():
        d = np.array([v for v in (rho(xb[i], yb[i]) for i in range(NB)) if not np.isnan(v)])
    else:
        rx, ry = rankdata(xb, axis=1), rankdata(yb, axis=1)
        rx -= rx.mean(1, keepdims=True); ry -= ry.mean(1, keepdims=True)
        den = np.sqrt((rx ** 2).sum(1) * (ry ** 2).sum(1)); ok = den > 0
        d = (rx * ry).sum(1)[ok] / den[ok]
    return rho(x, y), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), int(len(d))


# ---- series of one specification on one prepared edge set
def series(S, f1, f3, f4, f6):
    S = S.reset_index(drop=True)
    x = S.score.to_numpy(float); wk = S.week
    gu = S.groupby(["week", "source"]).score.transform("size").to_numpy(float)
    if f4:
        mu = S.groupby("week").score.transform("mean").to_numpy(float)
        x = mu + gu / (gu + K_SHRINK) * (x - mu)
    w = S.wT3.to_numpy(float).copy()
    if f1:
        c = S.conf.to_numpy(float); w = w * c / pd.Series(c).groupby(wk).transform("mean").to_numpy()
    if f3:
        w = w / gu
    d = pd.DataFrame({"week": wk, "link_id": S.link_id, "wx": w * x, "w": w})
    if f6:
        g = d.groupby("week"); return g.wx.sum() / g.w.sum()
    th = d.groupby(["week", "link_id"]).agg(wx=("wx", "sum"), w=("w", "sum")); th["m"] = th.wx / th.w
    return th.groupby("week").m.mean()


def prep_sets(S):
    """edge sets by (setup, F5)."""
    sets = {}
    S = S.assign(conf=S.conf_affect_r * S.conf_affect_p * S.conf_agr, wT3=1.0, sd=S.source.map(SIDE))
    for f5 in (0, 1):
        A = S if not f5 else S[~np.array([l in TRIMSET[w] for l, w in zip(S.link_id, S.week)])]
        sets[("base", f5)] = A
        sets[("T2", f5)] = A[A.source.isin(PANEL) & A.target.isin(PANEL)]
        L = A[A.sd.notna()].copy()
        sh = L.assign(d0=(L.sd == 0).astype(float)).groupby("week").d0.transform("mean")  # week share of side 0 (Dem) among labelled edges
        L["wT3"] = np.where(L.sd == 0, PI[0] / sh, PI[1] / (1 - sh))
        sets[("T3", f5)] = L
    return sets


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time(); specs = list(itertools.product((0, 1), repeat=5))  # f1,f3,f4,f5,f6
    rows, wrows, gate = [], [], []
    for size in ("5pct", "20pct"):
        S = pd.read_parquet(IN / f"edges_{size}.parquet"); S = S[S.week.isin(F)]
        ref = pd.read_csv(IN / ("A_final_af90107326d8.csv" if size == "5pct" else "A20_final_130fb36a4833.csv"), dtype={"week": str}).set_index("week").P_A.reindex(F)
        sets = prep_sets(S)
        # ---- GATE
        b = series(sets[("base", 0)], 0, 0, 0, 0).reindex(F)
        diff = float(np.nanmax(np.abs(b.to_numpy() - ref.to_numpy()))); same_w = bool((b.notna() == ref.notna()).all())
        g = {"size": size, "weeks": int(b.notna().sum()), "same_weeks": same_w, "max_abs_diff": diff}
        for t in ("T0", "T1"): g[f"rho_{t}_baseline"] = rho(b.to_numpy(), TARGET[t]); g[f"rho_{t}_existing"] = rho(ref.to_numpy(), TARGET[t])
        gate.append(g); print("GATE", g, flush=True)
        if not (diff < 1e-6 and same_w and g["rho_T0_baseline"] == g["rho_T0_existing"]):
            pd.DataFrame(gate).to_csv(OUT / "gate.csv", index=False); sys.exit("GATE FAILED: " + str(g))
        # ---- specs
        for f1, f3, f4, f5, f6 in specs:
            per = {}
            for st in ("base", "T2", "T3"):
                s_ = series(sets[(st, f5)], f1, f3, f4, f6).reindex(F); per[st] = s_
                wrows.append(pd.DataFrame({"size": size, "setup": st, "F1": f1, "F3": f3, "F4": f4, "F5": f5, "F6": f6, "week": F, "value": s_.to_numpy(),
                                           "n_edges": sets[(st, f5)].groupby("week").size().reindex(F).to_numpy()}))
            for t in ("T0", "T1", "T2", "T3"):
                x = per[SETUP[t]].to_numpy(float); r, lo, hi, nd = boot(x, TARGET[t])
                rows.append({"size": size, "target": t, "F1": f1, "F3": f3, "F4": f4, "F5": f5, "F6": f6, "baseline": (f1, f3, f4, f5, f6) == (0, 0, 0, 0, 0),
                             "n_weeks": int((~np.isnan(x) & ~np.isnan(TARGET[t])).sum()), "rho": r, "ci_lo": lo, "ci_hi": hi, "ci_excludes_0": bool(lo > 0 or hi < 0), "n_boot_valid": nd})
            print(size, (f1, f3, f4, f5, f6), round(time.time() - t0), flush=True)
    R = pd.DataFrame(rows); R["status"] = TAG
    pd.DataFrame(gate).to_csv(OUT / "gate.csv", index=False)
    R.to_csv(OUT / "specs_all.csv", index=False)
    pd.concat(wrows).to_csv(OUT / "weekly_series.csv", index=False)
    print("done", len(R), "rows", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
