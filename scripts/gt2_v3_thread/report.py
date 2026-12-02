"""Build results/gt2_v3_thread/ outputs (weekly CSVs, plots, check B, REPORT.md) from the per-week checkpoints."""
from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results" / "gt2_v3_thread"
RUN = ROOT / "runs" / "gt2_v3_thread"
MAIN = ROOT / "results" / "gt2_v3"
MEAS = ("dict", "contro", "vote")


def weekly(tag: str) -> pd.DataFrame:
    d = RUN / "weeks" / tag
    rows = []
    for f in sorted(d.glob("*.base.json")):
        w = f.name[:10]
        r = {"week_start": w}
        for m in MEAS:
            g = d / f"{w}.{m}.json"
            if not g.exists():
                continue
            j = json.loads(g.read_text())
            for k in ("LL", "LR", "RL", "RR", "gap", "null_mean", "null_sd", "excess", "z", "outside_null_z",
                      "boot_lo", "boot_hi", "n_threads", "n_replies", "n_LL", "n_LR", "n_RL", "n_RR", "plain_gap_check"):
                r[f"{m}_{k}"] = j.get(k)
        rows.append(r)
    return pd.DataFrame(rows)


def compare(th: pd.DataFrame, main: pd.DataFrame, tag: str) -> tuple[list[str], list[str]]:
    from scipy.stats import spearmanr
    df = main.merge(th, on="week_start", suffixes=("", "_th"))
    L = [f"### {tag}: within-thread vs main gap ({len(df)} weeks; all weeks incl. the 2 partial ones, as in the main run)", "",
         "| measure | mean main gap | mean within gap | ratio within/main | weeks outside null main / within | Spearman within vs main | mean z main / within | sign kept (weeks) |",
         "|---|---|---|---|---|---|---|---|"]
    verdict = []
    for m in MEAS:
        if f"{m}_gap_th" not in df and f"{m}_gap" not in th:
            continue
        a, b = df[f"{m}_gap"], df[f"{m}_gap_th"] if f"{m}_gap_th" in df else df[f"{m}_gap"]
        zm = df[f"{m}_excess"] / df[f"{m}_null_sd"]
        zt = df[f"{m}_z"]
        ok = a.notna() & b.notna()
        r, p = spearmanr(a[ok], b[ok])
        ratio = b.mean() / a.mean() if a.mean() else np.nan
        om = int((zm.abs() > 2).sum())
        ot = int((zt.abs() > 2).sum())
        sign = int((np.sign(a) == np.sign(b))[ok].sum())
        L.append(f"| {m} | {a.mean():.3g} | {b.mean():.3g} | {ratio:+.2f} | {om} / {ot} | {r:+.2f} (p={p:.2g}) | "
                 f"{zm.mean():+.2f} / {zt.mean():+.2f} | {sign} of {int(ok.sum())} |")
        if np.isnan(ratio):
            v = "ratio undefined"
        elif ratio < 0:
            v = "SIGN FLIPS: the main result looks driven by thread composition"
        elif ratio < 0.3:
            v = "mostly vanishes (ratio near 0): the main result looks largely driven by thread composition"
        elif ratio < 0.7:
            v = "shrinks but keeps its sign: partly thread composition, partly within-thread"
        elif ratio <= 1.3:
            v = "survives (ratio near 1): not driven by thread composition"
        else:
            v = "grows within threads: thread composition was masking part of it"
        verdict.append(f"- **{m} ({tag})**: within/main = {ratio:+.2f}; {v}. Weeks outside the null: main {om}, within {ot}.")
    return L, verdict


