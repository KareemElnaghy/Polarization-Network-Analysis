"""M3-M5 analysis. Weekly tests, daily event study and the global correction are copied from
scripts/crossside_v2/v2analysis.py (which copied scripts/event_check/analysis.py); the global correction is extended with the
M1/M2 rows. Reliability as scripts/gt2_v4/run.py stage_s7b.
"""
import guard
from guard import ROOT, OUT, TMP, log

import json

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

D = guard.D_ROOT
SEED, NDRAW, NPLAC = 20161108, 10_000, 2000
ELECTION_WEEK, ELECTION_DAY = "2016-11-07", "2016-11-08"
PARTIAL = {"2015-12-28", "2016-12-26"}
LAGS = list(range(-3, 8))
BASE = (-10, -5)
K80 = norm.ppf(0.975) + norm.ppf(0.8)
SER = ["M1", "M2"]


def load_weekly():
    rows, comms = [], []
    for f in sorted((TMP / "work").glob("*/*/*.json")):
        r = json.loads(f.read_text())
        if "Q" not in r:
            continue
        rows.append({k: r.get(k) for k in ("series", "week_start", "tag", "Q", "Q_seed1", "null_mean", "null_sd", "excess", "z",
                                          "null_lo", "null_hi", "n_null", "n_null_graphs", "n_nodes", "n_edges", "n_replies", "n_communities",
                                          "largest_community", "largest_share", "ari", "nmi", "n_labelled_nodes")}
                    | {"n_null_graphs": r.get("n_null"), "partial": r["week_start"] in PARTIAL, **{f"drop_{k}": v for k, v in r.get("drops", {}).items()}})
        for c in r.get("top_communities", []):
            comms.append({"series": r["series"], "week_start": r["week_start"], "tag": r["tag"], **c})
    return pd.DataFrame(rows).sort_values(["series", "tag", "week_start"]), pd.DataFrame(comms)


def wide(wk, tag="full", col="excess"):
    d = wk[wk["tag"] == tag].pivot(index="week_start", columns="series", values=col)
    return d[~d.index.isin(PARTIAL)]


# ---------------------------------------------------------------- copied tests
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
    return es, pd.DataFrame(resp)


def global_correction(et, es):
    """Extends crossside_v2's global correction (its 154 rows per event set, read back) with the M1/M2 rows."""
    g0 = pd.read_csv(D / "crossside_v2" / "global_correction.csv")
    g0 = g0[["source", "series", "variant", "test", "p", "effect_sd"]]
    new = [pd.DataFrame({"source": "modularity weekly", "series": et["series"], "variant": et["variant"], "test": et["test"],
                         "p": et["p_main"], "effect_sd": et["effect_sd"]}),
           pd.DataFrame({"source": "modularity daily event study", "series": es["series"], "variant": es["variant"],
                         "test": "lag_" + es["lag_days"].astype(str), "p": es["p"], "effect_sd": es["effect_sd"]})]
    g = pd.concat([g0] + new, ignore_index=True)
    g["q_global"] = np.nan
    for v in ("all", "no_election"):
        m = g["variant"] == v
        g.loc[m, "q_global"] = bh(g.loc[m, "p"])
    g["n_tests_in_family"] = g.groupby("variant")["p"].transform("size")
    g["q_literal_156_bound"] = g["q_global"] * 156 / g["n_tests_in_family"]
    return g


# ---------------------------------------------------------------- relationships, reliability, sample rate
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


def relationships(series, refs):
    rows = []
    for s, y in series.items():
        for rn, r in refs.items():
            r = r.reindex(y.index)
            m = y.notna() & r.notna()
            dy, dr = y.diff(), r.diff()
            mm = dy.notna() & dr.notna()
            rows.append({"series": s, "reference": rn, "n_weeks": int(m.sum()), "spearman": float(spearmanr(y[m], r[m])[0]),
                         "same_direction_share_weekly_change": float((np.sign(dy[mm]) == np.sign(dr[mm])).mean()),
                         "spearman_weekly_change": float(spearmanr(dy[mm], dr[mm])[0])})
    return pd.DataFrame(rows)


