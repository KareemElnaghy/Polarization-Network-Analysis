"""Analysis for cross-side v2 (D1c/e, D3 event study, D4 checks, D5 plots). Weekly event tests copied from
scripts/event_check/analysis.py (via scripts/crossside/csanalysis.py) with two added outputs: the sd of the permutation /
placebo draws and the minimum detectable effect at 80% power (mde80 = (z_{0.975} + z_{0.8}) * draw sd, in series sd).
Reliability as scripts/gt2_v4/run.py stage_s7b.
"""
import guard
from guard import ROOT, OUT, TMP, log

import json

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

from v2lib import SERIES, WIN_SERIES

D = guard.D_ROOT
SEED, NDRAW, NPLAC = 20161108, 10_000, 2000
ELECTION_WEEK, ELECTION_DAY = "2016-11-07", "2016-11-08"
PARTIAL = {"2015-12-28", "2016-12-26"}
LAGS = list(range(-3, 8))
BASE = (-10, -5)
K80 = norm.ppf(0.975) + norm.ppf(0.8)


# ---------------------------------------------------------------- loading
def load_weekly():
    rows = []
    for f in sorted((TMP / "work").glob("*/*.json")):
        r = json.loads(f.read_text())
        if "series" not in r:
            continue
        for null, ser in r["series"].items():
            if null == "gt1_like":
                ser = {"gt1_like": ser}
                null = "std"
            for k, v in ser.items():
                rows.append({"week_start": r["week_start"], "sample": r["tag"], "null": null, "series": k, **v,
                             "n_replies": r["n_replies"], "n_users": r["n_users"], "n_users_L": r["n_users_L"],
                             "n_eligible": r["n_eligible"], "partial": r["week_start"] in PARTIAL})
    return pd.DataFrame(rows).sort_values(["sample", "null", "series", "week_start"]).reset_index(drop=True)


def wide(wl, sample="full", null="std", col="excess"):
    d = wl[(wl["sample"] == sample) & (wl["null"] == null)].pivot(index="week_start", columns="series", values=col)
    return d[~d.index.isin(PARTIAL)]


def context():
    v4 = pd.read_csv(D / "gt2_v4" / "weekly_v4.csv").set_index("week_start")
    cs = pd.read_csv(D / "crossside" / "weekly_crossside.csv")
    cs = cs[cs["sample"] == "full"].pivot(index="week_start", columns="series", values="excess")
    gt1 = pd.read_csv(D / "gt1_review" / "variant_b_size.csv").set_index("week_start")["excess"]
    return v4, cs, gt1


# ---------------------------------------------------------------- D1c / D1e
def composition(wl, v4, cs):
    full = wl[(wl["sample"] == "full") & (wl["null"] == "std") & (wl["series"] == "assort")].set_index("week_start")
    full = full[~full.index.isin(PARTIAL)]
    comp = pd.DataFrame({"left_share": full["n_users_L"] / full["n_users"], "n_replies": full["n_replies"].astype(float),
                         "active_authors": (v4["active_politics"] + v4["active_PoliticalDiscussion"]).reindex(full.index).astype(float)})
    y = cs["reply_share"].reindex(comp.index)
    X = np.column_stack([np.ones(len(comp)), comp.to_numpy()])
    beta, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)
    fit = X @ beta
    resid = y - fit
    r2 = 1 - (resid ** 2).sum() / ((y - y.mean()) ** 2).sum()
    reg = {"r2": float(r2), "coef": dict(zip(["intercept", "left_share", "n_replies", "active_authors"], map(float, beta))),
           "n_weeks": int(len(y))}
    return comp, resid.rename("share_cross_resid"), reg


# ---------------------------------------------------------------- weekly tests (copied, + draw sd and mde)
def events_df():
    ev = pd.read_csv(ROOT / "data/external/events/events_2016.csv")
    ev["date_p"] = pd.to_datetime(ev["date"], errors="coerce")
    ws = pd.to_datetime(ev["week_start"], errors="coerce")
    derived = ws.isna()
    ws[derived] = ev.loc[derived, "date_p"] - pd.to_timedelta(ev.loc[derived, "date_p"].dt.dayofweek, unit="D")
    ev["week_start"] = ws.dt.strftime("%Y-%m-%d")
    return ev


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
                draw_sd=float(d_r.std(ddof=1)), mde80_sd=float(K80 * d_r.std(ddof=1) / sd), direction="up" if obs > 0 else "down")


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
                p_placebo=p, rank_pct=float(np.mean(draws < obs)), n_up=int((ev_j > 0).sum()),
                draw_sd=float(draws.std(ddof=1)), mde80_sd=float(K80 * draws.std(ddof=1) / sd), direction="up" if obs > 0 else "down")


