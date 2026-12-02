"""W3 stage 3 (rq124 .venv): P_C from the GCN side probabilities and the standard evaluation (reuses pipeline_c.py / evaluate.py code).
POST-FREEZE, EXPLORATORY, NOT PART OF THE FROZEN RESULTS. usage: python s3_score.py --tag primary"""
import os, sys, json, time, argparse
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS"):
    os.environ[k] = "2"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, os.path.expanduser("~/analysis_v3/repo"))
from pathlib import Path
import numpy as np, pandas as pd
from rq124 import common as K, gtpkg, partial_controls as PC, stats2 as T
from rq124.evaluate import delta_block, rq4_one
from rq3 import stats as S
from src.algorithms.pipeline_a import chowdhury as CH

ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="primary"); ap.add_argument("--light", action="store_true"); a = ap.parse_args()
ROOT = Path(os.path.expanduser("~/sna_final/gcn_c")); OUT = ROOT / "out" / a.tag
SHA12 = "e298552ea126"; GTD = K.WORK / "inputs/gt_final" / SHA12
NB, BLOCK = 5000, 4
TAGLINE = "post-freeze, exploratory, not part of the frozen results"
meta = json.loads((GTD / "gt_meta.json").read_text())
tag = {"status": TAGLINE, "gt_sha256": meta["csv_sha256"], "design": a.tag}
HB = ROOT / f"out/heartbeat_score_{a.tag}.json"


def hb(**kw):
    json.dump({"updated": time.strftime("%F %T"), **kw}, open(str(HB) + ".tmp", "w")); os.replace(str(HB) + ".tmp", HB)


N = pd.read_parquet(ROOT / "cache/nodes_5pct.parquet"); E = pd.read_parquet(ROOT / "cache/edges_5pct.parquet")
F = K.weeks_full()
TAB = {k: v[0] for k, v in CH.TABLE.items()}
aff = E.affect.map({True: True, False: False}); agr = E.agree.map({True: True, False: False})
ok = aff.notna() & agr.notna()
Ei = E[ok].copy(); Ei["aff"] = aff[ok].astype(bool); Ei["agr"] = agr[ok].astype(bool)
s_opp = np.array([TAB[("opposite", a_, g_)] for a_, g_ in zip(Ei.aff, Ei.agr)], float)
s_same = np.array([TAB[("same", a_, g_)] for a_, g_ in zip(Ei.aff, Ei.agr)], float)


def weekly(df, sc):
    d = pd.DataFrame({"week": df.week.values, "link_id": df.link_id.values, "s": sc})
    d = d[~np.isnan(d.s)]
    conv = d.groupby(["week", "link_id"]).s.mean().reset_index()
    return conv.groupby("week").s.mean()


# identity: A's own hard sides reproduce chowdhury P_A
pr = lambda st: st.map({"republican": 1.0, "democratic": 0.0})
ps_h, pt_h = pr(Ei.stance_r).to_numpy(), pr(Ei.stance_p).to_numpy()
popp_h = ps_h * (1 - pt_h) + (1 - ps_h) * pt_h
sc_h = popp_h * s_opp + (1 - popp_h) * s_same
ref = CH.weekly(E.assign(week=E.week.astype(str), category="na")).set_index("week").P_A
mine = weekly(Ei, sc_h)
idd = float((mine - ref.reindex(mine.index)).abs().max())
assert idd < 1e-9, f"identity failed {idd}"
print("identity ok", idd)
hb(state="running", stage="series", identity=idd)

A = pd.read_csv(K.WORK / "weekly/A_final_af90107326d8.csv", dtype={"week": str}).set_index("week").P_A.reindex(F)
B = K.rq3_point("llm_cont").set_index("week").P_B.reindex(F)
variants = [v for v in ["C_signed", "C_mlp", "C_unsigned", "C_shuffled", "C_vader"] if (OUT / f"pred_{v}.parquet").exists()]
series, edge_sc, cover = {}, {}, {}
for v in variants:
    p = pd.read_parquet(OUT / f"pred_{v}.parquet").p_rep.to_numpy()
    ps, pt = p[Ei.ns.to_numpy()], p[Ei.nt.to_numpy()]
    po = ps * (1 - pt) + (1 - ps) * pt
    sc = po * s_opp + (1 - po) * s_same
    edge_sc[v] = sc; series[v] = weekly(Ei, sc).reindex(F)
    hs, ht = (ps > .5).astype(float), (pt > .5).astype(float)
    ph = hs * (1 - ht) + (1 - hs) * ht
    edge_sc[v + "_hard"] = ph * s_opp + (1 - ph) * s_same; series[v + "_hard"] = weekly(Ei, edge_sc[v + "_hard"]).reindex(F)