def counts(th: pd.DataFrame, tag: str) -> list[str]:
    L = [f"### {tag}: threads and replies used per week", "",
         "| measure | threads mean / min | replies mean / min | smallest direction type mean / min | weeks with a type < 200 |",
         "|---|---|---|---|---|"]
    for m in MEAS:
        if f"{m}_n_threads" not in th:
            continue
        mn = th[[f"{m}_n_LL", f"{m}_n_LR", f"{m}_n_RL", f"{m}_n_RR"]].min(axis=1)
        L.append(f"| {m} | {th[f'{m}_n_threads'].mean():,.0f} / {th[f'{m}_n_threads'].min():,.0f} | "
                 f"{th[f'{m}_n_replies'].mean():,.0f} / {th[f'{m}_n_replies'].min():,.0f} | {mn.mean():,.0f} / {mn.min():,.0f} | "
                 f"{int((mn < 200).sum())} |")
    return L


def plots(th: pd.DataFrame, main: pd.DataFrame, tag: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    df = main.merge(th, on="week_start", suffixes=("", "_th"))
    x = pd.to_datetime(df["week_start"])
    for m in MEAS:
        if f"{m}_gap_th" not in df:
            continue
        fig, ax = plt.subplots(figsize=(10, 4))
        nm, ns = df[f"{m}_null_mean_th"], df[f"{m}_null_sd_th"]
        ax.fill_between(x, nm - 2 * ns, nm + 2 * ns, color="#b7b6b0", alpha=0.45, label="within-thread null mean ± 2 sd")
        nm2, ns2 = df[f"{m}_null_mean"], df[f"{m}_null_sd"]
        ax.plot(x, nm2 - 2 * ns2, color="#eb6834", lw=0.8, ls=":", label="main null ± 2 sd")
        ax.plot(x, nm2 + 2 * ns2, color="#eb6834", lw=0.8, ls=":")
        ax.axhline(0, color="#8a8984", lw=0.8)
        ax.plot(x, df[f"{m}_gap"], color="#eb6834", lw=2, marker="o", ms=3, label="main gap")
        ax.plot(x, df[f"{m}_gap_th"], color="#2a78d6", lw=2, marker="o", ms=3, label="within-thread gap")
        ax.set_title(f"{m}: main vs within-thread gap ({tag})", loc="left")
        ax.set_xlabel("week (Monday)")
        ax.set_ylabel("gap ((LR-LL)+(RL-RR))/2")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=8)
        fig.tight_layout()
        fig.savefig(RES / f"within_vs_main_{m}{'' if tag == 'full' else '_' + tag}.png", dpi=140)
        plt.close(fig)


