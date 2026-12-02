"""PNG plots (matplotlib Agg, main .venv). Colours as in scripts/gt2_v4/run.py."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import OUT, log  # noqa: E402

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from stages import MODELS  # noqa: E402

C = {"blue": "#2a78d6", "orange": "#eb6834", "aqua": "#1baf7a", "yellow": "#eda100", "magenta": "#e87ba4",
     "gray": "#8a8f98", "ink": "#2b2f36"}
TITLE = {"vader": "VADER compound", "toxicity": "Detoxify toxicity (original-small)",
         "roberta": "RoBERTa sentiment (cardiffnlp twitter-roberta-base-sentiment-latest)"}
LEVELS = {"vader": [("vader_mean", "mean compound"), ("vader_neg", "share negative (<= -0.05)")],
          "toxicity": [("tox_mean", "mean toxicity"), ("tox_high", "share toxicity > 0.5")],
          "roberta": [("rob_signed", "mean signed score (pos - neg)"), ("rob_neg", "share most-likely negative")]}


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e6e7ea", lw=0.6)
    ax.tick_params(labelsize=7)


def _tier1(ax, idx, T1):
    for w in T1:
        if w in idx:
            i = idx.index(w)
            ax.axvspan(i - 0.5, i + 0.5, color=C["orange"], alpha=0.08, lw=0)


def _xt(ax, weeks):
    pos = [i for i, w in enumerate(weeks) if w.endswith(("-04", "-01", "-02", "-03", "-05", "-06", "-07")) and int(w[8:]) <= 7]
    ax.set_xticks(pos)
    ax.set_xticklabels([weeks[i][:7] for i in pos], rotation=0, fontsize=6)


def levels_plot(model, T1):
    fn = "weekly_levels_vader.csv" if model == "vader" else "weekly_levels_tox_roberta.csv"
    lv = pd.read_csv(OUT / fn)
    lv = lv[lv["split"] == "full"]
    weeks = sorted(lv["week_start"].unique())
    fig, axes = plt.subplots(len(LEVELS[model]), 1, figsize=(9, 2.6 * len(LEVELS[model])), sharex=True)
    for ax, (col, lab) in zip(axes, LEVELS[model]):
        for sub, colr in (("all", C["ink"]), ("politics", C["blue"]), ("PoliticalDiscussion", C["aqua"])):
            d = lv[lv["subreddit"] == sub].set_index("week_start").reindex(weeks)
            ax.plot(range(len(weeks)), d[col], color=colr, lw=2 if sub == "all" else 1.2, label=sub,
                    marker="o" if sub == "all" else None, ms=3)
        _tier1(ax, weeks, T1)
        ax.set_ylabel(lab, fontsize=8)
        _style(ax)
    axes[0].legend(fontsize=7, frameon=False, ncol=3, loc="upper left")
    _xt(axes[-1], weeks)
    axes[-1].set_xlabel("week (53 weeks incl. two partial end weeks); orange = tier-1 event weeks", fontsize=7)
    fig.suptitle(f"{TITLE[model]}: weekly levels, all replies of the 5% sample", fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    p = OUT / f"levels_{model}.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def gap_plot(model, T1):
    g = pd.read_csv(OUT / f"weekly_gap_{model}.csv")
    weeks = list(g["week_start"])
    x = np.arange(len(weeks))
    m, sign, pol = MODELS[model]["primary"]
    fig, axes = plt.subplots(3, 1, figsize=(9, 7.5), sharex=True)
    ax = axes[0]
    ax.fill_between(x, g["null_mean"] - 2 * g["null_sd"], g["null_mean"] + 2 * g["null_sd"], color=C["gray"], alpha=0.25,
                    lw=0, label="label-permutation null (mean ± 2 sd)")
    ax.fill_between(x, g["band_lo"], g["band_hi"], color=C["blue"], alpha=0.18, lw=0, label="user bootstrap 95% band")
    ax.plot(x, g["real"], color=C["blue"], lw=2, marker="o", ms=3, label="real gap")
    ax.axhline(0, color=C["ink"], lw=0.6)
    ax.set_ylabel(f"gap in {m}\n(cross-side minus same-side)", fontsize=8)
    ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper left")
    ax = axes[1]
    ax.plot(x, g[pol], color=C["orange"], lw=2, marker="o", ms=3)
    out = g["outside_null"].astype(bool)
    ax.scatter(x[out], g.loc[out, pol], s=28, facecolor="none", edgecolor=C["ink"], lw=1, label="outside null (|excess| > 2 sd)", zorder=3)
    ax.axhline(0, color=C["ink"], lw=0.6)
    ax.set_ylabel(f"{pol}\n({'+' if sign > 0 else '-'}excess; higher = more polarized)", fontsize=8)
    ax.legend(fontsize=7, frameon=False, loc="upper left")
    ax = axes[2]
    ax.plot(x, g["half_L_excess"], color=C["blue"], lw=1.5, label="half_L excess (L→R minus L→L)")
    ax.plot(x, g["half_R_excess"], color=C["magenta"], lw=1.5, label="half_R excess (R→L minus R→R)")
    ax.plot(x, g["abs_gap_excess"], color=C["ink"], lw=1.2, ls="--", label="absolute version excess")
    ax.axhline(0, color=C["ink"], lw=0.6)
    ax.set_ylabel("halves (excess)", fontsize=8)
    ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper left")
    for ax in axes:
        _tier1(ax, weeks, T1)
        _style(ax)
    _xt(axes[-1], weeks)
    axes[-1].set_xlabel("week; orange = tier-1 event weeks; 5% sample, so nulls and bands are wide", fontsize=7)
    fig.suptitle(f"{TITLE[model]}: cross-side gap, labelled replies (both ends dem/rep)", fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    p = OUT / f"gap_{model}.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def overlay_plot(S, refs, names, fname, title, T1):
    """Small multiples: each sentiment series (z) against one reference (z) per panel."""
    rr = [r for r in ("gt2_vote_polarization", "gt2_dict_abs_excess", "gt2_contro_abs_excess", "gt1_excess") if r in refs]
    weeks = list(next(iter(S.values())).index)
    fig, axes = plt.subplots(len(rr), 1, figsize=(9, 2.2 * len(rr)), sharex=True)
    axes = np.atleast_1d(axes)
    cols = [C["blue"], C["aqua"], C["magenta"], C["yellow"]]
    z = lambda s: (s - s.mean()) / s.std(ddof=1)
    for ax, r in zip(axes, rr):
        ax.plot(range(len(weeks)), z(refs[r]).to_numpy(), color=C["gray"], lw=2.2, label=r)
        for c, n in zip(cols, names):
            if n in S:
                ax.plot(range(len(weeks)), z(S[n]).to_numpy(), color=c, lw=1.3, label=n)
        _tier1(ax, weeks, T1)
        _style(ax)
        ax.set_ylabel("z", fontsize=8)
        ax.legend(fontsize=6.5, frameon=False, ncol=4, loc="upper left")
    _xt(axes[-1], weeks)
    axes[-1].set_xlabel("51 full weeks; z-scores; orange = tier-1 event weeks", fontsize=7)
    fig.suptitle(title, fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    p = OUT / fname
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def reliability_plot(rb, names, fname):
    d = rb[(rb["series"].isin(names)) & (rb["kind"].isin(["level", "change"]))]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    for ax, kind in zip(axes, ("level", "change")):
        dd = d[d["kind"] == kind]
        for i, sm in enumerate((1, 2, 4)):
            v = dd[dd["smoothing_weeks"] == sm].set_index("series").reindex(names)["sb_spearman"]
            ax.barh(np.arange(len(names)) + (i - 1) * 0.26, v.to_numpy(), height=0.24,
                    color=[C["blue"], C["aqua"], C["yellow"]][i], label=f"{sm}-week smoothing")
        ax.axvline(0, color=C["ink"], lw=0.6)
        ax.set_title(f"split-half reliability (Spearman-Brown), {kind}", fontsize=8)
        _style(ax)
    axes[0].set_yticks(range(len(names)))
    axes[0].set_yticklabels(names, fontsize=7)
    axes[0].legend(fontsize=7, frameon=False)
    fig.tight_layout()
    p = OUT / fname
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def all_plots(models, A):
    ps = []
    for m in models:
        ps.append(levels_plot(m, A["T1"]))
        ps.append(gap_plot(m, A["T1"]))
    if "vader" in models:
        ps.append(overlay_plot(A["S"], A["refs"], ["vader_polarization", "vader_neg_polarization", "vader_mean abs gap excess"],
                               "overlay_vader_vs_gt.png", "VADER cross-side series against the ground-truth series (z)", A["T1"]))
    if len(models) > 1:
        ps.append(overlay_plot(A["S"], A["refs"], ["vader_polarization", "toxicity_polarization", "roberta_polarization"],
                               "overlay_all_vs_gt.png", "VADER, toxicity and RoBERTa polarization against the ground truths (z)", A["T1"]))
    names = [n for n in A["S"] if not n.startswith("level")] + [n for n in A["S"] if n.startswith("level")]
    ps.append(reliability_plot(A["rb"], names, "reliability.png" if len(models) > 1 else "reliability_vader.png"))
    log(f"plots: {[p.name for p in ps]}")
    return ps
