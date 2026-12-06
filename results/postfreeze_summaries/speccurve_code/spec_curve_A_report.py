"""Summary table + figures from specs_all.csv (Pipeline A spec curve). POST-FREEZE, EXPLORATORY. usage: spec_curve_A_report.py [dir]"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\SNA_final\speccurve\A")
R = pd.read_csv(D / "specs_all.csv")
TAG = "post-freeze, exploratory"
rows = []
for size in ("5pct", "20pct"):
    for tg in ("all", "T0", "T1", "T2", "T3"):
        d = R[(R["size"] == size) & ((R.target == tg) | (tg == "all"))]
        b = d[d.baseline]
        rows.append({"size": size, "target": tg, "n_specs": len(d), "share_CI_excludes_0": d.ci_excludes_0.mean(), "share_CI_above_0": (d.ci_lo > 0).mean(),
                     "median_rho": d.rho.median(), "min_rho": d.rho.min(), "max_rho": d.rho.max(), "baseline_rho (reference only)": b.rho.mean() if tg != "all" else np.nan})
Sm = pd.DataFrame(rows); Sm["status"] = TAG; Sm.to_csv(D / "summary.csv", index=False)
with open(D / "summary.md", "w") as f:
    f.write(f"# Pipeline A specification curve ({TAG})\n\n32 specifications x 4 targets per size. Every specification is reported; no headline is taken from the best one. "
            "Baseline = all first levels (reproduces the existing P_A series). Rules: RULES.md, RULES_A_impl.md.\n\n")
    X = Sm.drop(columns="status"); f.write("| " + " | ".join(X.columns) + " |\n|" + "---|" * len(X.columns) + "\n")
    for _, r in X.iterrows(): f.write("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in r) + " |\n")
    f.write("\n")
# per-factor effect (median rho over specs, by level), descriptive
fl = []
for size in ("5pct", "20pct"):
    for tg in ("T0", "T1", "T2", "T3"):
        d = R[(R["size"] == size) & (R.target == tg)]
        for fa in ("F1", "F3", "F4", "F5", "F6"):
            m = d.groupby(fa).rho.median(); fl.append({"size": size, "target": tg, "factor": fa, "median_rho_level0": m[0], "median_rho_level1": m[1]})
pd.DataFrame(fl).to_csv(D / "factor_levels.csv", index=False)

NAMES = ["F1 confidence weights", "F3 users equal", "F4 shrinkage k=2", "F5 trim top 1% threads", "F6 plain edge mean"]
BLUE, GREY = "#2a6fb0", "#6b7280"
for size in ("5pct", "20pct"):
    fig, axs = plt.subplots(2, 4, figsize=(16, 6.8), gridspec_kw={"height_ratios": [3, 1.5]}, sharex=False)
    for j, tg in enumerate(("T0", "T1", "T2", "T3")):
        d = R[(R["size"] == size) & (R.target == tg)].sort_values("rho").reset_index(drop=True)
        ax, ab = axs[0, j], axs[1, j]; x = np.arange(len(d))
        ax.fill_between(x, d.ci_lo, d.ci_hi, color=BLUE, alpha=0.18, lw=0); ax.plot(x, d.rho, color=BLUE, lw=1.6, marker="o", ms=3.5)
        bi = d.index[d.baseline]
        ax.plot(bi, d.rho[bi], "o", ms=8, mfc="none", mec="#111", mew=1.4, label="baseline (all first levels)")
        ax.axhline(0, color=GREY, lw=0.8, ls="--")
        ax.set_title(f"{tg}: {d.ci_excludes_0.mean()*100:.0f}% of CIs exclude 0, median rho {d.rho.median():+.2f}", fontsize=10, loc="left")
        ax.set_xlim(-0.8, len(d) - 0.2); ax.set_xticks([]); ax.spines[["top", "right"]].set_visible(False)
        if j == 0: ax.set_ylabel("Spearman rho (levels), 95% block-bootstrap CI"); ax.legend(frameon=False, fontsize=8, loc="upper left")
        for k, fa in enumerate(("F1", "F3", "F4", "F5", "F6")):
            on = d[fa].to_numpy() == 1
            ab.scatter(x[on], np.full(on.sum(), k), s=14, color=BLUE); ab.scatter(x[~on], np.full((~on).sum(), k), s=14, color="#d1d5db")
        ab.set_yticks(range(5)); ab.set_yticklabels(NAMES if j == 0 else [""] * 5, fontsize=8); ab.invert_yaxis(); ab.set_xlim(-0.8, len(d) - 0.2); ab.set_xticks([])
        ab.set_xlabel("specifications sorted by rho (dark = level 1 on)", fontsize=8); ab.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"Pipeline A {size.replace('pct', '%')}: specification curve over aggregation choices ({TAG}; every specification shown, no selection)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(D / f"speccurve_A_{size}.png", dpi=150); plt.close(fig)
print(Sm.to_string())