def reliability(wk):
    tags = [t for t in ("full", "s20", "odd", "even") if (wk["tag"] == t).any()]
    Z = {}
    for t in tags:
        d = wide(wk, t)
        Z[t] = (d - d.mean()) / d.std(ddof=1)
    rows = []
    for name in SER:
        for sm in (1, 2, 4):
            for kind in ("level", "change"):
                def prep(z):
                    if name not in z:
                        return pd.Series(dtype=float)
                    x = z[name].reset_index(drop=True)
                    if sm > 1:
                        x = x.rolling(sm, center=True, min_periods=sm).mean()
                    return x.diff() if kind == "change" else x
                row = {"series": name, "smoothing_weeks": sm, "kind": kind}
                if "odd" in Z and "even" in Z:
                    a, b = prep(Z["odd"]), prep(Z["even"])
                    rs, n = spear(a, b)
                    rp = pearson(a, b)
                    row.update({"split_spearman": rs, "split_pearson": rp, "split_n": n, "sb_spearman": sb(rs), "sb_pearson": sb(rp),
                                "noise_share": 1 - sb(rp) if np.isfinite(sb(rp)) else np.nan})
                if "s20" in Z:
                    row.update({"full_vs_s20_spearman": spear(prep(Z["full"]), prep(Z["s20"]))[0],
                                "full_vs_s20_pearson": pearson(prep(Z["full"]), prep(Z["s20"]))})
                if kind == "change":
                    y = prep(Z["full"]).dropna().reset_index(drop=True)
                    e1 = y.diff().dropna()
                    row.update({"sd_change": float(y.std(ddof=1)), "mae_change0": float(y.abs().mean()),
                                "rmse_change0": float(np.sqrt((y ** 2).mean())), "mae_lastchange": float(e1.abs().mean()),
                                "rmse_lastchange": float(np.sqrt((e1 ** 2).mean())), "n_changes": int(len(y))})
                rows.append(row)
    return pd.DataFrame(rows)