def check_b() -> list[str]:
    d = RUN / "weeks" / "s20"
    files = sorted(d.glob("*.words_num.npy"))
    if not files:
        return ["## Check B: dictionary-word drivers", "", "Not run: no 20% word-driver checkpoints (see sample_decision.json).", ""]
    names = json.loads((d / f"{files[0].name[:10]}.words_meta.json").read_text())["names"]
    num = np.zeros((4, len(names)))
    den = np.zeros(4)
    weekly_c = []
    for f in files:
        w = f.name[:10]
        nw = np.load(f)
        dw = np.array(json.loads((d / f"{w}.words_meta.json").read_text())["den"], float)
        num += nw
        den += dw
        with np.errstate(all="ignore"):
            r = nw / dw[:, None]
        weekly_c.append(((r[1] - r[0]) + (r[2] - r[3])) / 2)
    rate = num / den[:, None]
    contrib = ((rate[1] - rate[0]) + (rate[2] - rate[3])) / 2
    total = contrib.sum()
    wmean = np.nanmean(np.vstack(weekly_c), axis=0)
    t = pd.DataFrame({"word": names, "rate_LL": rate[0], "rate_LR": rate[1], "rate_RL": rate[2], "rate_RR": rate[3],
                      "contribution": contrib, "share_of_gap": contrib / total, "weekly_mean_contribution": wmean})
    t.sort_values("contribution", ascending=False).to_csv(RES / "check_b_word_drivers.csv", index=False)
    pos = t.sort_values("contribution", ascending=False).head(15)
    neg = t.sort_values("contribution").head(15)
    sgn = np.sign(total) or 1
    top = t.sort_values("contribution", ascending=(sgn < 0))
    L = ["## Check B: dictionary-word drivers (20% sample, pooled over all weeks)", "",
         f"Weeks: {len(files)}. Pooled replies per type LL/LR/RL/RR: {', '.join(f'{x:,.0f}' for x in den)}. "
         "A reply's dictionary rate is the sum over entries of (matches of that entry / tokens), so the pooled gap is "
         "exactly the sum of the per-entry contributions ((LR-LL)+(RL-RR))/2 of the per-entry rates. A wildcard entry "
         "collects all tokens it matches; a token matching an exact entry and a prefix is counted for the exact entry.", "",
         f"Pooled dictionary gap: **{total:.4g}** (mean of weekly gaps: {np.nansum(wmean):.4g}). "
         f"Entries with any match: {int((num.sum(0) > 0).sum())} of {len(names)}.", "",
         "| top positive | contribution | share of gap | | top negative | contribution | share of gap |",
         "|---|---|---|---|---|---|---|"]
    for (_, a), (_, b) in zip(pos.iterrows(), neg.iterrows()):
        L.append(f"| {a['word']} | {a['contribution']:.3g} | {a['share_of_gap']:+.1%} | | {b['word']} | {b['contribution']:.3g} | {b['share_of_gap']:+.1%} |")
    L += ["", f"- Top 15 positive entries together: {pos['contribution'].sum() / total:+.1%} of the gap; top 15 negative: "
          f"{neg['contribution'].sum() / total:+.1%}; both lists net: {(pos['contribution'].sum() + neg['contribution'].sum()) / total:+.1%}."]
    for k in (5, 10):
        rest = total - top.head(k)["contribution"].sum()
        L.append(f"- Gap with the top {k} entries (in the gap's direction: {', '.join(top.head(k)['word'])}) removed: "
                 f"{rest:.4g} ({rest / total:.0%} of the original).")
    k_half = int(np.argmax(top["contribution"].cumsum().to_numpy() / total >= 0.5)) + 1 if (top["contribution"].cumsum() / total >= 0.5).any() else None
    L.append(f"- Entries needed to reach half of the gap: {k_half}.")
    L.append("")
    return L


def build() -> None:
    RES.mkdir(parents=True, exist_ok=True)
    main = pd.read_csv(MAIN / "weekly.csv")
    out = ["# Within-thread robustness check for GT2 v3", "",
           "Written by scripts/gt2_v3_thread/report.py from runs/gt2_v3_thread/weeks/. See the judgement-call section.", ""]
    verdicts = []
    for tag in ("full", "s20"):
        if not (RUN / "weeks" / tag).exists():
            continue
        th = weekly(tag)
        if th.empty:
            continue
        th.to_csv(RES / ("weekly.csv" if tag == "full" else f"weekly_{tag}.csv"), index=False)
        mref = main if tag == "full" else pd.read_csv(MAIN / "s20" / "weekly.csv") if (MAIN / "s20" / "weekly.csv").exists() else None
        if mref is None:
            out.append(f"(no main-run weekly file for {tag})")
            continue
        L, v = compare(th, mref, tag)
        out += L + [""] + counts(th, tag) + [""]
        verdicts += v
        plots(th, mref, tag)
    out = out[:4] + ["## Verdicts", ""] + verdicts + [""] + out[4:]
    notes = RES / "judgement_notes.md"
    if notes.exists():  # hand-written reading, judgement calls and draft paragraph
        out += notes.read_text(encoding="utf-8").splitlines() + [""]
    a = RES / "check_a.md"
    if a.exists():
        out += a.read_text(encoding="utf-8").splitlines() + [""]
    out += check_b()
    meta = RUN / "run_meta.json"
    if meta.exists():
        out += ["## Run notes", "", "```", meta.read_text(), "```", ""]
    (RES / "REPORT.md").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
