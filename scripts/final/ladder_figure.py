"""P2.4 figure (SPEC_ANALYSES A8.7): the density ladder.
x = mean degree of B's giant component (log), y = Spearman rho with 95% block-bootstrap CI; lines A, B, C1; two panels (GT#1, GT#2);
hollow markers = the 5% LLM-based points (Phase 1 anchor), computed here on the same week set.
Second figure (EXPLORATORY): the same ladder as partial rho given share_politics (venue composition).
Reads <dir>/levels.csv and <dir>/coverage_degree_camps.csv written by ladder_stats.py.
usage: python scripts/final/ladder_figure.py [--weeks all|odd]"""
import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from src.algorithms.eval import metrics as M

LABEL = "deviation: encoder failed G-ENC check 1 (D-E6a)"
COL = {"A": "#2a78d6", "B": "#eb6834", "C1": "#1baf7a"}  # categorical slots 1-3, fixed order
MK = {"A": "s", "B": "o", "C1": "^"}
NAME = {"A": "A, text score", "B": "B, signed network", "C1": "C1, weighted network"}
TRUTH = {"gt1_excess": "GT#1 (structural)", "gt2": "GT#2 (linguistic)"}
LLM = {"A": ("runs/llm/20261107T121812_pipeA_5pct_full/weekly_A.csv", None, "P_A"),
       "B": ("runs/llm/20261107T121822_pipeB_5pct_full/weekly_B.csv", "continuous_llm", "P_B"),
       "C1": ("runs/llm/20261111T125450_pipeC1_5pct_full/weekly_C.csv", None, "P_B")}

ap = argparse.ArgumentParser()
ap.add_argument("--weeks", default="all", choices=["all", "odd"])
ap.add_argument("--dir", default="results/llm/final/ladder")
a = ap.parse_args()
d = Path(a.dir) / ("odd_weeks" if a.weeks == "odd" else "")
lev = pd.read_csv(d / "levels.csv")
cov = pd.read_csv(d / "coverage_degree_camps.csv")
deg = cov[cov.pipeline == "B"].set_index("density").mean_degree_giant
GT = pd.read_csv("results/ground_truth/ground_truth_weekly.csv").set_index("week_start")
GT.index = GT.index.astype(str)
weeks = sorted(GT.index)
if a.weeks == "odd":
    weeks = [w for w in weeks if pd.Timestamp(w).isocalendar()[1] % 2 == 1]
GT = GT.loc[weeks]
SP = pd.read_csv("results/gt1_drivers/drivers_weekly.csv").set_index("week_start").share_politics
SP.index = SP.index.astype(str)
SP = SP.reindex(weeks)

# LLM 5% anchor points on the same weeks
bdf = pd.read_csv(LLM["B"][0])
bdf = bdf[(bdf.sign_source == "continuous_llm") & bdf.week.astype(str).isin(weeks)]
x_llm = float((2 * bdf.n_pairs_giant / bdf.n_nodes_giant).mean())
anc = []
for p, (f, src, col) in LLM.items():
    L = pd.read_csv(f)
    if src:
        L = L[L.sign_source == src]
    s = L.assign(week=L.week.astype(str)).set_index("week")[col].reindex(weeks)
    for t in TRUTH:
        m = s.notna() & GT[t].notna() & SP.notna()
        _, lo, hi, _ = M.block_boot(lambda x, y: M.rho(pd.Series(x), pd.Series(y)), [s[m].to_numpy(), GT[t][m].to_numpy()], boot=2000)
        _, plo, phi, _ = M.block_boot(lambda x, y, z: M.partial(pd.Series(x), pd.Series(y), pd.Series(z)),
                                      [s[m].to_numpy(), GT[t][m].to_numpy(), SP[m].to_numpy()], boot=2000)
        anc.append({"pipeline": p, "truth": t, "rho": M.rho(s[m], GT[t][m]), "ci_lo": lo, "ci_hi": hi,
                    "partial_rho_given_share_politics": M.partial(s[m], GT[t][m], SP[m]), "partial_ci_lo": plo, "partial_ci_hi": phi, "x": x_llm})
anc = pd.DataFrame(anc)
anc.to_csv(d / "llm_anchor_points.csv", index=False)

OFF = {"A": 0.97, "B": 1.0, "C1": 1.03}  # small multiplicative x-dodge so CIs do not overlap


def draw(kind, fname, ylabel, title):
    y, lo, hi = ("rho", "ci_lo", "ci_hi") if kind == "rho" else ("partial_rho_given_share_politics", "partial_ci_lo", "partial_ci_hi")
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.3), sharey=True)
    for ax, t in zip(axs, TRUTH):
        ax.axhline(0, color="#52514e", lw=0.8, zorder=0)
        for p in COL:
            g = lev[(lev.pipeline == p) & (lev.truth == t)].sort_values("density")
            g = g[g.density.isin(deg.index)]
            x = deg.reindex(g.density).to_numpy() * OFF[p]
            ax.errorbar(x, g[y], yerr=[g[y] - g[lo], g[hi] - g[y]], color=COL[p], marker=MK[p], ms=7, lw=2, capsize=0, elinewidth=1.2,
                        label=NAME[p] + " (encoder)", mec="#fcfcfb", mew=1)
            r = anc[(anc.pipeline == p) & (anc.truth == t)].iloc[0]
            ax.errorbar([r.x * OFF[p] * 1.11], [r[y]], yerr=[[r[y] - r[lo]], [r[hi] - r[y]]], color=COL[p], marker=MK[p], ms=8, mfc="none",
                        lw=0, elinewidth=1, capsize=0, ls="none", label=f"{p}, LLM 5% (anchor)", mew=1.5)
        ax.set_xscale("log")
        ticks = deg.to_numpy()
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{v:.1f}\n{dd:.0%}" for dd, v in deg.items()], fontsize=9)
        ax.minorticks_off()
        ax.set_xlim(ticks.min() * 0.88, ticks.max() * 1.25)
        ax.set_title(TRUTH[t], fontsize=11, color="#0b0b0b")
        ax.set_xlabel("mean degree of B's giant component (log)  /  sampling density", fontsize=9, color="#52514e")
        ax.grid(axis="y", color="#e6e5e0", lw=0.6)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(colors="#52514e")
    axs[0].set_ylabel(ylabel, fontsize=10)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8.5, frameon=False, bbox_to_anchor=(0.5, -0.02))
    wk = "27 odd ISO weeks (A8.5 fallback)" if a.weeks == "odd" else f"{len(weeks)} weeks"
    fig.suptitle(f"{title}  ({wk})", fontsize=12, x=0.01, ha="left")
    fig.text(0.01, 0.915, LABEL + ". Bars: 95% CI, 4-week block bootstrap. Hollow: LLM labels, 5% tier (Phase 1).", fontsize=8, ha="left", color="#52514e")
    fig.tight_layout(rect=(0, 0.13, 1, 0.9))
    fig.patch.set_facecolor("#fcfcfb")
    for ext in ("png", "pdf"):
        fig.savefig(d / f"{fname}.{ext}", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    print("wrote", d / f"{fname}.png")


draw("rho", "fig_ladder", "Spearman rho with ground truth", "Does the signed network track polarization as it gets denser?")
draw("partial", "fig_ladder_partial_share_politics", "partial rho | r/politics share", "Same ladder, venue composition held fixed (exploratory)")
