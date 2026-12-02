"""Slide figures for all research questions, from the latest result files. Output: D:/analysis_v3/final_figures/.
usage: python scripts/figures/final_figures.py   (re-runnable; values typed here are marked SOURCE: docs/rq_writeup.md)"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

A3 = Path("D:/analysis_v3")
R = A3 / "rq124_5pct/results"
OUT = A3 / "final_figures"
OUT.mkdir(exist_ok=True)
A_C, B_C, C_C, INK, MUTE, GRID = "#eb6834", "#2a78d6", "#1baf7a", "#1f1f1e", "#898781", "#e6e5e0"
B_LIGHT = "#9cc2ee"
plt.rcParams.update({"font.size": 12, "axes.edgecolor": MUTE, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK,
                     "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 13,
                     "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 200})


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(name)


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def bars(ax, labels, values, colors, fmt="{:.2f}", ref=None, ref_label=None):
    x = range(len(values))
    ax.bar(x, values, color=colors, width=0.62)
    for i, v in enumerate(values):
        ax.annotate(fmt.format(v), (i, v), xytext=(0, 3 if v >= 0 else -3), textcoords="offset points", ha="center",
                    va="bottom" if v >= 0 else "top", fontsize=11)
    ax.set_xticks(list(x), labels)
    ax.axhline(0, color=MUTE, lw=0.8)
    if ref is not None:
        ax.axhline(ref, color=INK, lw=1, ls="--")
        ax.set_xlim(-0.5, len(values) + 0.35)
        ax.annotate(ref_label, (1.0, ref), xycoords=("axes fraction", "data"), ha="right", va="bottom", fontsize=10)
    grid(ax)


def weeks(df, col="week"):
    d = df.copy()
    d[col] = pd.to_datetime(d[col])
    return d.set_index(col).sort_index()


def lines(series, title, name):
    fig, axes = plt.subplots(len(series), 1, figsize=(11, 2.2 * len(series)), sharex=True)
    for ax, (label, s, color) in zip(axes, series):
        ax.plot(s.index, s.values, color=color, lw=2)
        ax.set_title(label)
        grid(ax)
    fig.suptitle(title, x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout()
    save(fig, name)


gt = weeks(pd.read_csv("D:/SNA_gt/final/ground_truth_final_weekly.csv"), "week_start")
gt = gt[~gt.partial.astype(bool)]
A5 = weeks(pd.read_csv(A3 / "rq5/inputs/A_final_af90107326d8.csv")).P_A.reindex(gt.index)
Pw = weeks(pd.read_csv(A3 / "rq5/inputs/paper_Pw_weekly.csv")).reindex(gt.index)

# RQ I
lines([("Ground truth: cross-side vote polarization", gt.gt2_vote_polarization, INK),
       ("A: text scoring, 5%", A5, A_C),
       ("B: network, paper score, 20%", Pw.P_w_20pct, B_C)],
      "RQ I: weekly series, 2016", "rq1_weekly_series.png")

fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2))
bars(a, ["A\n5%", "B\n5%", "B\n20%"], [0.50, -0.02, 0.40], [A_C, B_LIGHT, B_C])  # SOURCE: docs/rq_writeup.md RQ I
a.set_title("Correlation with ground truth")
bars(b, ["A\n5%", "B\n5%", "B\n20%"], [0.87, 0.16, 0.39], [A_C, B_LIGHT, B_C], ref=0.5, ref_label="reliability bar 0.5")
b.set_title("Split-half reliability")
b.set_ylim(0, 1)
fig.tight_layout()
save(fig, "rq1_correlation_reliability.png")

# RQ II
fig, a = plt.subplots(figsize=(8, 4.2))
bars(a, ["Shuffled-signs score\n(ours)", "Paper score\nsame search", "Paper score\nbetter search"], [0.18, 0.35, 0.39],
     [B_LIGHT, B_C, B_C], ref=0.5, ref_label="reliability bar 0.5")  # SOURCE: rq_writeup RQ II
a.set_ylim(0, 0.6)
a.set_title("RQ II: how the score is built changes reliability (20%)")
save(fig, "rq2_score_construction.png")

full = {"02-01": ([0.628, 0.629, 0.631, 0.631, 0.635], MUTE), "02-08": ([0.608, 0.621, 0.631, 0.630, 0.633], C_C),
        "11-07": ([0.629, 0.632, 0.636, 0.642, 0.643], B_C)}  # SOURCE: rq_writeup RQ I full weeks
fig, a = plt.subplots(figsize=(8, 4.2))
x = ["5%", "20%", "50%", "75%", "100%"]
for wk, (v, c) in full.items():
    pts = [(i, y) for i, y in enumerate(v) if y is not None]
    a.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", ms=8, lw=2, color=c, label=f"week {wk}")
a.set_xticks(range(5), x)
a.set_xlabel("share of the week's threads")
a.set_title("RQ II: paper network score by amount of data")
a.legend()
grid(a)
save(fig, "rq2_data_amount.png")

# RQ III
d = pd.read_csv(R / "compare_5v20/mixed/rq3_5v20_Pw_PB.csv")
d = d[(d["gt"] == "gt2_vote_polarization") & (d["mode"] == "levels")]
fig, a = plt.subplots(figsize=(9, 3.8))
rows = [(t, s, lab, c) for t in ("5%", "20%") for s, lab, c in (("P_w", "paper score", B_C), ("P_B", "our score", MUTE))]
labels = []
for i, (tier, score, lab, color) in enumerate(rows):
    r = d[(d.tier == tier) & (d.score == score)]
    labels.append(f"{tier}, {lab}")
    if len(r):
        r = r.iloc[0]
        a.errorbar(r.delta, i, xerr=[[r.delta - r.ci_lo], [r.ci_hi - r.delta]], fmt="o", ms=8, color=color, capsize=4, lw=2)
        a.annotate(f"{r.delta:+.2f}", (r.delta, i), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=11)
a.set_yticks(range(len(rows)), labels)
a.set_ylim(len(rows) - 0.5, -0.8)
a.axvline(0, color=INK, lw=1)
a.set_xlabel("LLM signs minus sentiment signs (correlation with ground truth, 95% CI)")
a.set_title("RQ III: do better edge signs help?")
grid(a, "x")
save(fig, "rq3_sign_quality.png")

# RQ IV
fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
for ax, tier, vals in zip(axes, ("network at 5%", "network at 20%"), ([1.01, 1.11, 1.06], [1.01, 1.14, 1.05])):  # SOURCE: rq_writeup RQ IV
    bars(ax, ["A\n(text)", "B\n(network)", "A + B"], vals, [A_C, B_C, C_C], ref=1.0, ref_label="no change")
    ax.set_title(tier)
    ax.set_ylim(0, 1.35)
axes[0].set_ylabel("forecast error (1.00 = no change)")
fig.suptitle("RQ IV: one-week-ahead forecasts (lower is better)", x=0.01, ha="left", fontsize=14, fontweight="bold")
fig.tight_layout()
save(fig, "rq4_forecast_error.png")

# RQ V
o = pd.read_csv(A3 / "rq5/results/ols_concurrent.csv")
o = o[o.target == "d_gt2_vote_polarization"].head(4)
names = {"d_left_share": "Democratic share (change)", "newcomer_share": "Newcomers", "bridging_share": "Cross-side repliers",
         "tier1_event_week": "Major event week", "tier1": "Major event week"}
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 3.8), gridspec_kw={"width_ratios": [1.2, 1]})
for i, r in enumerate(o.itertuples()):
    a.errorbar(r.beta_std, i, xerr=[[r.beta_std - r.ci_lo], [r.ci_hi - r.beta_std]], fmt="o", ms=8, color=INK, capsize=4, lw=2)
a.set_yticks(range(len(o)), [names.get(x, x) for x in o.driver])
a.invert_yaxis()
a.axvline(0, color=MUTE, lw=1)
a.set_title("What moves with the ground truth")
a.set_xlabel("standardised effect, 95% CI")
grid(a, "x")
bars(b, ["A\n5%", "B paper\n20%", "Ground\ntruth"], [-0.89, -0.54, -0.61], [A_C, B_C, INK])  # SOURCE: rq_writeup RQ V
b.set_ylim(-1.1, 0)
b.set_title("Correlation with Democratic share")
fig.tight_layout()
save(fig, "rq5_drivers_and_mix.png")

# RQ6
c = weeks(pd.read_csv(R / "rq6/eval/rq6_weekly_5pct.csv")).reindex(gt.index)
fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4), gridspec_kw={"width_ratios": [2.4, 1]})
a.plot(c.index, c.P_A, color=A_C, lw=2, label="A: text only")
a.plot(c.index, c.C_struct, color=C_C, lw=2, label="A across the network's camps")
a.set_title("RQ6: weekly scores, 5%")
a.legend()
grid(a)
bars(b, ["A", "A weighted by\nagreement", "A across\ncamps"], [0.50, 0.48, 0.48], [A_C, MUTE, C_C])  # SOURCE: rq_writeup RQ6
b.set_ylim(0, 0.7)
b.set_title("Correlation with ground truth")
b.tick_params(axis="x", labelsize=10)
fig.tight_layout()
save(fig, "rq6_network_informed_A.png")

# Ground truths with major-event weeks, in the sign the pipelines are scored against (higher = more polarized)
ev = gt.tier1_event_week.astype(bool)
fig, axes = plt.subplots(2, 1, figsize=(11, 5.6), sharex=True)
for ax, col, title in zip(axes, ("gt2_vote_polarization", "gt1_excess"),
                          ("Vote polarization (higher = stronger cross-side penalty)", "Thread segregation (higher = sides more separated)")):
    ax.plot(gt.index, gt[col], color=INK, lw=2)
    ax.plot(gt.index[ev], gt[col][ev], "o", ms=8, color="#e34948", label="major event week")
    ax.set_title(title)
    grid(ax)
m_ev, m_other = gt.gt2_vote_polarization[ev].mean(), gt.gt2_vote_polarization[~ev].mean()
axes[0].legend(loc="lower right")
fig.suptitle(f"Ground truths, 2016: vote polarization is lower in event weeks ({m_ev:.1e} vs {m_other:.1e})", x=0.01, ha="left",
             fontsize=14, fontweight="bold")
fig.tight_layout()
save(fig, "gt_vote_events.png")

