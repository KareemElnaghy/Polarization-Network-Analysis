"""Spec curve evaluation. usage: eval_curve.py C_5pct|C_20pct|B_5pct|B_20pct  -> res/out_<name>/ (csv, summary, figure, gate). POST-FREEZE, EXPLORATORY."""
import sys; sys.path.insert(0, "/home/group01/sna_final/speccurve/code")
from sc_lib import *
import glob
from rq3 import stats as S
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
name = sys.argv[1]; kind, size = name.split("_"); SC = "S1" if kind == "C" else "P_B"
OUT = RES / f"out_{name}"; OUT.mkdir(exist_ok=True)
T = targets().set_index("week"); WK = list(T.index)
TG = {"T0": ("base", "T0"), "T1": ("base", "T1"), "T2": ("T2", "T2"), "T3": ("T3", "T3")}
TNAME = {"T0": "T0 raw vote GT", "T1": "T1 residual", "T2": "T2 fixed panel", "T3": "T3 post-stratified"}
SP = specs(); SPD = {s["id"]: s for s in SP}


def collect():
    if kind == "C":
        fs = glob.glob(str(RES / f"C_{size}/*.csv")); d = pd.concat([pd.read_csv(f, dtype={"week": str}) for f in fs], ignore_index=True) if fs else pd.DataFrame()
        return d.rename(columns={"S1": "score"})
    rows = []
    for f in glob.glob(str(RES / f"B_{size}/*/*/*.json")):
        rows.append(json.load(open(f)))
    d = pd.DataFrame(rows)
    return d.rename(columns={"P_B": "score"}) if len(d) else d


def series(d, spec, inp):
    x = d[(d.spec == spec) & (d.input == inp)].drop_duplicates("week").set_index("week").score.reindex(WK)
    return x.to_numpy(float)


d = collect(); print(name, "rows", len(d), "specs", d.spec.nunique() if len(d) else 0)
rows, notrun = [], []
allspecs = [s["id"] for s in SP] + ([x for x in ("BASE_R5_r3", "BASE_R5_r10") if kind == "B"])
for sid in allspecs:
    for t, (inp, col) in TG.items():
        if sid.startswith("BASE_R5") and inp != "base": continue
        x = series(d, sid, inp) if len(d) else np.full(len(WK), np.nan); y = T[col].to_numpy(float)
        if np.isnan(x).any():
            notrun.append({"spec": sid, "target": t, "weeks_done": int((~np.isnan(x)).sum())}); continue
        ok = ~np.isnan(y)
        p, lo, hi = S.block_boot(S.rho, [x[ok], y[ok]], 5000, 4, 0)
        sp = SPD.get(sid, {"f1": 0, "f2": 0, "f3": 0, "f4": 0, "f5": 0})
        rows.append({"spec": sid, "target": t, "rho": p, "lo": lo, "hi": hi, "ci_excludes_0": bool(lo > 0 or hi < 0), "n_weeks": int(ok.sum()),
                     "F1_level2": sp["f1"], "F2_hard": sp["f2"], "F3_activity": sp["f3"], "F4_shrink": sp["f4"], "F5_trim": sp["f5"]})
R = pd.DataFrame(rows); R["tag"] = "post-freeze, exploratory" + ("; B reliability < .5" if kind == "B" else "")
if len(R):
    R.to_csv(OUT / f"speccurve_{name}_full.csv", index=False)
    Rm = R[R.spec.isin([s["id"] for s in SP])]
    def summ(g): return pd.Series({"n_specs": len(g), "share_ci_excl_0": g.ci_excludes_0.mean(), "median_rho": g.rho.median(), "min_rho": g.rho.min(), "max_rho": g.rho.max()})
    tab = pd.concat([summ(Rm).to_frame("all targets").T] + [summ(g).to_frame(TNAME[t]).T for t, g in Rm.groupby("target")])
    tab["tag"] = R.tag.iloc[0]; tab.to_csv(OUT / f"speccurve_{name}_summary.csv"); print(tab.round(3).to_string())
    if kind == "B": print(R[R.spec.str.startswith("BASE_R5") | R.spec.eq("F2s_F3e_F4n_F5n_F11")].round(3).to_string(index=False))
    fig, ax = plt.subplots(2, 4, figsize=(20, 7.5), gridspec_kw={"height_ratios": [3, 1.6]}, sharex="col")
    fac = ["F1_level2", "F2_hard", "F3_activity", "F4_shrink", "F5_trim"]
    for j, t in enumerate(TG):
        g = Rm[Rm.target == t].sort_values("rho").reset_index(drop=True)
        a = ax[0, j]; a.axhline(0, color="#888", lw=.8)
        if len(g):
            a.fill_between(g.index, g.lo, g.hi, color="#9ecae1", alpha=.7, lw=0); a.plot(g.index, g.rho, color="#08519c", lw=1.5, marker="o", ms=3)
            for i, f in enumerate(fac):
                ax[1, j].scatter(g.index[g[f] == 1], np.full((g[f] == 1).sum(), i), s=14, color="#08519c")
        a.set_title(f"{TNAME[t]}: share CI excl. 0 = {g.ci_excludes_0.mean():.2f}, median rho {g.rho.median():.2f} (n={len(g)})" if len(g) else TNAME[t], fontsize=9)
        ax[1, j].set_yticks(range(5)); ax[1, j].set_yticklabels(fac if j == 0 else [], fontsize=8); ax[1, j].invert_yaxis(); ax[1, j].set_xlabel("specification (sorted by rho)")
        if j == 0: a.set_ylabel("Spearman rho vs target (95% block CI)")
    fig.suptitle(f"Specification curve {kind} {size}: " + ("S1, signed variant, side maps not refit" if kind == "C" else "P_B (R=5, 3 restarts; baseline R=20)") +
                 ". POST-FREEZE, EXPLORATORY" + ("; B reliability < .5. " if kind == "B" else ". ") + "Dot = level 2 / hard / activity / shrink / trim ON. No headline from the best spec.", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / f"speccurve_{name}.png", dpi=130); plt.close(fig)
pd.DataFrame(notrun).to_csv(OUT / f"not_run_{name}.csv", index=False)
print("incomplete/not run spec-targets:", len(notrun))
