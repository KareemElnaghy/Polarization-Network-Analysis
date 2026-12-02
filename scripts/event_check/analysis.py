"""Events check: tests 1-6 + late-June numbers. Weekly series only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, OUT, log, resources_ok, PRIORITY  # noqa: E402

import json
import traceback

import numpy as np
import pandas as pd

log(f"priority: {PRIORITY}")
SEED, NDRAW = 20161108, 10_000
ELECTION = "2016-11-07"
PARTIAL = {"2015-12-28", "2016-12-26"}
info = json.loads((OUT / "fix_info.json").read_text())

# ---------------- inputs ----------------
v3 = pd.read_csv(ROOT / "results/gt2_v3/weekly.csv",
                 usecols=["week_start", "partial"] + [f"{m}_{k}" for m in ("dict", "contro", "vote") for k in ("excess", "overall")])
v3 = v3[~v3["week_start"].isin(PARTIAL)].copy()
weeks = sorted(v3["week_start"])
assert len(weeks) == 51, len(weeks)
expect = [d.strftime("%Y-%m-%d") for d in pd.date_range("2016-01-04", "2016-12-19", freq="7D")]
assert weeks == expect, "week calendar is not the 51 consecutive Mondays"
cal = pd.DataFrame(index=weeks)
cal = cal.join(v3.set_index("week_start").drop(columns="partial"))

SERIES = {}  # name -> (column, role, label)
if info.get("gt1_used"):
    gt = pd.read_csv(ROOT / info["gt1_used"], usecols=["week_start", "gt1_excess", "gt2"]).set_index("week_start")
    cal = cal.join(gt.rename(columns={"gt2": "gt2_old"}))
    SERIES["gt1_excess"] = ("main", "GT1 (gt1_excess)")
    SERIES["gt2_old"] = ("main", "old GT2 (transfer phrase, gt2)")
else:
    log("GT1 / old GT2 skipped (no usable file)")
for m in ("dict", "contro", "vote"):
    SERIES[f"{m}_excess"] = ("main", f"GT2 v3 {m}_excess")
for m in ("dict", "contro", "vote"):
    SERIES[f"{m}_overall"] = ("context", f"context: {m}_overall")

ev = pd.read_csv(ROOT / "data/external/events/events_2016.csv")
ev["date_p"] = pd.to_datetime(ev["date"], errors="coerce")
ws = pd.to_datetime(ev["week_start"], errors="coerce")
derived = ws.isna()
ws[derived] = ev.loc[derived, "date_p"] - pd.to_timedelta(ev.loc[derived, "date_p"].dt.dayofweek, unit="D")
ev["week_start"] = ws.dt.strftime("%Y-%m-%d")
bad_monday = int((ws.dt.dayofweek != 0).sum())
log(f"events: {len(ev)} rows; week_start derived for {int(derived.sum())}; non-Monday week_start {bad_monday}")
log("tier counts: " + ev["tier"].value_counts().sort_index().to_dict().__repr__())
T1 = sorted(set(ev.loc[ev["tier"] == 1, "week_start"]))
T2 = sorted(set(ev.loc[ev["tier"] == 2, "week_start"]) - set(T1))
out_cal = sorted(set(ev["week_start"]) - set(weeks))
log(f"tier-1: {int((ev['tier']==1).sum())} events in {len(T1)} weeks: {T1}")
log(f"tier-2 (no tier-1 that week): {len(T2)} weeks: {T2}")
log(f"event weeks outside the 51-week calendar: {out_cal}")

rng = np.random.default_rng(SEED)


# ---------------- helpers ----------------
def series_values(name, drop_election=False):
    """Values on the (possibly reduced) calendar; NaN weeks dropped for test 1."""
    s = cal[name].copy()
    if drop_election:
        s = s.drop(index=ELECTION)
    return s


def test1(s, ev_weeks):
    s = s.dropna()
    wk = list(s.index)
    x = s.to_numpy()
    mask = np.isin(wk, ev_weeks)
    m, n = int(mask.sum()), len(x)
    obs = x[mask].mean() - x[~mask].mean()
    sd = x.std(ddof=1)
    # (i) circular shifts on this series' calendar: n placements (incl. the real one)
    shifts = np.stack([np.roll(mask, k) for k in range(n)])
    d_c = (shifts * x).sum(1) / m - ((~shifts) * x).sum(1) / (n - m)
    p_circ = float(np.mean(np.abs(d_c) >= np.abs(obs) - 1e-15))
    # (ii) random placements of m distinct weeks
    idx = np.argsort(rng.random((NDRAW, n)), axis=1)[:, :m]
    sel = x[idx].sum(1)
    d_r = sel / m - (x.sum() - sel) / (n - m)
    p_rand = float((1 + np.sum(np.abs(d_r) >= np.abs(obs) - 1e-15)) / (NDRAW + 1))
    return dict(n_weeks=n, n_event_weeks=m, n_comparison=n - m, effect=obs, effect_sd=obs / sd,
                p_circular=p_circ, n_circular=n, p_random=p_rand, direction="up" if obs > 0 else "down")


def jumps(s, lag=0):
    """jump at position t: value(t+lag) - mean(value(t-2), value(t-1)), on the calendar of s (NaN kept)."""
    x = s.to_numpy(dtype=float)
    out = np.full(len(x), np.nan)
    for t in range(2, len(x) - lag):
        out[t] = x[t + lag] - (x[t - 2] + x[t - 1]) / 2
    return pd.Series(out, index=s.index)


def test_jump(s, ev_weeks, excl_weeks, lag=0):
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
    c = pool.mean()  # expected value of a draw
    p = float((1 + np.sum(np.abs(draws - c) >= np.abs(obs - c) - 1e-15)) / (NDRAW + 1))
    rank = float(np.mean(draws < obs))
    return dict(n_weeks=int(s.notna().sum()), n_event_weeks=m, n_placebo=len(pool), effect=obs, effect_sd=obs / sd,
                p_placebo=p, rank_pct=rank, placebo_mean=c, placebo_median=float(np.median(pool)),
                placebo_sd=float(pool.std(ddof=1)), placebo_iqr=float(np.subtract(*np.percentile(pool, [75, 25]))),
                n_up=int((ev_j > 0).sum()), direction="up" if obs > 0 else "down")


# ---------------- tests ----------------
rows = []
for name, (role, label) in SERIES.items():
    for variant in ("all", "no_election"):
        drop = variant == "no_election"
        s = series_values(name, drop)
        for tier, evw, excl in (("tier1", T1, T1), ("tier2", T2, set(T1) | set(T2))):
            if drop and tier == "tier2":
                continue  # robustness asked for tests 1 and 2 only (tier 1)
            evw = [w for w in evw if w in s.index]
            base = dict(series=name, role=role, tier=tier, variant=variant)
            for test, fn in (("1_mean_diff", lambda: test1(s, evw)),
                             ("2_jump_t", lambda: test_jump(s, evw, excl, 0)),
                             ("3_jump_t+1", lambda: test_jump(s, evw, excl, 1))):
                if drop and test == "3_jump_t+1":
                    continue
                try:
                    if not resources_ok(f"{name}/{tier}/{variant}/{test}"):
                        continue
                    rows.append({**base, "test": test, **fn()})
                except Exception:
                    log(f"ERROR {name} {tier} {variant} {test}\n{traceback.format_exc()}")
res = pd.DataFrame(rows)

# BH over the main family: main series x tier-1 x all weeks x tests 1 (random p), 2, 3
res["p_main"] = res["p_random"].fillna(res["p_placebo"])
fam = (res["role"] == "main") & (res["tier"] == "tier1") & (res["variant"] == "all")
p = res.loc[fam, "p_main"].to_numpy()
order = np.argsort(p)
q = np.empty_like(p)
q[order] = np.minimum.accumulate((p[order] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
res["bh_q"] = np.nan
res.loc[fam, "bh_q"] = np.minimum(q, 1)
log(f"BH family size: {int(fam.sum())}")
res.to_csv(OUT / "test_results.csv", index=False)

# ---------------- per-event jumps (test 6) ----------------
pe = []
for name in SERIES:
    s = cal[name]
    sd = s.std(ddof=1)
    j0, j1 = jumps(s, 0), jumps(s, 1)
    for _, e in ev.iterrows():
        w = e["week_start"]
        pe.append(dict(event_id=e["event_id"], name=e["name"], date=e["date"], week_start=w, category=e["category"],
                       tier=e["tier"], side=e["side"], series=name,
                       jump_t=j0.get(w, np.nan), jump_t1=j1.get(w, np.nan),
                       jump_t_sd=j0.get(w, np.nan) / sd, jump_t1_sd=j1.get(w, np.nan) / sd))
pe = pd.DataFrame(pe)
pe.to_csv(OUT / "per_event_jumps.csv", index=False)

# ---------------- markdown tables for the report ----------------
L = []
fmt = lambda v, f="{:.3g}": "" if pd.isna(v) else f.format(v)
L.append("## Main table\n")
L.append("| series | role | T1 diff (sd) | p circ | p rand | T1 jump t (sd), p | T1 jump t+1 (sd), p | T2 diff (sd), p rand | T2 jump t (sd), p | T2 jump t+1 (sd), p | no-elec diff (sd), p rand | no-elec jump t (sd), p | BH q (t1 tests 1/2/3) |")
L.append("|" + "---|" * 13)
g = res.set_index(["series", "tier", "variant", "test"])
for name, (role, _) in SERIES.items():
    def r(t, v, te):
        try:
            return g.loc[(name, t, v, te)]
        except KeyError:
            return None
    a, b, c = r("tier1", "all", "1_mean_diff"), r("tier1", "all", "2_jump_t"), r("tier1", "all", "3_jump_t+1")
    d, e2, f2 = r("tier2", "all", "1_mean_diff"), r("tier2", "all", "2_jump_t"), r("tier2", "all", "3_jump_t+1")
    h, i = r("tier1", "no_election", "1_mean_diff"), r("tier1", "no_election", "2_jump_t")
    sp = lambda x, pc: "n/a" if x is None else f"{x['effect_sd']:+.2f}, p={x[pc]:.3f}"
    L.append(f"| {name} | {role} | {a['effect_sd']:+.2f} | {a['p_circular']:.3f} | {a['p_random']:.3f} | {sp(b,'p_placebo')} | "
             f"{sp(c,'p_placebo')} | {sp(d,'p_random')} | {sp(e2,'p_placebo')} | {sp(f2,'p_placebo')} | "
             f"{sp(h,'p_random')} | {sp(i,'p_placebo')} | "
             + "/".join(fmt(x["bh_q"], "{:.2f}") for x in (a, b, c)) + " |")

L.append("\n## Tier-1 jumps per event (sd units, jump at t; t+1 values are in per_event_jumps.csv)\n")
t1 = pe[pe["tier"] == 1].pivot_table(index=["week_start", "name"], columns="series", values="jump_t_sd", sort=True)
L.append("| week | event | " + " | ".join(SERIES) + " |")
L.append("|" + "---|" * (2 + len(SERIES)))
for (w, n), r_ in t1.iterrows():
    L.append(f"| {w} | {n[:45]} | " + " | ".join(fmt(r_.get(s), "{:+.2f}") for s in SERIES) + " |")

L.append("\n## Mean jump at t by category (sd units; n = events, all tiers)\n")
cat = pe.groupby(["category", "series"])["jump_t_sd"].mean().unstack()
cn = pe[pe["series"] == next(iter(SERIES))].groupby("category")["jump_t_sd"].count()
L.append("| category | n | " + " | ".join(SERIES) + " |")
L.append("|" + "---|" * (2 + len(SERIES)))
for c_, r_ in cat.iterrows():
    L.append(f"| {c_} | {cn[c_]} | " + " | ".join(fmt(r_.get(s), "{:+.2f}") for s in SERIES) + " |")

L.append("\n## Mean jump at t by side (sd units; all tiers)\n")
sd_ = pe.groupby(["side", "series"])["jump_t_sd"].mean().unstack()
sn = pe[pe["series"] == next(iter(SERIES))].groupby("side")["jump_t_sd"].count()
L.append("| side | n | " + " | ".join(SERIES) + " |")
L.append("|" + "---|" * (2 + len(SERIES)))
for c_, r_ in sd_.iterrows():
    L.append(f"| {c_} | {sn[c_]} | " + " | ".join(fmt(r_.get(s), "{:+.2f}") for s in SERIES) + " |")

# late June: week 2016-06-27
L.append("\n## Week of 2016-06-27\n")
L.append("| series | z(06-20) | z(06-27) | z(07-04) | jump at 06-27 (sd) | rank of that jump among 49 weeks (1 = most negative) |")
L.append("|---|---|---|---|---|---|")
for name in SERIES:
    s = cal[name]; z = (s - s.mean()) / s.std(ddof=1)
    j = jumps(s, 0) / s.std(ddof=1)
    rk = int((j.dropna() < j["2016-06-27"]).sum()) + 1
    L.append(f"| {name} | {z['2016-06-20']:+.2f} | {z['2016-06-27']:+.2f} | {z['2016-07-04']:+.2f} | {j['2016-06-27']:+.2f} | {rk} of {int(j.notna().sum())} |")
win = ev[(ev["week_start"] >= "2016-05-23") & (ev["week_start"] <= "2016-07-25")][["week_start", "date", "name", "category", "tier"]]
L.append("\nEvents in the CSV between 2016-05-23 and 2016-07-25:\n")
for _, e in win.sort_values("date").iterrows():
    L.append(f"- {e['week_start']} ({e['date']}, tier {e['tier']}, {e['category']}): {e['name']}")
L.append(f"\nCSV events with week_start 2016-06-27: {int((ev['week_start']=='2016-06-27').sum())}")

L.append("\n## Log\n")
L += ["- " + x for x in [l for l in __import__('_common').LOG]]
(OUT / "analysis_tables.md").write_text("\n".join(L) + "\n", encoding="utf-8")
log("done")
