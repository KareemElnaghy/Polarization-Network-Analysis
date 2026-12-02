"""Step 3: variant CSVs, reproduction check, comparison with gt1_excess, event tests, late-June, plots.

Event-test code is copied from scripts/event_check/analysis.py (test1, jumps, test_jump; same SEED, NDRAW, calendar,
events file and tier-1 weeks). Differences: a fresh rng per series (so every series gets the same draws), and the
no-election variant runs tests 1, 2 and 3 (the original ran 1 and 2).
"""
import guard
from guard import ROOT, OUT, RUNS, log

import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from variants import VARIANTS

GT1_FILE = "archive/presentation_context/results/ground_truth/ground_truth_weekly.csv"
SEED, NDRAW = 20161108, 10_000
ELECTION = "2016-11-07"
PARTIAL = {"2015-12-28", "2016-12-26"}
SAMPLES = ["full", "0.2", "0.05"]
COLS = ["week_start", "partial", "value", "null_mean", "null_sd", "excess", "n_threads", "n_comments",
        "top1pct_share", "top10pct_share", "top1pct_size_share", "top10pct_size_share", "n_dem", "n_rep", "n_perm"]


def load_cells():
    recs = []
    for s in SAMPLES:
        for f in sorted((RUNS / "work" / s).glob("*.json")):
            recs.append(json.loads(f.read_text()))
    return recs


def variant_frames(recs):
    out = {}
    for s in SAMPLES:
        for v in VARIANTS:
            rows = []
            for r in recs:
                if r["sample"] != s or r.get("low_n", True):
                    continue
                rows.append({"week_start": r["week_start"], "partial": r["week_start"] in PARTIAL, **r[v],
                             "n_dem": r["n_dem"], "n_rep": r["n_rep"], "n_perm": r["n_perm"]})
            if rows:
                out[(s, v)] = pd.DataFrame(rows).sort_values("week_start")[COLS].reset_index(drop=True)
    return out


def reproduction(recs):
    rows = []
    for r in recs:
        if r.get("low_n", True):
            continue
        f = ROOT / "archive/runs/gt1_dissimilarity/work" / f"{r['week_start']}.json"
        arch = [x for x in json.loads(f.read_text()) if x["venue"] == "shared" and x["label_set"] == "main" and x["sample"] == r["sample"]]
        a = arch[0] if arch else {}
        rows.append({"week_start": r["week_start"], "sample": r["sample"], "archived_observed": a.get("observed"),
                     "archived_null_mean": a.get("null_mean"), "archived_excess": a.get("excess"),
                     "archived_n_dem": a.get("n_dem"), "archived_n_rep": a.get("n_rep"), "archived_n_threads": a.get("n_threads"),
                     "b_value": r["b_size"]["value"], "b_null_mean": r["b_size"]["null_mean"], "b_excess": r["b_size"]["excess"],
                     "gt1_recomputed_excess": r["gt1_excess"], "n_dem": r["n_dem"], "n_rep": r["n_rep"], "n_threads": r["n_threads_all"]})
    d = pd.DataFrame(rows).sort_values(["sample", "week_start"])
    d["abs_diff_excess"] = (d["b_excess"] - d["archived_excess"]).abs()
    d["counts_match"] = (d["n_dem"] == d["archived_n_dem"]) & (d["n_rep"] == d["archived_n_rep"]) & (d["n_threads"] == d["archived_n_threads"])
    return d


# ---------------- event tests: copied from scripts/event_check/analysis.py ----------------
def events():
    ev = pd.read_csv(ROOT / "data/external/events/events_2016.csv")
    ev["date_p"] = pd.to_datetime(ev["date"], errors="coerce")
    ws = pd.to_datetime(ev["week_start"], errors="coerce")
    derived = ws.isna()
    ws[derived] = ev.loc[derived, "date_p"] - pd.to_timedelta(ev.loc[derived, "date_p"].dt.dayofweek, unit="D")
    ev["week_start"] = ws.dt.strftime("%Y-%m-%d")
    return sorted(set(ev.loc[ev["tier"] == 1, "week_start"]))


def test1(s, ev_weeks, rng):
    s = s.dropna()
    wk = list(s.index)
    x = s.to_numpy()
    mask = np.isin(wk, ev_weeks)
    m, n = int(mask.sum()), len(x)
    obs = x[mask].mean() - x[~mask].mean()
    sd = x.std(ddof=1)
    shifts = np.stack([np.roll(mask, k) for k in range(n)])
    d_c = (shifts * x).sum(1) / m - ((~shifts) * x).sum(1) / (n - m)
    p_circ = float(np.mean(np.abs(d_c) >= np.abs(obs) - 1e-15))
    idx = np.argsort(rng.random((NDRAW, n)), axis=1)[:, :m]
    sel = x[idx].sum(1)
    d_r = sel / m - (x.sum() - sel) / (n - m)
    p_rand = float((1 + np.sum(np.abs(d_r) >= np.abs(obs) - 1e-15)) / (NDRAW + 1))
    return dict(n_weeks=n, n_event_weeks=m, effect=obs, effect_sd=obs / sd, p_circular=p_circ, p_random=p_rand,
                direction="up" if obs > 0 else "down")


