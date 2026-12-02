"""Plots: one PNG per series (51 full weeks, tier-1/2 weeks marked) + late_june.png (z-scores)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, OUT, log, resources_ok, PRIORITY  # noqa: E402

import json
import traceback
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

log(f"priority: {PRIORITY}")
INK, INK2, SURF = "#0b0b0b", "#52514e", "#fcfcfb"
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
T1C, T2C = "#e34948", "#6250d6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "figure.facecolor": SURF, "axes.facecolor": SURF,
                     "axes.spines.top": False, "axes.spines.right": False})
PARTIAL = {"2015-12-28", "2016-12-26"}
info = json.loads((OUT / "fix_info.json").read_text())

v3 = pd.read_csv(ROOT / "results/gt2_v3/weekly.csv",
                 usecols=["week_start"] + [f"{m}_{k}" for m in ("dict", "contro", "vote") for k in ("excess", "overall")])
cal = v3[~v3["week_start"].isin(PARTIAL)].set_index("week_start")
LABELS = {}
if info.get("gt1_used"):
    gt = pd.read_csv(ROOT / info["gt1_used"], usecols=["week_start", "gt1_excess", "gt2"]).set_index("week_start")
    cal = cal.join(gt.rename(columns={"gt2": "gt2_old"}))
    LABELS.update(gt1_excess="GT1: gt1_excess", gt2_old="old GT2: transfer-phrase gt2")
for m in ("dict", "contro", "vote"):
    LABELS[f"{m}_excess"] = f"GT2 v3: {m}_excess"
for m in ("dict", "contro", "vote"):
    LABELS[f"{m}_overall"] = f"context: {m}_overall (label-free)"
cal.index = pd.to_datetime(cal.index)

ev = pd.read_csv(ROOT / "data/external/events/events_2016.csv")
ev["week_start"] = pd.to_datetime(ev["week_start"])
T1 = sorted(set(ev.loc[ev.tier == 1, "week_start"]))
T2 = sorted(set(ev.loc[ev.tier == 2, "week_start"]) - set(T1))

for name, lab in LABELS.items():
    try:
        if not resources_ok(f"plot {name}"):
            continue
        fig, ax = plt.subplots(figsize=(10, 3.8))
        for w in T2:
            ax.axvline(w, color=T2C, lw=1, ls="--", alpha=0.7)
        for w in T1:
            ax.axvline(w, color=T1C, lw=1.5, alpha=0.8)
        ax.plot(cal.index, cal[name], color=PAL[0], lw=2, marker="o", ms=3)
        ax.plot([], [], color=PAL[0], lw=2, label=lab)
        ax.plot([], [], color=T1C, lw=1.5, label=f"tier-1 event week (n={len(T1)})")
        ax.plot([], [], color=T2C, lw=1, ls="--", label=f"tier-2 event week, no tier-1 (n={len(T2)})")
        ax.set_xlabel("week (Monday), 51 full weeks of 2016")
        ax.set_ylabel(name)
        ax.set_title(lab, color=INK, loc="left")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.grid(axis="y", color="#e6e5e1", lw=0.6)
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
        fig.tight_layout()
        fig.savefig(OUT / f"series_{name}.png", dpi=140)
        plt.close(fig)
    except Exception:
        log(f"plot {name} ERROR\n{traceback.format_exc()}")

# ---------------- late June ----------------
try:
    if resources_ok("late_june"):
        z = (cal - cal.mean()) / cal.std(ddof=1)  # z over the 51 full weeks
        lo, hi = pd.Timestamp("2016-05-23"), pd.Timestamp("2016-07-25")
        zw = z.loc[lo:hi]
        win = ev[(ev.week_start >= lo) & (ev.week_start <= hi)]
        main = [s for s in LABELS if not s.endswith("_overall")]
        ctx = [s for s in LABELS if s.endswith("_overall")]
        fig, axes = plt.subplots(3, 1, figsize=(11, 9.5), sharex=True,
                                 gridspec_kw={"height_ratios": [1, 3, 2]})
        top = axes[0]; top.axis("off")
        for ax_, cols, title in ((axes[1], main, "Ground-truth series (z-score over 51 weeks)"),
                                 (axes[2], ctx, "Context: label-free overall series (z-score over 51 weeks)")):
            for w, g in win.groupby("week_start"):
                tmin = g.tier.min()
                ax_.axvline(w, color={1: T1C, 2: T2C}.get(tmin, "#a3a29c"), lw=1.3 if tmin == 1 else 1,
                            ls="-" if tmin == 1 else "--", alpha=0.8)
            ax_.axhline(0, color="#c9c8c2", lw=0.8)
            for i, c in enumerate(cols):
                k = list(LABELS).index(c)
                ax_.plot(zw.index, zw[c], color=PAL[k % 8], lw=2, marker="o", ms=4, label=LABELS[c])
            ax_.axvspan(pd.Timestamp("2016-06-24"), pd.Timestamp("2016-06-30"), color="#eda100", alpha=0.12)
            ax_.set_ylabel("z-score")
            ax_.set_title(title, loc="left", color=INK)
            ax_.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
            ax_.grid(axis="y", color="#e6e5e1", lw=0.6)
        # event labels, one block per week, in the top panel
        top.set_xlim(axes[1].get_xlim())
        for w, g in win.groupby("week_start"):
            shown = g[g.tier <= 2] if (g.tier <= 2).any() else g
            txt = "\n".join(textwrap.shorten(f"T{t}: {n}", 34) for t, n in zip(shown.tier, shown.name))
            if len(shown) < len(g):
                txt += f"\n(+{len(g) - len(shown)} tier-3)"
            top.text(mdates.date2num(w), 0.0, txt, rotation=90, fontsize=6.5, va="bottom", ha="center",
                     color=INK2, transform=top.get_xaxis_transform())
        axes[2].xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        axes[2].set_xticks(zw.index)
        axes[2].set_xlabel("week (Monday)  |  shaded: week of 2016-06-27  |  solid red = tier-1 week, purple dashed = "
                           "tier-2, grey dashed = tier-3 only")
        fig.tight_layout()
        fig.savefig(OUT / "late_june.png", dpi=140)
        plt.close(fig)
except Exception:
    log(f"late_june ERROR\n{traceback.format_exc()}")
log("plots done")