def bh(p):
    p = np.asarray(p, dtype=float)
    q = np.full(len(p), np.nan)
    ok = np.isfinite(p)
    pp = p[ok]
    order = np.argsort(pp)
    qq = np.empty_like(pp)
    qq[order] = np.minimum.accumulate((pp[order] * len(pp) / np.arange(1, len(pp) + 1))[::-1])[::-1]
    q[ok] = np.minimum(qq, 1)
    return q


def weekly_tests(series, T1, safety):
    rows = []
    for name, s0 in series.items():
        rng = np.random.default_rng(SEED)
        for variant in ("all", "no_election"):
            if not safety.wait_ok(f"weekly events {name}"):
                continue
            s = s0.drop(index=ELECTION_WEEK) if variant == "no_election" else s0
            evw = [w for w in T1 if w in s.index]
            base = dict(series=name, tier="tier1", variant=variant)
            rows.append({**base, "test": "1_mean_diff", **test1(s, evw, rng)})
            rows.append({**base, "test": "2_jump_t", **test_jump(s, evw, T1, rng, 0)})
            rows.append({**base, "test": "3_jump_t+1", **test_jump(s, evw, T1, rng, 1)})
    et = pd.DataFrame(rows)
    et["p_main"] = et["p_random"].fillna(et["p_placebo"])
    et["bh_q"] = np.nan
    for v in ("all", "no_election"):
        m = et["variant"] == v
        et.loc[m, "bh_q"] = bh(et.loc[m, "p_main"])
    return et


