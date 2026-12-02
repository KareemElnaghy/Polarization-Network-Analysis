"""C0 readout and C3/C4 analysis for the cross-side job. Event tests are copied from scripts/event_check/analysis.py (via
scripts/gt1_review/analyze.py): same seed, draws, events file, tier-1 weeks and 51-week calendar; a fresh rng per series.
Reliability follows scripts/gt2_v4/run.py stage_s7b (z of the weekly excess over the 51 full weeks within each sample;
centred rolling means of 2 and 4 weeks; level and week-to-week change; odd/even split by crc32(comment_id) parity with
Spearman-Brown; full vs 20%; persistence baselines on the full series).
"""
import guard
from guard import ROOT, OUT, TMP, log

import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from cslib import SERIES, WEIGHTINGS

V4 = guard.D_ROOT / "gt2_v4"
GT1R = guard.D_ROOT / "gt1_review"
SEED, NDRAW = 20161108, 10_000
ELECTION = "2016-11-07"
PARTIAL = {"2015-12-28", "2016-12-26"}
TAGS = ["full", "s20", "s05", "odd", "even"]
MAIN_SERIES = [s for s in SERIES]          # all are reported; reply_index is a linear transform of reply_share
LABEL = {"reply_share": "reply-level cross share E/(E+I)", "reply_index": "reply-level index (E-I)/(E+I)",
         "reply_share_politics": "reply-level cross share, r/politics", "reply_share_PD": "reply-level cross share, r/PoliticalDiscussion",
         "thread_eq": "per-thread cross share, equal weights", "thread_prop": "per-thread cross share, weight = labelled replies",
         "thread_sqrt": "per-thread cross share, weight = sqrt(replies)", "thread_cap": "per-thread cross share, weight capped at p95",
         "thread_eq_min2": "per-thread cross share, equal weights, threads >= 2 replies", "mixed_share": "share of threads with both sides present",
         "mixed_cross": "share of threads with >= 1 cross-side reply"}


# ---------------------------------------------------------------- loading
def load_cells():
    recs = []
    for tag in TAGS:
        for f in sorted((TMP / "work" / tag).glob("*.json")):
            recs.append(json.loads(f.read_text()))
    return recs


def weekly_long(recs):
    rows = []
    for r in recs:
        if "series" not in r:
            continue
        for k, v in r["series"].items():
            rows.append({"week_start": r["week_start"], "partial": r["week_start"] in PARTIAL, "sample": r["tag"], "series": k, **v,
                         "n_replies": r["n_replies"], "n_threads": r["detail"]["n_threads"],
                         "n_threads_min2": r["detail"]["n_threads_min2"], "n_users": r["n_users"], "n_users_L": r["n_users_L"],
                         "n_users_R": r["n_users_R"], "n_replies_politics": r["n_replies_politics"], "n_replies_PD": r["n_replies_PD"]})
    return pd.DataFrame(rows).sort_values(["sample", "series", "week_start"]).reset_index(drop=True)


def thread_table(recs, W):
    rows = []
    for r in recs:
        if r["tag"] != "full" or "series" not in r:
            continue
        d = r["detail"]
        for k in WEIGHTINGS:
            s = r["series"][f"thread_{k}"]
            rows.append({"week_start": r["week_start"], "partial": r["week_start"] in PARTIAL, "weighting": k, **s,
                         "share_top1": d[f"{k}_share_top1"], "share_top10": d[f"{k}_share_top10"],
                         "weight_top1": d[f"{k}_weight_top1"], "weight_top10": d[f"{k}_weight_top10"],
                         "replies_top1": d["replies_top1"], "replies_top10": d["replies_top10"], "cap95": d["cap95"],
                         "n_threads": d["n_threads"], "n_replies": r["n_replies"]})
    return pd.DataFrame(rows).sort_values(["weighting", "week_start"])


# ---------------------------------------------------------------- events (copied)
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


def event_table(series: dict, T1, safety, family):
    rows = []
    for name, s0 in series.items():
        rng = np.random.default_rng(SEED)
        for variant in ("all", "no_election"):
            if not safety.wait_ok(f"events {name}/{variant}"):
                continue
            s = s0.drop(index=ELECTION) if variant == "no_election" else s0
            evw = [w for w in T1 if w in s.index]
            base = dict(family=family, series=name, tier="tier1", variant=variant)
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