cover = {"edges": int(len(E)), "scored_by_A_P_A": int(E.score.notna().sum()), "scored_by_P_C (affect and agreement known)": int(len(Ei))}
# extra: centroid distance and signed cross-side score
g = E[E.ns != E.nt]
for v in ("C_signed", "C_mlp"):
    if v not in variants: continue
    p = pd.read_parquet(OUT / f"pred_{v}.parquet").p_rep.to_numpy(); side = (p > .5)
    cross = side[g.ns.to_numpy()] != side[g.nt.to_numpy()]
    w = g.w_soft.to_numpy(); m = np.abs(w)
    d = pd.DataFrame({"week": g.week.values, "cross": cross, "neg": np.where(w < 0, m, 0.0), "m": m})
    def share(x):
        return x.neg.sum() / x.m.sum() if x.m.sum() > 0 else np.nan
    cs = d[d.cross].groupby("week").apply(share) - d[~d.cross].groupby("week").apply(share)
    series[f"X_crosssign_{v}"] = cs.reindex(F)
    if (OUT / f"emb_{v}.npy").exists():
        H = np.load(OUT / f"emb_{v}.npy").astype(np.float32); rows = {}
        for wk in F:
            idx = np.where(N.week.values == wk)[0]; sd_ = side[idx]; h = H[idx]
            if sd_.sum() < 5 or (~sd_).sum() < 5: rows[wk] = np.nan; continue
            muR, muD = h[sd_].mean(0), h[~sd_].mean(0)
            within = np.concatenate([h[sd_] - muR, h[~sd_] - muD]); rows[wk] = float(np.linalg.norm(muR - muD) / np.sqrt((within ** 2).mean() * h.shape[1]))
        series[f"X_centroid_{v}"] = pd.Series(rows).reindex(F)
wk_df = pd.DataFrame({"P_A": A, "P_B[llm_cont]": B, **series})
wk_df.assign(**tag).to_csv(OUT / "c_weekly.csv")
if a.light:  # design-sweep cell: levels rho with the primary GT, delta vs P_A with circular-shift p, no bootstrap
    gtp = gtpkg.load(str(GTD)); prim = gtp["primary"]
    G = pd.read_csv(GTD / "gt_table.csv", dtype={"week": str}).set_index("week").reindex(F)
    y = G[prim].to_numpy(float); out = {"tag": a.tag, "primary_gt": prim, "status": TAGLINE, "n_scored_edges": int(len(Ei))}
    for k in variants:
        x = wk_df[k].to_numpy(float)
        out[k] = {"rho_levels": S.rho(x, y), "p_circ": S.circ_shift_p_rho(x, y), "rho_P_A": S.rho(A.to_numpy(float), y)}
    (OUT / "light.json").write_text(json.dumps(out, indent=1, default=float)); hb(state="done-light"); sys.exit(0)
hb(state="running", stage="split-half")

# split-half reliability by thread (as pipeline_c)
R = pd.read_parquet(K.ex(K.cfg()["paths"]["replies"])).drop_duplicates("comment_id"); R["week"] = R.week.astype(str)
rl = {w: gg.link_id.unique() for w, gg in R.groupby("week")}
per = []
for seed in range(5):
    lab = {}
    for w in F:
        h1, h2 = K.split_halves(np.sort(rl.get(w, np.array([], dtype=object))), w, seed)
        lab.update({(w, t): 0 for t in h1}); lab.update({(w, t): 1 for t in h2})
    half = np.array([lab.get(k, -1) for k in zip(Ei.week, Ei.link_id)])
    for k in variants:
        h0 = weekly(Ei[half == 0], edge_sc[k][half == 0]).reindex(F); h1 = weekly(Ei[half == 1], edge_sc[k][half == 1]).reindex(F)
        per.append({"score": k, "seed": seed, "r_half": S.rho(h0.values, h1.values)})
per = pd.DataFrame(per)
rel = per.groupby("score").r_half.agg(["mean", "min", "max"]).reset_index(); rel["reliability_SB"] = rel["mean"].map(S.spearman_brown)
rel["flag"] = np.where(rel.reliability_SB < 0.5, "UNRELIABLE", "")
rel.assign(**tag).to_csv(OUT / "c_reliability.csv", index=False); per.assign(**tag).to_csv(OUT / "c_split_per_seed.csv", index=False)
hb(state="running", stage="scoring")

