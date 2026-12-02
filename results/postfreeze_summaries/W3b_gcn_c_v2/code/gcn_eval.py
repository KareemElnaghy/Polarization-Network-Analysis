"""Pipeline C v2 evaluation inputs (rq124 .venv): weekly scores of the chosen config and split-half reliability by thread. POST-FREEZE, EXPLORATORY.
usage: gcn_eval.py 5pct|20pct     Reads no ground truth; the correlations are done on Windows by gt_layout/code/score_layout.py.
Split-half: rq124.common.split_halves (same thread draw as B), seeds 0-4, Spearman across weeks, mean over seeds, Spearman-Brown.
The completed side map is NOT refit per half, so reliability is overstated. S2 has no split-half."""
import hashlib, json, os, sys
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS"):
    os.environ[k] = "2"
sys.path.insert(0, os.path.expanduser("~/analysis_v3/repo"))
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sp, yaml
from scipy.sparse.csgraph import connected_components
from rq124 import common as K
from rq3 import stats as S
from src.algorithms.pipeline_a import chowdhury as CH

size = sys.argv[1]
ROOT = Path(os.path.expanduser("~/sna_final/gcn_c_v2")); OUT = ROOT / f"out/{size}"
cfg = yaml.safe_load(open(ROOT / f"configs/gcn_v2_{size}.yaml"))
ch = json.loads((OUT / "chosen.json").read_text()); c = ch["config"]; m = ch["mlp_best"]; tid = ch["train_id"]
TAB = {s + str(int(a)) + str(int(g)): v[0] for (s, a, g), v in CH.TABLE.items()}
assert TAB == json.loads((ROOT / "cache/chowdhury_table.json").read_text()), "table differs from chowdhury.TABLE"


def cell(variant, h, L, d, wt, lt):
    return f"{variant}__h{h}_l{L}_d{d}_na" if variant == "C_mlp" else f"{variant}__h{h}_l{L}_d{d}_{wt}" + ("_lt" if lt == "on" else "")


base = (c["hidden"], c["layers"], c["dropout"]); sig = (c["weight"], c["label_trick"])
CELLS = {"signed": cell("C_signed", *base, *sig), "nograph": cell("C_mlp", *base, "na", "na"),
         "nograph_ownbest": cell("C_mlp", m["hidden"], m["layers"], m["dropout"], "na", "na")}
CELLS |= {v[2:]: cell(v, *base, *sig) for v in cfg["at_chosen_variants"]}


def pair_graph(g, n):
    P = pd.DataFrame({"a": np.minimum(g.ns, g.nt), "b": np.maximum(g.ns, g.nt), "w": g.w}).groupby(["a", "b"]).w.mean().reset_index()
    _, comp = connected_components(sp.coo_matrix((np.ones(len(P)), (P.a, P.b)), shape=(n, n)), directed=False)
    big = np.bincount(comp[P.a.to_numpy()]).argmax()
    return P[comp[P.a.to_numpy()] == big]


def scores(E, mp, PW, g, Q, key):
    """S1, S1b, S3 for a side map mp on replies E (same formulas as gcn_train.run_task)"""
    out = {}
    pu, pv = mp[PW.a.to_numpy()], mp[PW.b.to_numpy()]; x = pu * (1 - pv) + pv * (1 - pu); w = PW.w.to_numpy()
    out["S1"] = float(1 - (x * np.maximum(w, 0) + (1 - x) * np.maximum(-w, 0)).sum() / np.abs(w).sum())
    ps, pt = mp[g.ns.to_numpy()], mp[g.nt.to_numpy()]; x = ps * (1 - pt) + pt * (1 - ps)
    w = g.w.to_numpy(); d = np.maximum(-w, 0); a = np.abs(w)
    out["S1b"] = float((x * d).sum() / (x * a).sum() - ((1 - x) * d).sum() / ((1 - x) * a).sum()) if (x * a).sum() > 0 and ((1 - x) * a).sum() > 0 else np.nan
    ps, pt = mp[Q.ns.to_numpy()], mp[Q.nt.to_numpy()]; po = ps * (1 - pt) + pt * (1 - ps)
    so = np.array([TAB["opposite" + k_] for k_ in key]); ss = np.array([TAB["same" + k_] for k_ in key])
    out["S3"] = float(pd.Series(po * so + (1 - po) * ss).groupby(Q.link_id.to_numpy()).mean().mean())
    return out


def prepared(E, n):
    g = E[E.ns != E.nt]; ok = E.aff.notna() & E.agr.notna(); Q = E[ok]
    key = (Q.aff.astype(int).astype(str) + Q.agr.astype(int).astype(str)).to_numpy()
    return pair_graph(g, n), g, Q, key


weeks = sorted(p.stem for p in (ROOT / f"cache/{size}").glob("*.done"))
point, halves, worst = [], [], 0.0
for w in weeks:
    E = pd.read_parquet(ROOT / f"cache/{size}/edges_{w}.parquet")
    n = len(pd.read_parquet(ROOT / f"cache/{size}/nodes_{w}.parquet", columns=["uid"]))
    files = {k: OUT / tid / v / f"{w}.npz" for k, v in CELLS.items()}
    if not all(f.exists() for f in files.values()):
        print("week skipped (cells missing)", w); continue
    Z = {k: np.load(f) for k, f in files.items()}
    maps = {k: (z["full"].astype(float), z["pred"].astype(float)) for k, z in Z.items()}
    full_prep = prepared(E, n)
    for k, z in Z.items():
        info = json.loads(str(z["info"]))
        point.append({"week": w, "variant": k, **{s: info[s] for s in ("S1", "S1_pred", "S1b", "S1b_pred", "S2", "S3", "S3_pred")}})
        again = scores(E, maps[k][0], *full_prep)
        worst = max(worst, max(abs(again[s] - info[s]) for s in again if not np.isnan(info[s])))
    universe = np.sort(E.link_id.unique())
    for seed in range(5):
        hs = K.split_halves(universe, w, seed)
        for half, th in enumerate(hs):
            Eh = E[E.link_id.isin(set(th))].reset_index(drop=True); pr = prepared(Eh, n)
            for k in CELLS:
                for tag, mp in (("", maps[k][0]), ("_pred", maps[k][1])):
                    r = scores(Eh, mp, *pr)
                    halves += [{"week": w, "variant": k, "score": s + tag, "seed": seed, "half": half, "value": v} for s, v in r.items()]
    print(w, flush=True)
# stored values come from float64 maps, the files hold float32 maps
assert worst < 1e-4, f"recomputed scores differ from stored ones: {worst}"
P = pd.DataFrame(point); H = pd.DataFrame(halves)
P.assign(tag="post-freeze").to_csv(OUT / f"weekly_scores_{size}.csv", index=False)
rows = []
for (v, s), d in H.groupby(["variant", "score"]):
    r = []
    for seed, x in d.groupby("seed"):
        t = x.pivot(index="week", columns="half", values="value").dropna()
        r.append(S.rho(t[0].values, t[1].values))
    rows.append({"variant": v, "score": s, "mean_r_half": float(np.mean(r)), "reliability_SB": float(S.spearman_brown(np.mean(r))), "seeds": len(r), "weeks": d.week.nunique()})
pd.DataFrame(rows).assign(tag="post-freeze; side map not refit per half").to_csv(OUT / f"reliability_{size}.csv", index=False)
print("done", len(weeks), "weeks; max recompute difference", worst)
print(pd.DataFrame(rows).round(3).to_string(index=False))