def jumps(s, lag=0):
    x = s.to_numpy(dtype=float)
    out = np.full(len(x), np.nan)
    for t in range(2, len(x) - lag):
        out[t] = x[t + lag] - (x[t - 2] + x[t - 1]) / 2
    return pd.Series(out, index=s.index)


def test_jump(s, ev_weeks, excl_weeks, rng, lag=0):
    j = jumps(s, lag)
    sd = s.dropna().std(ddof=1)
    ev_j = j.reindex([w for w in ev_weeks if w in j.index]).dropna()
    pool = j[~j.index.isin(excl_weeks)].dropna().to_numpy()
    m = len(ev_j)
    if m == 0 or len(pool) < m:
        return dict(n_event_weeks=m, n_placebo=len(pool))
    obs = ev_j.mean()
    idx = np.argsort(rng.random((NDRAW, len(pool))), axis=1)[:, :m]
    draws = pool[idx].mean(1)
    c = pool.mean()
    p = float((1 + np.sum(np.abs(draws - c) >= np.abs(obs - c) - 1e-15)) / (NDRAW + 1))
    return dict(n_weeks=int(s.notna().sum()), n_event_weeks=m, n_placebo=len(pool), effect=obs, effect_sd=obs / sd,
                p_placebo=p, rank_pct=float(np.mean(draws < obs)), n_up=int((ev_j > 0).sum()), direction="up" if obs > 0 else "down")


