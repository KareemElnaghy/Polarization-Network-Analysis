"""Vote ground-truth fairness audit (rules: D:\\SNA_final\\gt_fairness\\RULES.md). POST-FREEZE, EXPLORATORY. Numbers only; the verdict is written
by hand from them. Uses weekly_scores_all.csv from the ground-truth layout."""
import ctypes
import os
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_v] = "1"
import numpy as np
import pandas as pd

ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "results/sentiment_B_e298552ea126/code"))
import eval_sb as E  # noqa: E402

S, S2, sb = E.S, E.S2, E.sb
OUT = Path(r"D:\SNA_final\gt_fairness"); F = sb.weeks_full(); NB, BLOCK = 5000, 4
G = E.gt().reindex(F); y = G.gt2_vote_polarization.to_numpy(float)
ctl = pd.read_csv(sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str})
ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(F)
left, vol = ctl.left_share.to_numpy(float), np.log(ctl.n_replies.to_numpy(float))
rk = lambda v: pd.Series(v).rank().to_numpy()
X = np.c_[np.ones(len(F)), rk(left), rk(vol)]
res = rk(y) - X @ np.linalg.lstsq(X, rk(y), rcond=None)[0]


def ci(a, b):
    m = ~np.isnan(a) & ~np.isnan(b)
    return S.block_boot(lambda u, v: S.rho(u, v), [a[m], b[m]], NB, BLOCK, 0) if m.sum() >= 8 else (np.nan,) * 3


# 2 composition
comp = []
for nm, z in (("left share", left), ("log reply volume", vol)):
    for mode, a, b in (("levels", y, z), ("first differences", np.diff(y), np.diff(z))):
        r, lo, hi = ci(a, b); comp.append({"gt_vs": nm, "mode": mode, "rho": r, "lo": lo, "hi": hi})
comp.append({"gt_vs": "R2 of rank(GT) on rank(left), rank(volume)", "mode": "levels", "rho": 1 - res.var() / rk(y).var()})
pd.DataFrame(comp).to_csv(OUT / "c2_composition.csv", index=False)
W = pd.read_csv(ROOT / "results/postfreeze_summaries/gt_layout/weekly_scores_all.csv", dtype={"week": str}).set_index("week").reindex(F).drop(columns="tag")
a = W["A 5%"].to_numpy(float)
rows = []
for name in W.columns:
    x = W[name].to_numpy(float)
    for target, t in (("raw", y), ("residual", res)):
        m = ~np.isnan(x)
        r, lo, hi = ci(x, t); rec = {"score": name, "target": target, "weeks": int(m.sum()), "rho": r, "lo": lo, "hi": hi,
                                      "rho_with_left_share": S.rho(x[m], left[m]), "rho_with_log_volume": S.rho(x[m], vol[m])}
        if name != "A 5%":
            d, l_, h_ = S.block_boot(lambda p, q, z: S.rho(p, z) - S.rho(q, z), [a[m], x[m], t[m]], NB, BLOCK, 0)
            rec |= {"A_minus_score": d, "d_lo": l_, "d_hi": h_, "p_circ": S2.circ_p_delta_two_sided(a[m], x[m], t[m])[0]}
        rows.append(rec)
pd.DataFrame(rows).to_csv(OUT / "c2_scores_raw_vs_residual.csv", index=False)

# 3 structure descriptors (W4)
ds = pd.read_csv(ROOT / "results/postfreeze_summaries/W4_rq2_structure/descriptors.csv", dtype={"week": str})
cols = {"neg_share_across_sides": "cross-side disagreement share", "side_homophily": "side homophily", "neg_share_within_side": "discordant-ally share (negative share of within-side replies)",
        "density": "density", "clustering_global": "global clustering"}
rows = []
for size, d in ds.groupby("size"):
    d = d.set_index("week").reindex(F)
    for c, label in cols.items():
        x = d[c].to_numpy(float)
        for target, t in (("raw", y), ("residual", res)):
            for mode in ("levels", "first differences"):
                u, v = (x, t) if mode == "levels" else (np.diff(x), np.diff(t))
                m = ~np.isnan(u) & ~np.isnan(v)
                if m.sum() < 20:
                    continue
                r, lo, hi = ci(u, v)
                rows.append({"size": size, "descriptor": label, "target": target, "mode": mode, "n": int(m.sum()), "rho": r, "lo": lo, "hi": hi, "p_circ": S2.circ_p_rho_two_sided(u[m], v[m])})
