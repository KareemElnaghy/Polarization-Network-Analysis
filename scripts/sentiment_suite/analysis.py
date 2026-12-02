"""Behaviour of the sentiment series: relationships, event tests, late June, reliability, partial Spearman.

Test code is copied from scripts/crossside_v2/v2analysis.py (test1, jumps, test_jump, bh, late_june; same seed 20161108,
10,000 draws, tier-1 weeks of data/external/events/events_2016.csv, variants all / no_election (drop 2016-11-07)).
All on the 51 full weeks (2016-01-04 .. 2016-12-19), as every earlier GT job.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import ROOT, OUT, TMP, D_ROOT, log  # noqa: E402

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr, rankdata

from stages import MODELS, PARTIAL  # noqa: E402

SEED, NDRAW = 20161108, 10_000
ELECTION_WEEK = "2016-11-07"
K80 = norm.ppf(0.975) + norm.ppf(0.8)
RQ3 = Path(r"D:\analysis_v3\rq3_5pct\results\E3_weekly_scores_wide.csv")
FULL_WEEKS = [d.strftime("%Y-%m-%d") for d in pd.date_range("2016-01-04", "2016-12-19", freq="7D")]


# ------------------------------------------------------------------ inputs
def events_df():
    ev = pd.read_csv(ROOT / "data/external/events/events_2016.csv")
    ev["date_p"] = pd.to_datetime(ev["date"], errors="coerce")
    ws = pd.to_datetime(ev["week_start"], errors="coerce")
    derived = ws.isna()
    ws[derived] = ev.loc[derived, "date_p"] - pd.to_timedelta(ev.loc[derived, "date_p"].dt.dayofweek, unit="D")
    ev["week_start"] = ws.dt.strftime("%Y-%m-%d")
    return ev


FINAL = D_ROOT / "final"
GT_ROLE = {}   # column -> "role, family" (from manifest.json)


def final_series():
    """Declared series of the final ground-truth package (manifest.json 'series', every column in 'all_columns',
    values as delivered, no sign flips). Read-only; table sha256 checked against the manifest."""
    import hashlib
    out = {}
    if not (FINAL / "GROUND_TRUTHS.md").exists() or not (FINAL / "manifest.json").exists():
        return out, "final package not ready", None
    man = __import__("json").loads((FINAL / "manifest.json").read_text(encoding="utf-8"))
    tab = Path(man["table"]["file"])
    h = hashlib.sha256(tab.read_bytes()).hexdigest()
    if h != man["table"]["sha256"]:
        return out, f"table sha256 {h} != manifest {man['table']['sha256']}; package NOT used", h
    d = pd.read_csv(tab).set_index("week_start")
    for name, s in man["series"].items():
        for c in s.get("all_columns", [s["column"]]):
            if c in d.columns:
                out[c] = d[c].astype(float)
                GT_ROLE[c] = f"{s['role']}, {s['family']}" + ("" if c == s["column"] else " (sample variant)")
    return out, f"{len(out)} series columns from manifest version {man['version']}, table sha256 {h}", h


def references(gap_tables: dict):
    """Reference series on the 51 full weeks: final GT package (declared series), RQ III arms, composition."""
    refs, notes = {}, []
    v4 = pd.read_csv(D_ROOT / "gt2_v4" / "weekly_v4.csv").set_index("week_start")
    fs, note, h = final_series()
    notes.append(f"final package: {note}")
    if not fs:   # fall back to the source files of the package
        refs["gt2_vote_polarization"] = -v4["vote_gap_excess"]
        refs["gt2_dict_abs_excess"] = v4["dict_abs_gap_excess"]
        refs["gt2_dict_excess"] = v4["dict_gap_excess"]
        refs["gt2_contro_abs_excess"] = v4["contro_abs_gap_excess"]
        refs["gt1_excess"] = pd.read_csv(D_ROOT / "gt1_review" / "variant_b_size.csv").set_index("week_start")["excess"]
        notes.append("fallback: GT2 v4 / GT1 (b) source files used")
    refs.update(fs)
    if RQ3.exists():
        e3 = pd.read_csv(RQ3).set_index("week")
        for c in ("P_B[vader3]", "eig_rel[vader3]", "neg_share[vader3]", "P_B[vader_cont]", "neg_share[vader_cont]",
                  "P_B[llm_bin]", "neg_share[llm_bin]"):
            if c in e3.columns:
                refs[f"RQ III {c}"] = e3[c]
        notes.append("RQ III E3_weekly_scores_wide.csv read (read-only)")
    else:
        notes.append("RQ III weekly scores not found")
    comp = {}
    g = next(iter(gap_tables.values())).set_index("week_start")
    comp["composition: left share (labelled users)"] = g["left_share_users"]
    lv = pd.read_csv(OUT / "weekly_levels_vader.csv")
    lv = lv[(lv["subreddit"] == "all") & (lv["split"] == "full")].set_index("week_start")
    comp["composition: reply volume (5% sample)"] = lv["n_replies"].astype(float)
    comp["composition: active authors (politics + PD)"] = (v4["active_politics"] + v4["active_PoliticalDiscussion"]).astype(float)
    refs = {k: v.reindex(FULL_WEEKS) for k, v in refs.items()}
    comp = {k: v.reindex(FULL_WEEKS) for k, v in comp.items()}
    return refs, comp, notes


def sentiment_series(models):
    """name -> weekly series (51 full weeks) for every model that has outputs."""
    S, ODD, EVEN = {}, {}, {}
    for m in models:
        g = pd.read_csv(OUT / f"weekly_gap_{m}.csv").set_index("week_start")
        spec = MODELS[m]
        lg = pd.read_csv(TMP / f"gaps_long_{m}.csv")
        for (meas, sign, pol) in [spec["primary"]] + spec["secondary"]:
            S[pol] = g[pol]
            for split, D in (("odd", ODD), ("even", EVEN)):
                d = lg[(lg["split"] == split) & (lg["measure"] == meas)].set_index("week_start")
                D[pol] = sign * d["gap_excess"]
            nm = f"{meas} abs gap excess"
            pre = "" if meas == spec["primary"][0] else f"{meas}__"
            S[nm] = g[f"{pre}abs_gap_excess"]
            for split, D in (("odd", ODD), ("even", EVEN)):
                d = lg[(lg["split"] == split) & (lg["measure"] == meas)].set_index("week_start")
                D[nm] = d["abs_gap_excess"]
        fn = "weekly_levels_vader.csv" if m == "vader" else "weekly_levels_tox_roberta.csv"
        lv = pd.read_csv(OUT / fn)
        lv = lv[lv["subreddit"] == "all"]
        lvc = {"vader": ["vader_mean", "vader_neg"], "toxicity": ["tox_mean", "tox_high"],
               "roberta": ["rob_signed", "rob_neg"]}[m]
        for c in lvc:
            for split, D in (("full", S), ("odd", ODD), ("even", EVEN)):
                d = lv[lv["split"] == split].set_index("week_start")
                D[f"level: {c}"] = d[c]
    f = lambda D: {k: v.reindex(FULL_WEEKS) for k, v in D.items()}
    return f(S), f(ODD), f(EVEN)


# ------------------------------------------------------------------ tests (copied from crossside_v2)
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


def weekly_tests(series, T1, safety=None):
    rows = []
    for name, s0 in series.items():
        rng = np.random.default_rng(SEED)
        for variant in ("all", "no_election"):
            if safety is not None and not safety.wait_ok(f"event tests {name}"):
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


# ------------------------------------------------------------------ relationships / partial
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


def circ_p(y, r):
    """Two-sided circular-shift p for a Spearman (51 shifts of the reference; min p ~ 0.02)."""
    m = y.notna() & r.notna()
    if m.sum() < 10:
        return np.nan
    yy, rr = y.to_numpy(float), r.to_numpy(float)
    obs = abs(spear(yy, rr)[0])
    n = len(rr)
    vals = [abs(spear(yy, np.roll(rr, k))[0]) for k in range(n)]
    return float(np.mean(np.array(vals) >= obs - 1e-12))


def relationships(series, refs, comp, other=None):
    rows = []
    allref = list(refs.items()) + list(comp.items()) + list((other or {}).items())
    for s, y in series.items():
        for rn, r in allref:
            if rn == s:
                continue
            r = r.reindex(y.index)
            m = y.notna() & r.notna()
            dy, dr = y.diff(), r.diff()
            mm = dy.notna() & dr.notna()
            rho = float(spearmanr(y[m], r[m])[0]) if m.sum() >= 5 else np.nan
            rows.append({"series": s, "reference": rn, "reference_role": GT_ROLE.get(rn, ""), "n_weeks": int(m.sum()), "spearman": rho,
                         "p_circular_shift": circ_p(y, r),
                         "same_direction_share_weekly_change": float((np.sign(dy[mm]) == np.sign(dr[mm])).mean()) if mm.any() else np.nan,
                         "spearman_weekly_change": float(spearmanr(dy[mm], dr[mm])[0]) if mm.sum() >= 5 else np.nan})
    return pd.DataFrame(rows)


def partial_spearman(y, x, z):
    """Spearman of y and x controlling for z (ranks, residualised on z ranks)."""
    d = pd.concat([y, x, z], axis=1).dropna()
    if len(d) < 10:
        return np.nan, len(d)
    R = np.column_stack([rankdata(d.iloc[:, i]) for i in range(3)])
    Z = np.column_stack([np.ones(len(d)), R[:, 2]])
    res = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    return float(np.corrcoef(res(R[:, 0]), res(R[:, 1]))[0, 1]), len(d)


# ------------------------------------------------------------------ reliability
def reliability(S, ODD, EVEN):
    def z(x):
        return (x - x.mean()) / x.std(ddof=1)
    rows = []
    for name in S:
        if name not in ODD or name not in EVEN:
            continue
        for sm in (1, 2, 4):
            for kind in ("level", "change"):
                def prep(x):
                    x = z(x).reset_index(drop=True)
                    if sm > 1:
                        x = x.rolling(sm, center=True, min_periods=sm).mean()
                    return x.diff() if kind == "change" else x
                a, b = prep(ODD[name]), prep(EVEN[name])
                rs, n = spear(a, b)
                rp = pearson(a, b)
                row = {"series": name, "smoothing_weeks": sm, "kind": kind, "split_spearman": rs, "split_pearson": rp,
                       "split_n": n, "sb_spearman": sb(rs), "sb_pearson": sb(rp),
                       "noise_share": 1 - sb(rp) if np.isfinite(sb(rp)) else np.nan}
                if kind == "change":
                    y = prep(S[name]).dropna().reset_index(drop=True)
                    e1 = y.diff().dropna()
                    row.update({"sd_change_z": float(y.std(ddof=1)), "mae_persistence_z": float(y.abs().mean()),
                                "rmse_persistence_z": float(np.sqrt((y ** 2).mean())),
                                "mae_lastchange_z": float(e1.abs().mean()), "rmse_lastchange_z": float(np.sqrt((e1 ** 2).mean())),
                                "n_changes": int(len(y))})
                    # raw units too (unsmoothed only), for RQ IV
                    if sm == 1:
                        yr = S[name].reset_index(drop=True).diff().dropna()
                        row.update({"mae_persistence_raw": float(yr.abs().mean()),
                                    "rmse_persistence_raw": float(np.sqrt((yr ** 2).mean())),
                                    "sd_series_raw": float(S[name].std(ddof=1))})
                rows.append(row)
    return pd.DataFrame(rows)


def run(models, safety=None, tag=""):
    gap_tables = {m: pd.read_csv(OUT / f"weekly_gap_{m}.csv") for m in models}
    refs, comp, notes = references(gap_tables)
    for n in notes:
        log(f"analysis: {n}")
    (OUT / "analysis_meta.json").write_text(__import__("json").dumps(
        {"models": models, "notes": notes, "gt_roles": GT_ROLE, "weeks": "51 full weeks 2016-01-04..2016-12-19"}, indent=1),
        encoding="utf-8")
    S, ODD, EVEN = sentiment_series(models)
    ev = events_df()
    T1 = sorted(set(ev.loc[ev["tier"] == 1, "week_start"]))
    rel = relationships(S, refs, comp, other=S)
    rel.to_csv(OUT / "relationships.csv", index=False)
    et = weekly_tests(S, T1, safety)
    et.to_csv(OUT / "event_tests.csv", index=False)
    lj = late_june(S)
    lj.to_csv(OUT / "late_june.csv", index=False)
    rb = reliability(S, ODD, EVEN)
    rb.to_csv(OUT / "reliability.csv", index=False)
    pr = []
    if "toxicity" in models and "vader" in models:
        for tox in ("toxicity_polarization", "tox_high_polarization", "tox_mean abs gap excess"):
            for ctrl in ("vader_polarization", "vader_mean abs gap excess"):
                for ref in ("gt2_vote_polarization", "gt2_vote_polarization_s05", "gt2_dict_abs_excess", "gt2_dict_excess"):
                    if tox in S and ctrl in S and ref in refs:
                        r, n = partial_spearman(S[tox], refs[ref], S[ctrl])
                        pr.append({"series": tox, "reference": ref, "control": ctrl, "partial_spearman": r,
                                   "plain_spearman": spear(S[tox], refs[ref])[0],
                                   "control_vs_reference_spearman": spear(S[ctrl], refs[ref])[0],
                                   "series_vs_control_spearman": spear(S[tox], S[ctrl])[0], "n_weeks": n})
        pd.DataFrame(pr).to_csv(OUT / "partial_spearman.csv", index=False)
    log(f"analysis{tag} written: relationships {len(rel)}, event tests {len(et)}, reliability {len(rb)}, partial {len(pr)}")
    return {"refs": refs, "comp": comp, "S": S, "rel": rel, "et": et, "lj": lj, "rb": rb, "T1": T1, "notes": notes}