def bh(p):
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    q = np.empty_like(p)
    q[order] = np.minimum.accumulate((p[order] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    return np.minimum(q, 1)


def run(safety):
    recs = load_cells()
    frames = variant_frames(recs)
    for (s, v), d in frames.items():
        name = f"variant_{v}.csv" if s == "full" else f"variant_{v}_sample{s}.csv"
        d.to_csv(OUT / name, index=False)
    rep = reproduction(recs)
    rep.to_csv(OUT / "reproduction_check.csv", index=False)
    log(f"reproduction: {len(rep)} cells; max |b_excess - archived excess| = {rep['abs_diff_excess'].max():.2e}; "
        f"counts match in {int(rep['counts_match'].sum())} of {len(rep)}")

    gt = pd.read_csv(ROOT / GT1_FILE).set_index("week_start")
    full51 = [w for w in gt.index if w not in PARTIAL]

    # ---------------- comparison ----------------
    comp = []
    for (s, v), d in frames.items():
        d = d.set_index("week_start")
        for ref_name, ref in (("gt1_excess", gt["gt1_excess"]),) + ((("gt1_excess_" + s, gt["gt1_excess_" + s]),) if s != "full" else ()):
            for cal_name, cal in (("53", list(gt.index)), ("51_full_weeks", full51)):
                x, y = d["excess"].reindex(cal), ref.reindex(cal)
                ok = x.notna() & y.notna()
                x, y = x[ok], y[ok]
                dx, dy = x.diff().dropna(), y.diff().dropna()
                comp.append({"sample": s, "variant": v, "reference": ref_name, "weeks": cal_name, "n": int(ok.sum()),
                             "spearman": spearmanr(x, y)[0], "ratio_of_means": x.mean() / y.mean(),
                             "same_sign_share": float((np.sign(x) == np.sign(y)).mean()),
                             "same_sign_share_weekly_change": float((np.sign(dx) == np.sign(dy)).mean()),
                             "variant_mean": x.mean(), "reference_mean": y.mean(),
                             "variant_excess_over_null_sd_median": float((d["excess"] / d["null_sd"]).reindex(cal)[ok].median())})
    comp = pd.DataFrame(comp)
    # how much the weights matter: variants against each other (full, 51 weeks)
    full = {v: frames[("full", v)].set_index("week_start")["excess"].reindex(full51) for v in VARIANTS if ("full", v) in frames}
    pair = [{"variant_1": a, "variant_2": b, "spearman_51": spearmanr(full[a], full[b], nan_policy="omit")[0]}
            for i, a in enumerate(full) for b in list(full)[i + 1:]]
    comp.to_csv(OUT / "comparison.csv", index=False)
    pd.DataFrame(pair).to_csv(OUT / "variant_pairwise_spearman.csv", index=False)

    # ---------------- event tests ----------------
    T1 = events()
    log(f"tier-1 weeks: {T1}")
    series = {"gt1_excess (archived)": gt["gt1_excess"].reindex(full51)}
    for v in full:
        series[f"{v} excess"] = full[v]
    for v in full:
        series[f"{v} value (context)"] = frames[("full", v)].set_index("week_start")["value"].reindex(full51)
    rows = []
    for name, s0 in series.items():
        rng = np.random.default_rng(SEED)
        for variant in ("all", "no_election"):
            if not safety.wait_ok(f"event tests {name}/{variant}"):
                continue
            s = s0.drop(index=ELECTION) if variant == "no_election" else s0
            evw = [w for w in T1 if w in s.index]
            base = dict(series=name, tier="tier1", variant=variant)
            rows.append({**base, "test": "1_mean_diff", **test1(s, evw, rng)})
            rows.append({**base, "test": "2_jump_t", **test_jump(s, evw, T1, rng, 0)})
            rows.append({**base, "test": "3_jump_t+1", **test_jump(s, evw, T1, rng, 1)})
    et = pd.DataFrame(rows)
    et["p_main"] = et["p_random"].fillna(et["p_placebo"])
    fam = (et["variant"] == "all") & ~et["series"].str.contains("context")
    et["bh_q_family"] = np.nan
    et.loc[fam, "bh_q_family"] = bh(et.loc[fam, "p_main"])
    et.to_csv(OUT / "event_tests.csv", index=False)

    # ---------------- late June ----------------
    lj = []
    for name, s in series.items():
        z = (s - s.mean()) / s.std(ddof=1)
        j = jumps(s, 0) / s.std(ddof=1)
        lj.append({"series": name, "value_06-20": s["2016-06-20"], "value_06-27": s["2016-06-27"], "value_07-04": s["2016-07-04"],
                   "z_06-20": z["2016-06-20"], "z_06-27": z["2016-06-27"], "z_07-04": z["2016-07-04"],
                   "jump_06-27_sd": j["2016-06-27"], "rank_of_jump_most_negative": int((j.dropna() < j["2016-06-27"]).sum()) + 1,
                   "n_jumps": int(j.notna().sum()),
                   "mean_before_06-27": s[s.index < "2016-06-27"].mean(), "mean_from_06-27": s[s.index >= "2016-06-27"].mean()})
    lj = pd.DataFrame(lj)
    lj["shift_sd"] = [(r["mean_from_06-27"] - r["mean_before_06-27"]) / series[r["series"]].std(ddof=1) for _, r in lj.iterrows()]
    lj.to_csv(OUT / "late_june.csv", index=False)

    # ---------------- plots ----------------
    plots(gt, frames, T1, full51)
    log("analysis done")
    return {"reproduction_max_abs_diff": float(rep["abs_diff_excess"].max()), "n_cells": len(rep)}


def plots(gt, frames, T1, full51):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x = pd.to_datetime(full51)
    names = [("gt1_excess (archived, current GT1)", gt["gt1_excess"].reindex(full51), None)]
    for v in VARIANTS:
        if ("full", v) in frames:
            d = frames[("full", v)].set_index("week_start").reindex(full51)
            names.append((f"{v}: excess", d["excess"], d["null_sd"]))
    fig, axes = plt.subplots(len(names), 1, figsize=(11, 2.1 * len(names)), sharex=True)
    for ax, (lab, y, sd) in zip(axes, names):
        for w in T1:
            ax.axvline(pd.Timestamp(w), color="#d9a441", alpha=0.35, lw=6)
        ax.axvline(pd.Timestamp("2016-06-27"), color="#888", ls="--", lw=1)
        ax.plot(x, y.to_numpy(), color="#2b5d8a", lw=1.6, marker="o", ms=2.5)
        if sd is not None:
            ax.fill_between(x, (y - 2 * sd).to_numpy(), (y + 2 * sd).to_numpy(), color="#2b5d8a", alpha=0.12, lw=0)
        ax.axhline(0, color="#bbb", lw=0.8)
        ax.set_title(lab, fontsize=9, loc="left")
        ax.tick_params(labelsize=8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[-1].set_xlabel("week (51 full weeks); orange bands = tier-1 event weeks; dashed = 2016-06-27; shade = +/- 2 null sd", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "series_full.png", dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(11, 4))
    for w in T1:
        ax.axvline(pd.Timestamp(w), color="#d9a441", alpha=0.3, lw=6)
    ax.axvline(pd.Timestamp("2016-06-27"), color="#888", ls="--", lw=1)
    for (lab, y, _), c in zip(names, ["#222", "#2b5d8a", "#c0504d", "#4f9a62", "#8064a2", "#999"]):
        z = (y - y.mean()) / y.std(ddof=1)
        ax.plot(x, z.to_numpy(), lw=2.2 if c == "#222" else 1.2, color=c, label=lab.split(":")[0])
    ax.set_ylabel("z-score within series", fontsize=9)
    ax.legend(fontsize=8, ncol=3, frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_title("GT1 and thread-weighted variants (excess, standardised); orange = tier-1 weeks", fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "series_overlay_z.png", dpi=130)
    plt.close(fig)