def sample_rate(wk):
    L = ["# Sample-rate check (modularity)", "",
         "Mean weekly excess (Q seed-1 run minus null mean) over the 51 full weeks per sample: full, s20 (20% thread sample), s05 "
         "(5% thread sample). Pre-set rule as in crossside_v2: the size 'shrinks' if |mean s20| or |mean s05| is below half of |mean full|. "
         "No random-reply sample was run for modularity (not in the brief).", "",
         "| series | full | s20 | s05 | s20/full | s05/full | shrinks? | mean Q full / s20 / s05 | mean null full / s20 / s05 |", "|---|---|---|---|---|---|---|---|---|"]
    rows = []
    for s in SER:
        m = {t: wide(wk, t).get(s, pd.Series(dtype=float)).mean() for t in ("full", "s20", "s05")}
        q = {t: wide(wk, t, "Q").get(s, pd.Series(dtype=float)).mean() for t in m}
        nm = {t: wide(wk, t, "null_mean").get(s, pd.Series(dtype=float)).mean() for t in m}
        shrink = abs(m["s20"]) < 0.5 * abs(m["full"]) or abs(m["s05"]) < 0.5 * abs(m["full"])
        rows.append({"series": s, **{f"mean_excess_{t}": m[t] for t in m}, "shrinks": shrink})
        L.append(f"| {s} | {m['full']:.4f} | {m['s20']:.4f} | {m['s05']:.4f} | {m['s20'] / m['full']:.2f} | {m['s05'] / m['full']:.2f} | "
                 f"{'yes' if shrink else 'no'} | {q['full']:.3f} / {q['s20']:.3f} / {q['s05']:.3f} | {nm['full']:.3f} / {nm['s20']:.3f} / {nm['s05']:.3f} |")
    (OUT / "sample_rate_check.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- plots
def png_ok(path):
    import matplotlib.image as mpimg
    a = mpimg.imread(path)
    return {"file": path.name, "bytes": path.stat().st_size, "pixel_sd": float(np.std(a))}


def plots(wk, es, refs, T1, left):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    checks = []
    full = wk[(wk["tag"] == "full") & ~wk["partial"]]
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    for ax, s in zip(axes, SER):
        d = full[full["series"] == s].set_index("week_start")
        x = pd.to_datetime(d.index)
        for w in T1:
            ax.axvline(pd.Timestamp(w), color="#eda100", alpha=0.3, lw=6)
        ax.fill_between(x, d["null_lo"], d["null_hi"], color="#8a8984", alpha=0.35, lw=0, label="null Q, 95% of rewired graphs")
        ax.plot(x, d["null_mean"], color="#8a8984", lw=1)
        ax.plot(x, d["Q_seed1"], color="#2a78d6", lw=1.6, marker="o", ms=2.5, label="real Q (seed-1 run)")
        ax.set_title(("M1: label-free reply network (all users)" if s == "M1" else "M2: labelled-only subgraph")
                     + ". Higher Q = more clustered into separate groups", fontsize=9, loc="left")
        ax.set_ylabel("modularity Q", fontsize=8)
        ax.tick_params(labelsize=8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].legend(fontsize=7, frameon=False)
    axes[-1].set_xlabel("week (51 full weeks); orange = tier-1 weeks", fontsize=8)
    fig.tight_layout()
    p = OUT / "weekly_Q.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    checks.append(png_ok(p))

    ex = wide(wk)
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for w in T1:
        ax.axvline(pd.Timestamp(w), color="#eda100", alpha=0.3, lw=6)
    lines = [("M1 excess (label-free)", ex["M1"], "#2a78d6", 2.2), ("M2 excess (labelled-only)", ex["M2"], "#1baf7a", 1.4),
             ("GT1 excess (higher = more segregated)", refs["GT1 excess (variant b)"], "#0b0b0b", 1.4),
             ("GT2 vote gap excess (lower = cross-side scored lower)", refs["GT2 vote_gap_excess"], "#eb6834", 1.2)]
    for lab, y, c, lw in lines:
        y = y.reindex(ex.index)
        ax.plot(pd.to_datetime(ex.index), (y - y.mean()) / y.std(ddof=1), color=c, lw=lw, label=lab)
    ax.set_ylabel("z-score within series", fontsize=9)
    ax.legend(fontsize=7, frameon=False, ncol=2)
    ax.set_title("Modularity excess vs GT1 and GT2 vote (z-scored; orange = tier-1 weeks)", fontsize=10, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    p = OUT / "overlay_z.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    checks.append(png_ok(p))

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, s in zip(axes, SER):
        d = es[(es["series"] == s) & (es["variant"] == "all")].sort_values("lag_days")
        sd = d["series_sd"].iloc[0]
        ax.fill_between(d["lag_days"], d["placebo_lo"] / sd, d["placebo_hi"] / sd, color="#8a8984", alpha=0.3, lw=0, label="placebo 95%")
        ax.plot(d["lag_days"], d["response"] / sd, color="#2a78d6", marker="o", ms=3, lw=1.5, label="12 tier-1 events")
        ax.axvline(0, color="#eda100", lw=1.5)
        ax.axhline(0, color="#52514e", lw=0.8)
        ax.set_title(f"{s} excess, 3-day windows", fontsize=9, loc="left")
        ax.set_xlabel("day relative to event", fontsize=8)
        ax.tick_params(labelsize=8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("change vs days −10..−5 (series sd)", fontsize=8)
    axes[0].legend(fontsize=7, frameon=False)
    fig.tight_layout()
    p = OUT / "event_study.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    checks.append(png_ok(p))

    fig, axes = plt.subplots(1, 2, figsize=(7, 3.2))
    for ax, s in zip(axes, SER):
        y = ex[s]
        xx = left.reindex(y.index)
        ax.scatter(xx, y, s=12, color="#2a78d6")
        ax.set_title(f"{s} excess vs left share, rho = {spearmanr(xx, y, nan_policy='omit')[0]:+.2f}", fontsize=8, loc="left")
        ax.set_xlabel("left share of active labelled users", fontsize=8)
        ax.tick_params(labelsize=7)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("weekly excess Q", fontsize=8)
    fig.tight_layout()
    p = OUT / "scatter_left_share.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    checks.append(png_ok(p))
    return pd.DataFrame(checks)


# ---------------------------------------------------------------- driver
def run_analysis(safety):
    wk, comms = load_weekly()
    cols = ["series", "week_start", "tag", "Q", "Q_seed1", "null_mean", "null_sd", "excess", "z", "null_lo", "null_hi", "n_null",
            "n_nodes", "n_edges", "n_replies", "n_communities", "largest_community", "largest_share", "ari", "nmi",
            "n_labelled_nodes", "partial", "drop_rows_read", "drop_deleted_or_automoderator", "drop_self_replies"]
    wk.reindex(columns=cols).to_csv(OUT / "weekly_modularity.csv", index=False)
    comms.to_csv(OUT / "communities_top10.csv", index=False)
    ev = events_df()
    T1 = sorted(set(ev.loc[ev["tier"] == 1, "week_start"]))
    ex = wide(wk)
    series = {s: ex[s] for s in SER if s in ex}
    et = weekly_tests(series, T1, safety)
    et.to_csv(OUT / "event_tests.csv", index=False)
    late_june(series).to_csv(OUT / "late_june.csv", index=False)
    dw = []
    for f in sorted((TMP / "windows").glob("*/*.json")):
        r = json.loads(f.read_text())
        if "Q" in r:
            dw.append({k: r.get(k) for k in ("series", "center", "Q", "null_mean", "null_sd", "excess", "z", "n_nodes", "n_edges", "n_replies",
                                              "n_communities", "n_null")} | {"n_null_graphs": r.get("n_null")})
    dw = pd.DataFrame(dw).sort_values(["series", "center"])
    dw.to_csv(OUT / "daily_windows.csv", index=False)
    es, resp = event_study(dw, ev, safety)
    es.to_csv(OUT / "event_study.csv", index=False)
    resp.to_csv(OUT / "event_study_per_event.csv", index=False)
    g = global_correction(et, es)
    g.to_csv(OUT / "global_correction.csv", index=False)
    log(f"tests: weekly min p {et['p_main'].min():.4f}; daily min p {es['p'].min():.4f}; global n {g.groupby('variant').size().to_dict()}, "
        f"min q {g['q_global'].min():.3f}")
    v4 = pd.read_csv(D / "gt2_v4" / "weekly_v4.csv").set_index("week_start")
    v2 = pd.read_csv(D / "crossside_v2" / "weekly_v2.csv")
    v2f = v2[(v2["sample"] == "full") & (v2["null"] == "std")]
    a = v2f[v2f["series"] == "assort"].set_index("week_start")
    rc = pd.read_csv(D / "crossside_v2" / "regression_control.csv").set_index("week_start")
    gt1 = pd.read_csv(D / "gt1_review" / "variant_b_size.csv").set_index("week_start")["excess"]
    m1 = wk[(wk["series"] == "M1") & (wk["tag"] == "full")].set_index("week_start")
    left = a["n_users_L"] / a["n_users"]
    refs = {"GT1 excess (variant b)": gt1, "GT2 vote_gap_excess": v4["vote_gap_excess"], "GT2 dict_abs_gap_excess": v4["dict_abs_gap_excess"],
            "GT2 contro_abs_gap_excess": v4["contro_abs_gap_excess"], "crossside_v2 assort excess": a["excess"],
            "crossside_v2 share_cross excess": v2f[v2f["series"] == "share_cross"].set_index("week_start")["excess"],
            "crossside_v2 share_cross_resid": rc["share_cross_resid"], "composition: left_share": left,
            "composition: M1 replies (LCC)": m1["n_replies"].astype(float),
            "composition: active_authors": (v4["active_politics"] + v4["active_PoliticalDiscussion"]).astype(float),
            "composition: labelled replies": a["n_replies"].astype(float)}
    relationships(series, refs).to_csv(OUT / "relationships.csv", index=False)
    reliability(wk).to_csv(OUT / "reliability.csv", index=False)
    sample_rate(wk)
    log("relationships, reliability, sample-rate written")
    chk = plots(wk, es, refs, T1, left)
    chk.to_csv(OUT / "plot_checks.csv", index=False)
    log(f"plots {chk.to_dict('records')}")