st = pd.DataFrame(rows)
p = st.p_circ.apply(lambda z: z[0] if isinstance(z, tuple) else z).astype(float)
st["p_circ"] = p
o = np.argsort(p.to_numpy()); q = np.empty(len(p)); q[o] = np.minimum.accumulate((p.to_numpy()[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
st["bh_q"] = np.minimum(q, 1)
st.to_csv(OUT / "c3_structure.csv", index=False)

# 4 mechanism: the two parts of the gap
REP = {"The_Donald", "Republican", "Conservative", "HillaryForPrison", "trump"}
DEM = {"hillaryclinton", "SandersForPresident", "democrats", "Liberal", "BernieSanders"}
act = pd.read_parquet(ROOT / "data/processed/user_profiles/user_subreddit_activity.parquet", columns=["author", "subreddit", "n_comments"])
act = act[act.subreddit.isin(REP | DEM)]
n = act.assign(side=np.where(act.subreddit.isin(REP), "r", "d")).groupby(["author", "side"]).n_comments.sum().unstack(fill_value=0)
silver = pd.Series(np.nan, index=n.index.astype(str))
silver[((n.r >= 5) & (n.d == 0)).to_numpy()] = 1.0; silver[((n.d >= 5) & (n.r == 0)).to_numpy()] = 0.0
silver = silver.dropna()
rows = []
for w in F:
    d = pd.read_parquet(rf"D:\SNA_gt\tmp\gt2_v4\compact\full\{w}.parquet", columns=["source", "target", "s_side", "t_side", "vote"])
    for sides in ("ground-truth labels", "silver sides"):
        if sides == "silver sides":
            s, t = d.source.map(silver), d.target.map(silver)
        else:
            s, t = d.s_side.astype(float), d.t_side.astype(float)
        ok = s.notna() & t.notna() & np.isfinite(d.vote)
        m = d.vote[ok].groupby([s[ok].astype(int), t[ok].astype(int)]).mean()
        cross, within = (m[(0, 1)] + m[(1, 0)]) / 2, (m[(0, 0)] + m[(1, 1)]) / 2
        cr = ((s[ok].astype(int) != t[ok].astype(int))).mean()
        rows.append({"week": w, "sides": sides, "n_replies": int(ok.sum()), "cross_reply_share": float(cr), "cross_mean_vote": float(cross), "within_mean_vote": float(within), "gap": float(cross - within)})
mech = pd.DataFrame(rows); mech.to_csv(OUT / "c4_weekly_parts.csv", index=False)
chk = float(np.nanmax(np.abs(mech[mech.sides == "ground-truth labels"].set_index("week").gap.reindex(F).to_numpy() - G.gt2_vote_excess_real.to_numpy(float)))) if "gt2_vote_excess_real" in G else np.nan
rows = []
for sides, d in mech.groupby("sides"):
    d = d.set_index("week").reindex(F)
    gap, cr, wi = d.gap.to_numpy(), d.cross_mean_vote.to_numpy(), d.within_mean_vote.to_numpy()
    v = np.var(gap)
    rec = {"sides": sides, "max_abs_diff_gap_vs_package": chk if sides == "ground-truth labels" else np.nan,
           "var_share_cross": float(np.cov(gap, cr, bias=True)[0, 1] / v), "var_share_minus_within": float(np.cov(gap, -wi, bias=True)[0, 1] / v),
           "rho_gap_with_primary": S.rho(-gap, y), "median_n_replies": float(d.n_replies.median())}
    for nm, part in (("cross", cr), ("within", wi)):
        for mode, u, t in (("levels", part, y), ("diff", np.diff(part), np.diff(y))):
            r, lo, hi = ci(u, t); rec |= {f"rho_{nm}_{mode}": r, f"rho_{nm}_{mode}_lo": lo, f"rho_{nm}_{mode}_hi": hi}
    rec["rho_cross_within"] = S.rho(cr, wi)
    rows.append(rec)
pd.DataFrame(rows).to_csv(OUT / "c4_mechanism.csv", index=False)

# 5 events, from the final table
ev = pd.read_csv(r"D:\SNA_gt\crossside\event_tests.csv")
ev = ev[(ev.family == "C0_gt2_v4") & ev.series.str.startswith("vote")]
ev[["series", "variant", "test", "effect_sd", "p_main", "bh_q"]].to_csv(OUT / "c5_events.csv", index=False)
pd.set_option("display.width", 220)
print(pd.DataFrame(comp).round(3).to_string(index=False))
print(pd.read_csv(OUT / "c2_scores_raw_vs_residual.csv").round(2).to_string(index=False))
print(st[st["mode"] == "levels"].round(3).to_string(index=False))
print(pd.read_csv(OUT / "c4_mechanism.csv").round(3).T.to_string())