def late_june(series):
    rows = []
    for name, s in series.items():
        z = (s - s.mean()) / s.std(ddof=1)
        j = jumps(s, 0) / s.std(ddof=1)
        rows.append({"series": name, "z_06-20": z["2016-06-20"], "z_06-27": z["2016-06-27"], "z_07-04": z["2016-07-04"],
                     "jump_06-27_sd": j["2016-06-27"], "rank_of_jump_most_negative": int((j.dropna() < j["2016-06-27"]).sum()) + 1,
                     "n_jumps": int(j.notna().sum()),
                     "shift_sd": (s[s.index >= "2016-06-27"].mean() - s[s.index < "2016-06-27"].mean()) / s.std(ddof=1)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- D3 event study
def load_windows():
    rows = []
    for f in sorted((TMP / "windows").glob("*.json")):
        r = json.loads(f.read_text())
        if "series" not in r:
            continue
        ser = dict(r["series"]["std"])
        if "gt1_like" in r["series"]:
            ser["gt1_like"] = r["series"]["gt1_like"]
        for k, v in ser.items():
            if k in WIN_SERIES or k == "gt1_like":
                rows.append({"center": r["center"], "series": k, **v, "n_replies": r["n_replies"], "n_users": r["n_users"],
                             "n_eligible": r["n_eligible"], "n_threads": r["n_threads"]})
    return pd.DataFrame(rows).sort_values(["series", "center"]).reset_index(drop=True)


def event_study(dw, ev, safety):
    t1 = ev[ev["tier"] == 1].copy()
    t1["d"] = pd.to_datetime(t1["date"])
    rng = np.random.default_rng(SEED)
    out, resp = [], []
    for name, d in dw.groupby("series"):
        if not safety.wait_ok(f"event study {name}"):
            continue
        x = d.set_index(pd.to_datetime(d["center"]))["excess"].sort_index()
        days = x.index
        sd_x = x.std(ddof=1)
        evd = list(t1["d"])
        near = set()
        for e in evd:
            for k in range(-3, 4):
                near.add(e + pd.Timedelta(days=k))
        ok_center = [t for t in days if (t + pd.Timedelta(days=BASE[0])) in x.index and (t + pd.Timedelta(days=LAGS[-1])) in x.index]
        cand = [t for t in ok_center if t not in near]
        by_wd = {wd: [t for t in cand if t.weekday() == wd] for wd in range(7)}

        def response(t):
            b = x.reindex([t + pd.Timedelta(days=k) for k in range(BASE[0], BASE[1] + 1)]).mean()
            return np.array([x.get(t + pd.Timedelta(days=k), np.nan) - b for k in LAGS])
        for variant, evs in (("all", evd), ("no_election", [e for e in evd if e != pd.Timestamp(ELECTION_DAY)])):
            evs = [e for e in evs if e in ok_center]
            R = np.array([response(e) for e in evs])
            S = np.nanmean(R, axis=0)
            P = np.empty((NPLAC, len(LAGS)))
            for b in range(NPLAC):
                pick = [by_wd[e.weekday()][rng.integers(len(by_wd[e.weekday()]))] for e in evs]
                P[b] = np.nanmean(np.array([response(t) for t in pick]), axis=0)
            pm, ps = P.mean(0), P.std(0, ddof=1)
            p = (1 + (np.abs(P - pm) >= np.abs(S - pm) - 1e-15).sum(0)) / (NPLAC + 1)
            for i, k in enumerate(LAGS):
                out.append({"series": name, "variant": variant, "lag_days": k, "n_events": len(evs), "response": S[i],
                            "placebo_mean": pm[i], "placebo_sd": ps[i], "placebo_lo": np.percentile(P[:, i], 2.5),
                            "placebo_hi": np.percentile(P[:, i], 97.5), "effect_sd": (S[i] - pm[i]) / ps[i], "p": p[i],
                            "series_sd": sd_x, "response_in_series_sd": S[i] / sd_x, "mde80_series_sd": K80 * ps[i] / sd_x,
                            "n_placebo_days": len(cand)})
            for e, r in zip(evs, R):
                resp.append({"series": name, "variant": variant, "event_date": e.strftime("%Y-%m-%d"),
                             **{f"lag_{k}": v for k, v in zip(LAGS, r)}})
    es = pd.DataFrame(out)
    es["bh_q"] = np.nan
    for v in ("all", "no_election"):
        m = es["variant"] == v
        es.loc[m, "bh_q"] = bh(es.loc[m, "p"])
    peak = es.loc[es.groupby(["series", "variant"])["effect_sd"].apply(lambda s: s.abs().idxmax())][["series", "variant", "lag_days", "effect_sd", "p", "bh_q"]]
    return es, pd.DataFrame(resp), peak


# ---------------------------------------------------------------- relationships, reliability, sample rate
def relationships(series, refs, comp):
    rows = []
    for s, y in series.items():
        for rn, r in list(refs.items()) + [(f"composition: {c}", comp[c]) for c in comp.columns]:
            r = r.reindex(y.index)
            m = y.notna() & r.notna()
            dy, dr = y.diff(), r.diff()
            mm = dy.notna() & dr.notna()
            rows.append({"series": s, "reference": rn, "n_weeks": int(m.sum()), "spearman": float(spearmanr(y[m], r[m])[0]),
                         "same_direction_share_weekly_change": float((np.sign(dy[mm]) == np.sign(dr[mm])).mean()),
                         "spearman_weekly_change": float(spearmanr(dy[mm], dr[mm])[0])})
    return pd.DataFrame(rows)


def spear(a, b):
    a, b = pd.Series(a).reset_index(drop=True), pd.Series(b).reset_index(drop=True)
    m = a.notna() & b.notna()
    return (float(spearmanr(a[m], b[m])[0]), int(m.sum())) if m.sum() >= 5 else (np.nan, int(m.sum()))


def pearson(a, b):
    a, b = pd.Series(a).reset_index(drop=True), pd.Series(b).reset_index(drop=True)
    m = a.notna() & b.notna()
    return float(np.corrcoef(a[m], b[m])[0, 1]) if m.sum() >= 5 else np.nan


def sb(r):
    return 2 * r / (1 + r) if np.isfinite(r) and r > -1 else np.nan


def reliability(wl, names):
    def zf(tag, null):
        d = wide(wl, tag, null)
        return (d - d.mean()) / d.std(ddof=1)
    rows = []
    for null, sers in names.items():
        Z = {t: zf(t, null) for t in ("full", "s20", "odd", "even")}
        for name in sers:
            for sm in (1, 2, 4):
                for kind in ("level", "change"):
                    def prep(z):
                        x = z[name].reset_index(drop=True)
                        if sm > 1:
                            x = x.rolling(sm, center=True, min_periods=sm).mean()
                        return x.diff() if kind == "change" else x
                    a, b = prep(Z["odd"]), prep(Z["even"])
                    rs, n = spear(a, b)
                    rp = pearson(a, b)
                    row = {"series": name, "null": null, "smoothing_weeks": sm, "kind": kind, "split_spearman": rs, "split_pearson": rp,
                           "split_n": n, "sb_spearman": sb(rs), "sb_pearson": sb(rp), "noise_share": 1 - sb(rp) if np.isfinite(sb(rp)) else np.nan,
                           "full_vs_s20_spearman": spear(prep(Z["full"]), prep(Z["s20"]))[0],
                           "full_vs_s20_pearson": pearson(prep(Z["full"]), prep(Z["s20"]))}
                    if kind == "change":
                        y = prep(Z["full"]).dropna().reset_index(drop=True)
                        e1 = y.diff().dropna()
                        row.update({"sd_change": float(y.std(ddof=1)), "mae_change0": float(y.abs().mean()),
                                    "rmse_change0": float(np.sqrt((y ** 2).mean())), "mae_lastchange": float(e1.abs().mean()),
                                    "rmse_lastchange": float(np.sqrt((e1 ** 2).mean())), "n_changes": int(len(y))})
                    rows.append(row)
    return pd.DataFrame(rows)


def sample_rate(wl):
    L = ["# Sample-rate check", "",
         "Mean weekly excess over the 51 full weeks (standard null) per sample. `s20` = the 20% thread sample (whole threads kept, "
         "as before); `s20r` = a random 20% of replies from the full data (crc32('r20:' + comment_id) mod 5 == 0: every thread "
         "kept, each thinned); `s05` = 5% thread sample. Rule fixed before the run: the size 'shrinks' if |mean s20| or |mean s05| "
         "is below half of |mean full|; the shrinkage is attributed to thread coverage if s20r keeps at least 80% of the full value "
         "while s20 does not, to sample size if s20r also falls below 80%, and is undetermined otherwise.", "",
         "| series | full | s20 (threads) | s20r (random replies) | s05 | s20/full | s20r/full | s05/full | shrinks? | attributed to |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    rows = []
    for s in ["assort", "share_cross", "mixed_share", "bridge_any", "bridge_major", "gt1_like"]:
        m = {t: wide(wl, t).get(s, pd.Series(dtype=float)).mean() for t in ("full", "s20", "s20r", "s05")}
        f = m["full"]
        r = {t: m[t] / f if f else np.nan for t in m}
        shrink = (abs(m["s20"]) < 0.5 * abs(f)) or (abs(m["s05"]) < 0.5 * abs(f))
        if not shrink:
            cause = "n/a"
        elif r["s20r"] >= 0.8 and r["s20"] < 0.8:
            cause = "thread coverage"
        elif r["s20r"] < 0.8:
            cause = "sample size (random replies shrink too)"
        else:
            cause = "undetermined"
        rows.append({"series": s, **{f"mean_{t}": m[t] for t in m}, **{f"ratio_{t}": r[t] for t in m}, "shrinks": shrink, "cause": cause})
        L.append(f"| {s} | {f:.4f} | {m['s20']:.4f} | {m['s20r']:.4f} | {m['s05']:.4f} | {r['s20']:.2f} | {r['s20r']:.2f} | {r['s05']:.2f} | "
                 f"{'yes' if shrink else 'no'} | {cause} |")
    (OUT / "sample_rate_check.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- global correction across structural tests
def global_correction(et_new, es):
    parts = []
    g1 = pd.read_csv(D / "gt1_review" / "event_tests.csv")
    g1 = g1[~g1["series"].str.contains("context")]
    parts.append(pd.DataFrame({"source": "gt1_review weekly (GT1 + thread-weighted variants)", "series": g1["series"],
                               "variant": g1["variant"], "test": g1["test"], "p": g1["p_main"], "effect_sd": g1["effect_sd"]}))
    cs = pd.read_csv(D / "crossside" / "event_tests.csv")
    cs = cs[cs["family"] == "crossside"]
    parts.append(pd.DataFrame({"source": "crossside weekly", "series": cs["series"], "variant": cs["variant"], "test": cs["test"],
                               "p": cs["p_main"], "effect_sd": cs["effect_sd"]}))
    parts.append(pd.DataFrame({"source": "crossside_v2 weekly", "series": et_new["series"], "variant": et_new["variant"],
                               "test": et_new["test"], "p": et_new["p_main"], "effect_sd": et_new["effect_sd"]}))
    parts.append(pd.DataFrame({"source": "crossside_v2 daily event study", "series": es["series"], "variant": es["variant"],
                               "test": "lag_" + es["lag_days"].astype(str), "p": es["p"], "effect_sd": es["effect_sd"]}))
    g = pd.concat(parts, ignore_index=True)
    g["q_global"] = np.nan
    for v in ("all", "no_election"):
        m = g["variant"] == v
        g.loc[m, "q_global"] = bh(g.loc[m, "p"])
    return g


# ---------------------------------------------------------------- plots
def png_ok(path):
    import matplotlib.image as mpimg
    a = mpimg.imread(path)
    return {"file": path.name, "bytes": path.stat().st_size, "pixel_sd": float(np.std(a))}


def plots(wl, resid, es, comp, T1, series_w):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    checks = []
    full = wl[(wl["sample"] == "full") & ~wl["partial"]]
    panels = [("assort", "std", "Assortativity r (standard null). Positive excess = replies stay within side more than chance"),
              ("assort", "act", "Assortativity r, activity-matched null (labels shuffled within reply-count strata)"),
              ("bridge_any", "std", "Share of active authors (>= 2 replies) with >= 1 cross-side reply. Negative = fewer bridgers than chance"),
              ("bridge_major", "std", "Share of authors whose replies are mostly (> 50%) cross-side"),
              ("gt1_like", "std", "GT1 dissimilarity on reply participants (GT1 code). Positive = more segregated than chance")]
    fig, axes = plt.subplots(len(panels) + 1, 1, figsize=(11, 2.3 * (len(panels) + 1)), sharex=True)
    for ax, (s, null, title) in zip(axes, panels):
        d = full[(full["series"] == s) & (full["null"] == null)].set_index("week_start")
        x = pd.to_datetime(d.index)
        for w in T1:
            ax.axvline(pd.Timestamp(w), color="#eda100", alpha=0.3, lw=6)
        ax.fill_between(x, -2 * d["null_sd"], 2 * d["null_sd"], color="#8a8984", alpha=0.25, lw=0, label="null band ±2 sd")
        if "band_lo" in d and d["band_lo"].notna().any():
            ax.fill_between(x, d["band_lo"] - d["null_mean"], d["band_hi"] - d["null_mean"], color="#2a78d6", alpha=0.2, lw=0,
                            label="user bootstrap 95%")
        ax.plot(x, d["excess"], color="#2a78d6", lw=1.5, marker="o", ms=2.5, label="excess")
        ax.axhline(0, color="#52514e", lw=0.8)
        ax.set_title(title, fontsize=8.5, loc="left")
        ax.tick_params(labelsize=8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    ax = axes[-1]
    for w in T1:
        ax.axvline(pd.Timestamp(w), color="#eda100", alpha=0.3, lw=6)
    ax.plot(pd.to_datetime(resid.index), resid, color="#1baf7a", lw=1.5, marker="o", ms=2.5)
    ax.axhline(0, color="#52514e", lw=0.8)
    ax.set_title("Cross-side share excess, residual after regressing on left share, replies and active authors", fontsize=8.5, loc="left")
    axes[0].legend(fontsize=7, frameon=False, ncol=3)
    axes[-1].set_xlabel("week (51 full weeks); orange = tier-1 weeks", fontsize=8)
    fig.tight_layout()
    p = OUT / "weekly_series.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    checks.append(png_ok(p))

    sers = sorted(es["series"].unique())
    fig, axes = plt.subplots(1, len(sers), figsize=(3.4 * len(sers), 3.4), sharey=False)
    axes = np.atleast_1d(axes)
    for ax, s in zip(axes, sers):
        d = es[(es["series"] == s) & (es["variant"] == "all")].sort_values("lag_days")
        sd = d["series_sd"].iloc[0]
        ax.fill_between(d["lag_days"], d["placebo_lo"] / sd, d["placebo_hi"] / sd, color="#8a8984", alpha=0.3, lw=0, label="placebo 95%")
        ax.plot(d["lag_days"], d["response"] / sd, color="#2a78d6", marker="o", ms=3, lw=1.5, label="12 tier-1 events")
        ax.axvline(0, color="#eda100", lw=1.5)
        ax.axhline(0, color="#52514e", lw=0.8)
        ax.set_title(s, fontsize=9, loc="left")
        ax.set_xlabel("day relative to event", fontsize=8)
        ax.tick_params(labelsize=8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("change vs days −10..−5 (series sd)", fontsize=8)
    axes[0].legend(fontsize=7, frameon=False)
    fig.suptitle("Event study, 3-day windows: mean response to tier-1 events vs weekday-matched placebo dates", fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    p = OUT / "event_study.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    checks.append(png_ok(p))

    fig, axes = plt.subplots(1, len(series_w), figsize=(3.2 * len(series_w), 3.2))
    for ax, (name, y) in zip(axes, series_w.items()):
        xx = comp["left_share"].reindex(y.index)
        ax.scatter(xx, y, s=12, color="#2a78d6")
        ax.set_title(f"{name}\nrho = {spearmanr(xx, y, nan_policy='omit')[0]:+.2f}", fontsize=8, loc="left")
        ax.set_xlabel("left share of active labelled users", fontsize=8)
        ax.tick_params(labelsize=7)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("weekly excess", fontsize=8)
    fig.tight_layout()
    p = OUT / "scatter_left_share.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    checks.append(png_ok(p))
    return pd.DataFrame(checks)


# ---------------------------------------------------------------- drivers
def gt1_gate(wl, gt1):
    s = wide(wl)["gt1_like"]
    rho = float(spearmanr(s, gt1.reindex(s.index), nan_policy="omit")[0])
    return rho


def run_weekly_analysis(safety):
    wl = load_weekly()
    v4, cs, gt1 = context()
    cols = ["week_start", "sample", "null", "series", "real", "null_mean", "null_sd", "excess", "z", "band_lo", "band_hi",
            "outside_null", "n_replies", "partial", "n_users", "n_users_L", "n_eligible"]
    wl.reindex(columns=cols).to_csv(OUT / "weekly_v2.csv", index=False)
    comp, resid, reg = composition(wl, v4, cs)
    resid.to_frame().assign(left_share=comp["left_share"], n_replies=comp["n_replies"], active_authors=comp["active_authors"],
                            share_cross_excess=cs["reply_share"].reindex(resid.index)).to_csv(OUT / "regression_control.csv")
    (TMP / "regression.json").write_text(json.dumps(reg, indent=1))
    log(f"D1e regression R2 {reg['r2']:.3f}")
    return wl, comp, resid, reg, v4, cs, gt1


def run_all_analysis(safety, gt1_daily, vllm_note):
    wl, comp, resid, reg, v4, cs, gt1 = run_weekly_analysis(safety)
    ev = events_df()
    T1 = sorted(set(ev.loc[ev["tier"] == 1, "week_start"]))
    ws, wa = wide(wl, "full", "std"), wide(wl, "full", "act")
    series = {f"{s} (std null)": ws[s] for s in SERIES}
    series.update({f"{s} (activity null)": wa[s] for s in ("assort", "share_cross", "bridge_any", "bridge_major")})
    series["gt1_like (std null)"] = ws["gt1_like"]
    series["share_cross_resid"] = resid
    et = weekly_tests(series, T1, safety)
    et.to_csv(OUT / "event_tests.csv", index=False)
    lj = late_june(series)
    lj.to_csv(OUT / "late_june.csv", index=False)
    log("weekly tests written")
    refs = {"GT1 excess (variant b)": gt1, "crossside reply_share excess": cs["reply_share"], "crossside mixed_share excess": cs["mixed_share"],
            "GT2 vote_gap_excess": v4["vote_gap_excess"], "GT2 dict_abs_gap_excess": v4["dict_abs_gap_excess"],
            "GT2 contro_abs_gap_excess": v4["contro_abs_gap_excess"]}
    rel = relationships(series, refs, comp)
    rel.to_csv(OUT / "relationships.csv", index=False)
    rb = reliability(wl, {"std": SERIES + ["gt1_like"], "act": ["assort", "share_cross", "bridge_any", "bridge_major"]})
    rb.to_csv(OUT / "reliability.csv", index=False)
    sr = sample_rate(wl)
    sr.to_csv(TMP / "sample_rate.csv", index=False)
    log("relationships, reliability, sample-rate check written")
    dw = load_windows()
    dw.to_csv(OUT / "daily_windows.csv", index=False)
    es, resp, peak = event_study(dw, ev, safety)
    es.to_csv(OUT / "event_study.csv", index=False)
    resp.to_csv(OUT / "event_study_per_event.csv", index=False)
    peak.to_csv(TMP / "event_study_peaks.csv", index=False)
    g = global_correction(et, es)
    g.to_csv(OUT / "global_correction.csv", index=False)
    log(f"event study written; global tests {len(g)}, min q_global {g['q_global'].min():.3f}")
    sw = {"share_cross (std)": ws["share_cross"], "ei_index (std)": ws["ei_index"], "assort (std)": ws["assort"],
          "assort (activity null)": wa["assort"], "share_cross_resid": resid}
    chk = plots(wl, resid, es, comp, T1, sw)
    chk.to_csv(OUT / "plot_checks.csv", index=False)
    log(f"plots {chk.to_dict('records')}")