def late_june(series: dict):
    rows = []
    for name, s in series.items():
        z = (s - s.mean()) / s.std(ddof=1)
        j = jumps(s, 0) / s.std(ddof=1)
        rows.append({"series": name, "z_06-20": z["2016-06-20"], "z_06-27": z["2016-06-27"], "z_07-04": z["2016-07-04"],
                     "jump_06-27_sd": j["2016-06-27"], "rank_of_jump_most_negative": int((j.dropna() < j["2016-06-27"]).sum()) + 1,
                     "rank_of_jump_most_positive": int((j.dropna() > j["2016-06-27"]).sum()) + 1, "n_jumps": int(j.notna().sum()),
                     "mean_before": s[s.index < "2016-06-27"].mean(), "mean_from": s[s.index >= "2016-06-27"].mean(),
                     "shift_sd": (s[s.index >= "2016-06-27"].mean() - s[s.index < "2016-06-27"].mean()) / s.std(ddof=1)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- reliability (as gt2_v4 stage_s7b)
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


def zframe(wl, tag):
    d = wl[wl["sample"] == tag].pivot(index="week_start", columns="series", values="excess")
    d = d[~d.index.isin(PARTIAL)]
    return (d - d.mean()) / d.std(ddof=1)


def reliability(wl):
    Z = {t: zframe(wl, t) for t in ("full", "s20", "odd", "even")}
    rows = []
    for name in SERIES:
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
                row = {"source": "crossside", "series": name, "smoothing_weeks": sm, "kind": kind, "split_spearman": rs,
                       "split_pearson": rp, "split_n": n, "sb_spearman": sb(rs), "sb_pearson": sb(rp),
                       "noise_share": 1 - sb(rp) if np.isfinite(sb(rp)) else np.nan,
                       "full_vs_s20_spearman": spear(prep(Z["full"]), prep(Z["s20"]))[0],
                       "full_vs_s20_pearson": pearson(prep(Z["full"]), prep(Z["s20"]))}
                if kind == "change":
                    y = prep(Z["full"]).dropna().reset_index(drop=True)
                    e1 = y.diff().dropna()
                    row.update({"sd_change": float(y.std(ddof=1)), "mae_change0": float(y.abs().mean()),
                                "rmse_change0": float(np.sqrt((y ** 2).mean())), "mae_lastchange": float(e1.abs().mean()),
                                "rmse_lastchange": float(np.sqrt((e1 ** 2).mean())), "n_changes": int(len(y))})
                rows.append(row)
    out = pd.DataFrame(rows)
    v4 = pd.read_csv(V4 / "reliability.csv")
    v4.insert(0, "source", "gt2_v4 (copied from D:/SNA_gt/gt2_v4/reliability.csv)")
    return pd.concat([out, v4], ignore_index=True)


# ---------------------------------------------------------------- C0 readout
def c0(safety, T1):
    w = pd.read_csv(V4 / "weekly_v4.csv").set_index("week_start")
    w20 = pd.read_csv(V4 / "weekly_v4_s20.csv").set_index("week_start")
    rel = pd.read_csv(V4 / "reliability.csv")
    full51 = [x for x in w.index if x not in PARTIAL]
    f = w.loc[full51]
    L = ["# Controversy abs_gap readout (from D:\\SNA_gt\\gt2_v4\\, no new computation except the event tests)", ""]
    ca = f["contro_abs_gap_excess"]
    cz = f["contro_abs_gap_z"]
    L += ["## (a) Controversy flag, absolute gap", "",
          "abs_gap = (|half_L| + |half_R|) / 2, half_L = L->R minus L->L, half_R = R->L minus R->R (share of replies flagged "
          "controversial). It is always >= 0, so it measures *how differently* each side treats the other side, without direction. "
          "The null is the same quantity under shuffled labels, so the excess removes the positive bias an absolute value has.", "",
          f"- Mean weekly excess (51 full weeks): {ca.mean():.5f} (raw abs_gap mean {f['contro_abs_gap'].mean():.5f}, null mean "
          f"{f['contro_abs_gap_null_mean'].mean():.5f}).",
          f"- Weeks outside the null band (z > 2): {int((cz > 2).sum())} of 51; z < -2: {int((cz < -2).sum())}.",
          f"- Signed controversy gap: mean excess {f['contro_gap_excess'].mean():.5f}; z > 2 in {int((f['contro_gap_z'] > 2).sum())}, "
          f"z < -2 in {int((f['contro_gap_z'] < -2).sum())} weeks. The halves cancel: half_L mean excess "
          f"{f['contro_half_L_excess'].mean():.5f}, half_R {f['contro_half_R_excess'].mean():.5f}; opposite signs in "
          f"{int((np.sign(f['contro_half_L']) != np.sign(f['contro_half_R'])).sum())} of 51 weeks.",
          f"- Spearman (51 weeks) of contro_abs excess with: dict gap excess {spearmanr(ca, f['dict_gap_excess'])[0]:.3f}, "
          f"dict abs excess {spearmanr(ca, f['dict_abs_gap_excess'])[0]:.3f}, vote gap excess {spearmanr(ca, f['vote_gap_excess'])[0]:.3f}, "
          f"vote abs excess {spearmanr(ca, f['vote_abs_gap_excess'])[0]:.3f}, signed contro gap excess "
          f"{spearmanr(ca, f['contro_gap_excess'])[0]:.3f}.", ""]
    # (b) reliability
    L += ["## (b) Reliability per measure (from reliability.csv; split-half = odd/even replies, Spearman-Brown corrected; "
          "full vs 20% is not independent)", "",
          "| series | level SB | level full-vs-20% | change SB | change full-vs-20% | 2-wk level SB | 2-wk change SB | 4-wk level SB | 4-wk change SB |",
          "|---|---|---|---|---|---|---|---|---|"]
    g = rel.set_index(["series", "smoothing_weeks", "kind"])
    for s in ["z_dict_gap", "z_dict_abs", "z_contro_gap", "z_contro_abs", "z_vote_gap_aligned", "z_vote_abs"]:
        def v(sm, k, c):
            return g.loc[(s, sm, k), c]
        L.append(f"| {s} | {v(1,'level','sb_spearman'):.3f} | {v(1,'level','full_vs_s20_spearman'):.3f} | "
                 f"{v(1,'change','sb_spearman'):.3f} | {v(1,'change','full_vs_s20_spearman'):.3f} | {v(2,'level','sb_spearman'):.3f} | "
                 f"{v(2,'change','sb_spearman'):.3f} | {v(4,'level','sb_spearman'):.3f} | {v(4,'change','sb_spearman'):.3f} |")
    lev = g.xs((1, "level"), level=(1, 2))["sb_spearman"]
    lev = lev[[i for i in lev.index if i.startswith("z_")]].sort_values(ascending=False)
    L += ["", f"Most reliable weekly level (Spearman-Brown, split-half): {lev.index[0]} ({lev.iloc[0]:.3f}), then {lev.index[1]} "
          f"({lev.iloc[1]:.3f}); least: {lev.index[-1]} ({lev.iloc[-1]:.3f}).", ""]
    # (c) events on abs series (not in the earlier events check, which tested the signed v3 excess only)
    ser = {f"{m}_abs_gap_excess": f[f"{m}_abs_gap_excess"] for m in ("dict", "contro", "vote")}
    ser.update({f"{m}_gap_excess (signed, reference)": f[f"{m}_gap_excess"] for m in ("dict", "contro", "vote")})
    et = event_table(ser, T1, safety, "C0_gt2_v4")
    lj = late_june(ser)
    L += ["## (c) Tier-1 event reaction of the abs series", "",
          "The earlier events check (results/event_check) tested the signed v3 excess series only, so the same tests were run here "
          "on the abs series (signed series rerun as a reference; they should match the earlier results).", "",
          "| series | variant | T1 diff (sd) | p circ | p rand | jump t (sd), p | jump t+1 (sd), p | BH q (1/2/3) |", "|---|---|---|---|---|---|---|---|"]
    for (name, var), d in et.groupby(["series", "variant"], sort=False):
        d = d.set_index("test")
        L.append(f"| {name} | {var} | {d.loc['1_mean_diff','effect_sd']:+.2f} | {d.loc['1_mean_diff','p_circular']:.3f} | "
                 f"{d.loc['1_mean_diff','p_random']:.3f} | {d.loc['2_jump_t','effect_sd']:+.2f}, {d.loc['2_jump_t','p_placebo']:.3f} | "
                 f"{d.loc['3_jump_t+1','effect_sd']:+.2f}, {d.loc['3_jump_t+1','p_placebo']:.3f} | "
                 + "/".join(f"{x:.2f}" for x in d["bh_q"]) + " |")
    L += ["", "Week of 2016-06-27:", "", "| series | z 06-20 | z 06-27 | z 07-04 | jump (sd) | rank (most negative) |", "|---|---|---|---|---|---|"]
    for _, r in lj.iterrows():
        L.append(f"| {r['series']} | {r['z_06-20']:+.2f} | {r['z_06-27']:+.2f} | {r['z_07-04']:+.2f} | {r['jump_06-27_sd']:+.2f} | "
                 f"{r['rank_of_jump_most_negative']} of {r['n_jumps']} |")
    (OUT / "controversy_abs_readout.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    lj.insert(0, "family", "C0_gt2_v4")
    return et, lj


# ---------------------------------------------------------------- C3 relationships and volume
def partial_spearman(y, x, controls):
    d = pd.concat([y, x] + controls, axis=1).dropna().rank()
    if len(d) < 8:
        return np.nan
    C = np.column_stack([np.ones(len(d))] + [d.iloc[:, i].to_numpy() for i in range(2, d.shape[1])])
    def res(v):
        beta = np.linalg.lstsq(C, v, rcond=None)[0]
        return v - C @ beta
    return float(np.corrcoef(res(d.iloc[:, 0].to_numpy()), res(d.iloc[:, 1].to_numpy()))[0, 1])


def relationships(wl):
    full = wl[wl["sample"] == "full"]
    ex = full.pivot(index="week_start", columns="series", values="excess")
    full51 = [w for w in ex.index if w not in PARTIAL]
    ex = ex.loc[full51]
    w = pd.read_csv(V4 / "weekly_v4.csv").set_index("week_start").loc[full51]
    gt1 = pd.read_csv(GT1R / "variant_b_size.csv").set_index("week_start")["excess"].reindex(full51)
    refs = {"gt1_excess (GT1, variant b)": gt1, "gt2 vote_gap_excess": w["vote_gap_excess"],
            "gt2 dict_gap_excess": w["dict_gap_excess"], "gt2 contro_abs_gap_excess": w["contro_abs_gap_excess"]}
    vol = full[full["series"] == "reply_share"].set_index("week_start").loc[full51]
    vols = {"n_replies (labelled unit)": vol["n_replies"].astype(float),
            "active_authors (politics + PoliticalDiscussion)": (w["active_politics"] + w["active_PoliticalDiscussion"]).astype(float),
            "n_labelled_users": vol["n_users"].astype(float), "left_user_share": vol["n_users_L"] / vol["n_users"]}
    controls = [vols["n_replies (labelled unit)"], vols["active_authors (politics + PoliticalDiscussion)"]]
    rows = []
    for s in SERIES:
        y = ex[s]
        for rn, r in list(refs.items()) + list(vols.items()):
            m = y.notna() & r.notna()
            dy, dr = y.diff(), r.diff()
            mm = dy.notna() & dr.notna()
            row = {"series": s, "reference": rn, "kind": "ground truth" if rn in refs else "volume / composition",
                   "n_weeks": int(m.sum()), "spearman": float(spearmanr(y[m], r[m])[0]),
                   "same_direction_share_weekly_change": float((np.sign(dy[mm]) == np.sign(dr[mm])).mean()),
                   "spearman_weekly_change": float(spearmanr(dy[mm], dr[mm])[0])}
            if rn in refs:
                row["partial_spearman_given_volume"] = partial_spearman(y, r, controls)
            rows.append(row)
    return pd.DataFrame(rows), vols, refs


# ---------------------------------------------------------------- plots
def png_ok(path):
    import matplotlib.image as mpimg
    a = mpimg.imread(path)
    return {"file": path.name, "bytes": path.stat().st_size, "pixel_sd": float(np.std(a))}


def plots(wl, refs, T1):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    full = wl[(wl["sample"] == "full") & ~wl["partial"]]
    checks = []

    def panel(ax, s, title):
        d = full[full["series"] == s].set_index("week_start")
        x = pd.to_datetime(d.index)
        for w in T1:
            ax.axvline(pd.Timestamp(w), color="#eda100", alpha=0.3, lw=6)
        ax.axvline(pd.Timestamp("2016-06-27"), color="#8a8984", ls="--", lw=1)
        ax.fill_between(x, -2 * d["null_sd"], 2 * d["null_sd"], color="#8a8984", alpha=0.25, lw=0, label="null band (±2 sd)")
        ax.fill_between(x, d["band_lo"] - d["null_mean"], d["band_hi"] - d["null_mean"], color="#2a78d6", alpha=0.2, lw=0,
                        label="user bootstrap 95%")
        ax.plot(x, d["excess"], color="#2a78d6", lw=1.6, marker="o", ms=2.5, label="excess (real − null mean)")
        ax.axhline(0, color="#52514e", lw=0.8)
        ax.set_title(title, fontsize=9, loc="left")
        ax.set_ylabel("excess", fontsize=8)
        ax.tick_params(labelsize=8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)

    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for ax, s in zip(axes, ["reply_share", "reply_share_politics", "reply_share_PD"]):
        panel(ax, s, LABEL[s])
    axes[0].legend(fontsize=7, frameon=False, ncol=3)
    axes[-1].set_xlabel("week (51 full weeks). Positive excess = more cross-side replies than shuffled labels predict; "
                        "orange = tier-1 weeks; dashed = 2016-06-27", fontsize=8)
    fig.tight_layout()
    p = OUT / "reply_level.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    checks.append(png_ok(p))

    names = ["thread_eq", "thread_prop", "thread_sqrt", "thread_cap", "mixed_share"]
    fig, axes = plt.subplots(len(names), 1, figsize=(11, 2.2 * len(names)), sharex=True)
    for ax, s in zip(axes, names):
        panel(ax, s, LABEL[s])
    axes[0].legend(fontsize=7, frameon=False, ncol=3)
    axes[-1].set_xlabel("week (51 full weeks). Positive excess = more mixing across sides than shuffled labels predict; "
                        "orange = tier-1 weeks; dashed = 2016-06-27", fontsize=8)
    fig.tight_layout()
    p = OUT / "thread_level.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    checks.append(png_ok(p))

    ex = full.pivot(index="week_start", columns="series", values="excess")
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for w in T1:
        ax.axvline(pd.Timestamp(w), color="#eda100", alpha=0.3, lw=6)
    ax.axvline(pd.Timestamp("2016-06-27"), color="#8a8984", ls="--", lw=1)
    lines = [("reply_share excess", ex["reply_share"], "#2a78d6", 2.2), ("thread_eq excess", ex["thread_eq"], "#1baf7a", 1.3),
             ("GT1 excess (segregation; higher = more separated)", refs["gt1_excess (GT1, variant b)"], "#0b0b0b", 1.6),
             ("GT2 vote gap excess (lower = cross-side replies scored lower)", refs["gt2 vote_gap_excess"], "#eb6834", 1.3)]
    for lab, y, c, lw in lines:
        y = y.reindex(ex.index)
        ax.plot(pd.to_datetime(ex.index), (y - y.mean()) / y.std(ddof=1), color=c, lw=lw, label=lab)
    ax.set_ylabel("z-score within series", fontsize=9)
    ax.legend(fontsize=7, frameon=False, ncol=2)
    ax.set_title("Cross-side reply share vs GT1 and GT2 vote (z-scored; orange = tier-1 weeks)", fontsize=10, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    p = OUT / "overlay_z.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    checks.append(png_ok(p))
    return pd.DataFrame(checks)


# ---------------------------------------------------------------- driver
def run_c0(safety):
    T1 = events()
    et, lj = c0(safety, T1)
    et.to_csv(TMP / "c0_events.csv", index=False)
    lj.to_csv(TMP / "c0_late_june.csv", index=False)
    log("C0 readout written")


def run_c3c4(safety):
    T1 = events()
    recs = load_cells()
    wl = weekly_long(recs)
    main = wl[wl["sample"].isin(["full", "s20", "s05"])]
    cols = ["week_start", "sample", "series", "real", "null_mean", "null_sd", "excess", "z", "band_lo", "band_hi", "outside_null",
            "n_replies", "n_threads", "partial", "n_threads_min2", "n_users", "n_users_L", "n_users_R", "n_replies_politics", "n_replies_PD"]
    main[cols].to_csv(OUT / "weekly_crossside.csv", index=False)
    wl[wl["sample"].isin(["odd", "even"])][cols].to_csv(OUT / "weekly_crossside_halves.csv", index=False)
    thread_table(recs, WEIGHTINGS).to_csv(OUT / "thread_weights.csv", index=False)
    log(f"weekly tables: {len(main)} rows")
    full = wl[(wl["sample"] == "full") & ~wl["partial"]]
    ex = full.pivot(index="week_start", columns="series", values="excess")
    ser = {f"{s} excess": ex[s] for s in SERIES}
    et = event_table(ser, T1, safety, "crossside")
    c0e = pd.read_csv(TMP / "c0_events.csv") if (TMP / "c0_events.csv").exists() else pd.DataFrame()
    pd.concat([et, c0e], ignore_index=True).to_csv(OUT / "event_tests.csv", index=False)
    lj = late_june(ser)
    lj.insert(0, "family", "crossside")
    c0l = pd.read_csv(TMP / "c0_late_june.csv") if (TMP / "c0_late_june.csv").exists() else pd.DataFrame()
    pd.concat([lj, c0l], ignore_index=True).to_csv(OUT / "late_june.csv", index=False)
    log("event tests written")
    rel, vols, refs = relationships(wl)
    rel.to_csv(OUT / "relationships.csv", index=False)
    reliability(wl).to_csv(OUT / "reliability_all.csv", index=False)
    log("relationships and reliability written")
    chk = plots(wl, refs, T1)
    chk.to_csv(OUT / "plot_checks.csv", index=False)
    log(f"plots: {chk.to_dict('records')}")
