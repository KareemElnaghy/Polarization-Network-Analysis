"""Read-only usability check of ground truth #2 v3: reads results/gt2_v3/weekly.csv and s20/weekly.csv,
writes only results/gt2_v3/usability_check.md (new file) and prints it.

    .venv/Scripts/python.exe -I scripts/gt2_v3/usability_check.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results" / "gt2_v3"
OUT = RES / "usability_check.md"
MEASURES = {"dict": "polarization-dictionary rate", "contro": "controversy flag", "vote": "visibility-corrected vote score"}
TYPES = ["LL", "LR", "RL", "RR"]


def f(x, nd=3):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n/a"
    ax = abs(x)
    return f"{x:.3e}" if ax and (ax < 1e-3 or ax >= 1e5) else f"{x:.{nd}f}"


def stats(df: pd.DataFrame, m: str) -> dict:
    g = df[f"{m}_gap"].astype(float)
    sd = df[f"{m}_null_sd"].astype(float)
    z = df[f"{m}_excess"].astype(float) / sd
    lo, hi = df[f"{m}_boot_lo"].astype(float), df[f"{m}_boot_hi"].astype(float)
    ov = df[f"{m}_overall"].astype(float)
    return {"n": int(g.notna().sum()), "z_mean": z.mean(), "z_median": z.median(),
            "z_gt2": int((z.abs() > 2).sum()), "z_gt4": int((z.abs() > 4).sum()),
            "rel_pct": 100 * g.mean() / ov.mean(), "gap_mean": g.mean(), "overall_mean": ov.mean(),
            "boot_excl0": int(((lo > 0) | (hi < 0)).sum()),
            "snr": g.std(ddof=1) / sd.mean(), "gap_sd": g.std(ddof=1), "null_sd_mean": sd.mean(),
            "ac1": g.autocorr(lag=1)}


def main() -> None:
    full = pd.read_csv(RES / "weekly.csv")
    s20 = pd.read_csv(RES / "s20" / "weekly.csv")
    assert list(full["week_start"]) == list(s20["week_start"]), "week columns differ"
    n = len(full)
    L = ["# Ground truth #2 v3: usability check", "",
         f"Read-only summary of `results/gt2_v3/weekly.csv` (full, {n} weeks) and `results/gt2_v3/s20/weekly.csv` "
         f"(20% sample). All {n} weeks are included, the two partial weeks (first and last) too. z = excess / null_sd per week. "
         "Relative size = mean weekly gap / mean weekly label-free venue value (`m_overall`). Signal-to-noise = sd of the "
         "weekly gap across weeks / mean weekly null_sd (above 1 means the gap moves more from week to week than "
         "label-shuffling noise alone would explain). Lag-1 autocorrelation = correlation of the weekly gap with the previous week's gap.", ""]
    rows = []
    for tag, df in (("full", full), ("s20", s20)):
        for m in MEASURES:
            rows.append((tag, m, stats(df, m)))
    L += ["## Per measure", "",
          "| data | measure | mean z | median z | weeks abs(z)>2 | weeks abs(z)>4 | mean gap | mean overall | relative size | "
          "bootstrap excludes 0 | sd(gap) / mean null_sd | lag-1 autocorr |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for tag, m, s in rows:
        L.append(f"| {tag} | {m} | {s['z_mean']:+.2f} | {s['z_median']:+.2f} | {s['z_gt2']}/{s['n']} | {s['z_gt4']}/{s['n']} | "
                 f"{f(s['gap_mean'])} | {f(s['overall_mean'])} | {s['rel_pct']:+.1f}% | {s['boot_excl0']}/{s['n']} | "
                 f"{s['snr']:.2f} | {s['ac1']:+.2f} |")
    L += ["", "## Spearman across weeks: full vs 20% sample weekly gap", "", "| measure | rho | p | n |", "|---|---|---|---|"]
    for m in MEASURES:
        a, b = full[f"{m}_gap"].astype(float), s20[f"{m}_gap"].astype(float)
        ok = a.notna() & b.notna()
        r = spearmanr(a[ok], b[ok])
        L.append(f"| {m} | {r.statistic:+.3f} | {r.pvalue:.2g} | {int(ok.sum())} |")
    L += ["", "## Mean replies per direction type per week", "",
          "| data | L->L | L->R | R->L | R->R | weeks with any type < 200 |", "|---|---|---|---|---|---|"]
    for tag, df in (("full", full), ("s20", s20)):
        means = [df[f"n_{t}"].astype(float).mean() for t in TYPES]
        low = int((df[[f"n_{t}" for t in TYPES]].astype(float) < 200).any(axis=1).sum())
        L.append(f"| {tag} | " + " | ".join(f"{x:,.0f}" for x in means) + f" | {low}/{len(df)} |")
    L += ["", "## Per-measure notes", ""]
    for m, name in MEASURES.items():
        s = next(s for t, mm, s in rows if t == "full" and mm == m)
        L.append(f"- **{name}** (full): gap sd across weeks {f(s['gap_sd'])} vs mean null sd {f(s['null_sd_mean'])}.")
    L.append("")
    OUT.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    print(f"\n(written to {OUT})")


if __name__ == "__main__":
    main()