gtp = gtpkg.load(str(GTD)); roles = gtp["roles"]; prim = gtp["primary"]
G = pd.read_csv(GTD / "gt_table.csv", dtype={"week": str}).set_index("week").reindex(F)
fam = {k: v.get("family", "") for k, v in meta["series"].items()}
second = [k for k in roles if roles[k].startswith("secondary")] + [k for k in roles if roles[k].startswith("primary") and k != prim and fam.get(k) != "vote"]
order = [prim] + [k for k in second if k != prim] + [k for k in roles if k != prim and k not in second]
ctl = pd.read_csv(GTD / "package/regression_control.csv", dtype={"week_start": str}); ctl["week"] = ctl.week_start.str[:10]; ctl = ctl.set_index("week").reindex(F)
Z = np.c_[ctl.left_share.to_numpy(float), np.log(ctl.n_replies.to_numpy(float))]
rows = []
for gname in order:
    y = G[gname].to_numpy(float)
    for sn in wk_df.columns:
        xv = wk_df[sn].to_numpy(float)
        pt, lo, hi = T.boot_ci(lambda u, v: S.rho(u, v), [xv, y], NB, BLOCK, 0)
        dx, dy = np.diff(xv), np.diff(y)
        pd_, lod, hid = T.boot_ci(lambda u, v: S.rho(u, v), [dx, dy], NB, BLOCK, 0)
        plo, phi = PC.boot(xv, y, Z)
        rows.append({"gt": gname, "role": roles[gname], "score": sn, "n": len(F), "rho_levels": S.rho(xv, y), "ci_lo": lo, "ci_hi": hi,
                     "p_circ_two_sided": S.circ_shift_p_rho(xv, y) if hasattr(S, "circ_shift_p_rho") else np.nan,
                     "rho_diff": S.rho(dx, dy), "ci_lo_diff": lod, "ci_hi_diff": hid, "rho_ctrl_left_vol": PC.pspear(xv, y, Z), "ci_lo_ctrl": plo, "ci_hi_ctrl": phi})
    hb(state="running", stage="scoring", gt_done=gname)
pd.DataFrame(rows).assign(**tag).to_csv(OUT / "c_gt_correlations.csv", index=False)

r1 = []
for gname in order:
    for k in variants:
        for mode in ("levels", "diff"):
            for other, x in (("P_A", A), ("P_B[llm_cont]", B)):
                d = delta_block(wk_df[k], x, G[gname], mode)
                r1.append({"gt": gname, "role": roles[gname], "C": k, "vs": other, "mode": mode, "rho_C": d["rho_B"], "rho_other": d["rho_A"],
                           "delta_C_minus_other": d["delta"], "ci_lo": d["ci_lo"], "ci_hi": d["ci_hi"], "p_circ_two_sided": d["p_circ_two_sided"]})
pd.DataFrame(r1).assign(**tag).to_csv(OUT / "c_rq1.csv", index=False)
hb(state="running", stage="rq2_rq4")
# RQ II H2a analogue and RQ IV
import statsmodels.api as sm
from scipy.stats import norm
cv = pd.read_csv(K.WORK / f"results/final_gt_{SHA12}/rq2_covariates.csv", dtype={"week": str}); cv = cv.set_index(cv.columns[0]).reindex(F)
h2 = []; rG, rA = T.rank_norm(G[prim]), T.rank_norm(A)
for k in variants:
    gap = np.abs(np.asarray(T.rank_norm(wk_df[k]), float) - np.asarray(rG, float)) - np.abs(np.asarray(rA, float) - np.asarray(rG, float))
    m = sm.OLS(pd.Series(gap, index=F), sm.add_constant(cv[["discordance", "cycles_per_node", "log_n_edges", "gt_level"]]), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    h2.append({"C": k, "beta_discordance": m.params["discordance"], "z": m.tvalues["discordance"], "p_one_sided": float(norm.cdf(m.tvalues["discordance"])), "n": int(m.nobs)})
pd.DataFrame(h2).assign(**tag).to_csv(OUT / "c_rq2_h2a.csv", index=False)
r4 = []
for k in variants:
    try:
        dsg, f, met, err = rq4_one(G[prim], A, wk_df[k])
        for m1, m2 in (("combined", "a_only"), ("b_only", "persistence"), ("combined", "persistence"), ("a_only", "persistence")):
            st, p, n = T.dm_hln(err[m1], err[m2], alternative="less")
            r4.append({"C": k, "model": {"b_only": "C_only", "combined": "A+C"}.get(m1, m1), "vs": m2, "dm_hln": st, "p_one_sided": p, "n_forecasts": n,
                       "mae_model": float(err[m1].abs().mean()), "mae_vs": float(err[m2].abs().mean())})
    except Exception as ex:
        r4.append({"C": k, "model": "error", "vs": str(ex)[:100]})
pd.DataFrame(r4).assign(**tag).to_csv(OUT / "c_rq4.csv", index=False)

# decision rule (pre-registered)
d = delta_block(wk_df["C_signed"], A, G[prim], "levels") if "C_signed" in variants else None
dec = None
if d: dec = {"rho_C_signed": d["rho_B"], "rho_P_A": d["rho_A"], "delta": d["delta"], "ci": [d["ci_lo"], d["ci_hi"]], "p_circ_two_sided": d["p_circ_two_sided"],
             "C_signed_better_than_A": bool(d["delta"] > 0 and d["p_circ_two_sided"] < 0.05)}
(OUT / "summary.json").write_text(json.dumps({"status": TAGLINE, "gt_sha256": meta["csv_sha256"], "primary_gt": prim, "identity_max_diff": idd, "coverage": cover,
                                              "reliability": rel.to_dict("records"), "decision_rule": dec, "finished": time.strftime("%F %T")}, indent=1, default=float))
hb(state="done")
print("done")
