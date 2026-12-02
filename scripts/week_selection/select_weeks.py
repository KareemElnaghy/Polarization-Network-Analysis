"""Rate the 2016 weeks from the event list, size and time each week's labelling, and propose week lists that fit the deadline.
Read-only, CPU-only. Writes only results/week_selection/. Never reads ground-truth measure values (only reply counts per direction).
usage: .venv/Scripts/python.exe -I scripts/week_selection/select_weeks.py   (from the repo root)"""
import os
for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "2"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import ctypes, itertools, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
try:  # BELOW_NORMAL priority (Windows)
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
except Exception:
    pass
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "week_selection"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------- parameters ----------------
DEADLINE = datetime(2026, 11, 27, 8, 0)             # Cairo time (UTC+2), labelling must be finished
RESTARTS = [datetime(2026, 11, 26, h, 0) for h in (13, 14, 15)]
NOW_CAIRO = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=2)
MARGIN = 1.25                                       # 25% safety margin on every predicted time
PRIMARY_RESTART = RESTARTS[0]
# measured today (2026-11-26) with the final 9B setup on 1,000 random 5% comments, vLLM, RTX 3090 (results/llm/prompt_drafts/PROMPTS_IN_USE.md):
SPEED = {"A1": 8.8,    # Pipeline A stance+affect, one call per comment (replies and thread starters), calls/s
         "A2": 1.83,   # Pipeline A stance second look (thinking), calls/s, on ESC share of comments
         "A3": 15.3,   # Pipeline A agreement, one call per reply pair, calls/s
         "B": 14.4}    # Pipeline B Guo v2, one call per reply pair, calls/s
ESC = 0.31             # share of comments sent to A2 (measured 31% on 1,000 random comments, 34% on the random-200)
B_DONE = {"0.05": 1.0, "0.2": 0.13}  # Pipeline B (v2) already labelled: 5% complete; 20% ~13% of every week (thread-prefix order, see plans.md)
A_DONE = {"0.05": 0.0, "0.2": 0.0}   # Pipeline A must be relabelled with the new prompts (old stance2/chow rows use other prompts)
MIN_DIR = 200          # every direction type (LL, LR, RL, RR) needs at least this many labelled replies at the chosen rate
STRONG = {"election", "debate", "convention", "shock"}
WILDCARD = "2016-06-27"
ELECTION = "2016-11-07"
PARTIAL = {"2015-12-28", "2016-12-26"}


def budget_h(restart):
    wall = (DEADLINE - restart).total_seconds() / 3600
    return wall, wall / MARGIN


print("== BUDGET (Cairo time, UTC+2)")
print(f"deadline {DEADLINE:%a %Y-%m-%d %H:%M}; margin {MARGIN:.2f}x; now ~{NOW_CAIRO:%a %H:%M}")
for r in RESTARTS + [NOW_CAIRO.replace(second=0, microsecond=0)]:
    w, u = budget_h(r)
    print(f"  restart {r:%a %H:%M}: wall-clock {w:.1f} h, usable GPU time {u:.1f} h")
W_PRIMARY, BUDGET = budget_h(PRIMARY_RESTART)

# ---------------- Step 1: events -> week ratings ----------------
ev = pd.read_csv(ROOT / "data/external/events/events_2016.csv")
ev["week_start"] = pd.to_datetime(ev.week_start).dt.strftime("%Y-%m-%d")
all_weeks = pd.date_range("2015-12-28", "2016-12-26", freq="7D").strftime("%Y-%m-%d").tolist()
full = [w for w in all_weeks if w not in PARTIAL]
EV_W = {"1": 3.0, "2": 2.0, "3": 0.5}


def ev_score(r):
    return EV_W[str(r.tier)] * (1.0 if r.category in STRONG else 0.6)


rows = []
for w in all_weeks:
    e = ev[ev.week_start == w]
    rows.append({"week": w, "partial": w in PARTIAL, "n_tier1": int((e.tier == 1).sum()), "n_tier2": int((e.tier == 2).sum()), "n_tier3": int((e.tier == 3).sum()),
                 "categories": ";".join(sorted(e.category.unique())), "sides": ";".join(sorted(e.side.unique())),
                 "events_t12": " | ".join(e[e.tier <= 2].name.tolist()), "raw_clarity": float(sum(ev_score(r) for r in e.itertuples()))})
wk = pd.DataFrame(rows).set_index("week")
wk["has12"] = (wk.n_tier1 + wk.n_tier2) > 0
idx = {w: i for i, w in enumerate(all_weeks)}
prev = lambda w: all_weeks[idx[w] - 1] if idx[w] > 0 else None
nxt = lambda w: all_weeks[idx[w] + 1] if idx[w] + 1 < len(all_weeks) else None
clar, contam = [], []
for w in all_weeks:
    p, n = prev(w), nxt(w)
    c = wk.loc[w, "raw_clarity"]
    adj = sum(1 for x in (p, n) if x and wk.loc[x, "has12"])
    c -= 0.75 * adj                                   # contamination: tier-1/2 event in an adjacent week
    if p and wk.loc[p, "has12"]:
        c -= 0.75                                     # extra: the week before itself has a tier-1/2 event (before/after contrast blurred)
    clar.append(round(max(c, 0.0), 2)); contam.append(adj)
wk["clarity"] = clar
wk["adjacent_t12_weeks"] = contam
wk["quiet"] = [(not wk.loc[w, "has12"]) and (prev(w) is None or not wk.loc[prev(w), "has12"]) for w in all_weeks]
wk["group"] = np.where(wk.n_tier1 > 0, "HIGH", np.where(wk.n_tier2 > 0, "MEDIUM", np.where(wk.quiet, "BASELINE", "other")))

# ---------------- Step 2: calls per week ----------------
def calls_at(rate):
    """Pipeline A calls = reply pairs + one call per parent comment that is not itself a sampled reply (thread starters / out-of-sample parents);
    Pipeline B calls = reply pairs. Same rules as scripts/llm/run_extraction.py (non-empty reply and parent text)."""
    t = ds.dataset(ROOT / f"data/processed/edges_sampled/rate={rate}", format="parquet", partitioning="hive").to_table(
        columns=["comment_id", "parent_comment_id", "week", "body_clean", "parent_body_clean", "reply_removed", "parent_removed", "subreddit"])
    keep = pc.and_(pc.greater(pc.utf8_length(pc.utf8_trim_whitespace(t["body_clean"])), 0),
                   pc.greater(pc.utf8_length(pc.utf8_trim_whitespace(t["parent_body_clean"])), 0))
    # same filters as src/algorithms/llm/data.load_shared: shared venues only, neither comment removed
    keep = pc.and_(keep, pc.is_in(t["subreddit"], value_set=__import__("pyarrow").array(["politics", "PoliticalDiscussion"])))
    keep = pc.and_(keep, pc.and_(pc.invert(t["reply_removed"]), pc.invert(t["parent_removed"])))
    e = t.filter(keep).select(["comment_id", "parent_comment_id", "week"]).to_pandas()
    e["week"] = pd.to_datetime(e.week.astype(str)).dt.strftime("%Y-%m-%d")
    pairs = e.groupby("week").size()
    extra = e[~e.parent_comment_id.isin(set(e.comment_id))].drop_duplicates("parent_comment_id").groupby("week").size()
    return pairs, extra


cnt = {}
for rate in ("0.05", "0.2"):
    pairs, extra = calls_at(rate)
    cnt[rate] = (pairs, extra)
    wk[f"pairs_{rate}"] = pairs.reindex(wk.index).fillna(0).astype(int)
    wk[f"A_calls_{rate}"] = (pairs.reindex(wk.index).fillna(0) + extra.reindex(wk.index).fillna(0)).astype(int)
    wk[f"B_calls_{rate}"] = wk[f"pairs_{rate}"]
# validation against the selection the stopped 5% stance2 run actually made (A calls incl. thread starters)
sel_p = sorted((ROOT / "runs/llm").glob("*_tier5pct_stance2/selected_edges.parquet"))
if sel_p:
    s = pd.read_parquet(sel_p[-1], columns=["week", "h"])
    s["week"] = pd.to_datetime(s.week.astype(str)).dt.strftime("%Y-%m-%d")
    chk = s.groupby("week").h.nunique().reindex(wk.index)
    print(f"\n5% A-call check vs the stance2 run's own selection: ours {int(wk['A_calls_0.05'].sum()):,} vs run {int(chk.sum()):,} "
          f"(max per-week diff {int((wk['A_calls_0.05'] - chk).abs().max())})")

# direction counts (counts only; no measure values are read)
for rate, f in (("0.05", "s05"), ("0.2", "s20")):
    d = pd.read_csv(ROOT / f"results/gt2_v3/{f}/weekly.csv", usecols=["week_start", "n_LL", "n_LR", "n_RL", "n_RR"])
    d["week_start"] = pd.to_datetime(d.week_start).dt.strftime("%Y-%m-%d")
    d = d.set_index("week_start").reindex(wk.index)
    for c in ("n_LL", "n_LR", "n_RL", "n_RR"):
        wk[f"{c}_{rate}"] = d[c]
    wk[f"min_dir_{rate}"] = d[["n_LL", "n_LR", "n_RL", "n_RR"]].min(axis=1)
    wk[f"dir_ok_{rate}"] = wk[f"min_dir_{rate}"] >= MIN_DIR


def hours(w, rate, done=True):
    a_calls, pairs = wk.loc[w, f"A_calls_{rate}"], wk.loc[w, f"pairs_{rate}"]
    a = (a_calls / SPEED["A1"] + ESC * a_calls / SPEED["A2"] + pairs / SPEED["A3"]) / 3600
    b = pairs / SPEED["B"] / 3600
    if done:
        a *= 1 - A_DONE[rate]; b *= 1 - B_DONE[rate]
    return a, b


for rate in ("0.05", "0.2"):
    for kind, done in (("full", False), ("todo", True)):
        hh = [hours(w, rate, done) for w in wk.index]
        wk[f"hA_{kind}_{rate}"] = [round(x[0], 3) for x in hh]
        wk[f"hB_{kind}_{rate}"] = [round(x[1], 3) for x in hh]
        wk[f"hAB_{kind}_{rate}"] = [round(x[0] + x[1], 3) for x in hh]
        wk[f"hAB_{kind}_{rate}_margin"] = [round((x[0] + x[1]) * MARGIN, 3) for x in hh]
F = wk.loc[full]
print("\n== SIZE AND TIME (full weeks)")
for rate in ("0.05", "0.2"):
    print(f"rate {rate}: A calls/week min/mean/max {F[f'A_calls_{rate}'].min():,}/{F[f'A_calls_{rate}'].mean():,.0f}/{F[f'A_calls_{rate}'].max():,}; "
          f"A+B hours per avg week (from scratch) {F[f'hAB_full_{rate}'].mean():.2f} h (A {F[f'hA_full_{rate}'].mean():.2f}, B {F[f'hB_full_{rate}'].mean():.2f}); "
          f"still to do {F[f'hAB_todo_{rate}'].mean():.2f} h; busiest week {F[f'hAB_todo_{rate}'].idxmax()} {F[f'hAB_todo_{rate}'].max():.2f} h; "
          f"weeks passing the {MIN_DIR}-per-direction rule: {int(F[f'dir_ok_{rate}'].sum())} of {len(F)}")
print(f"guidance check: 20% avg week A+B 2.7 h (old) vs {F['hAB_full_0.2'].mean():.2f} h now; 5% smallest/busiest week calls "
      f"{F['A_calls_0.05'].min():,}/{F['A_calls_0.05'].max():,} (old guidance ~1,500/~28,000)")

# ---------------- Step 3: plans ----------------
def pair_for(w, rate, used=()):
    """week before (t-1) if it has no tier-1/2 event; otherwise the nearest quiet week before, volume-matched within +-30% where possible."""
    p = prev(w)
    if p and p not in PARTIAL and not wk.loc[p, "has12"] and wk.loc[p, f"dir_ok_{rate}"]:
        return p, 1, "t-1"
    vol = wk.loc[w, f"pairs_{rate}"]
    cands = [x for x in reversed(all_weeks[:idx[w]]) if x not in PARTIAL and wk.loc[x, "quiet"] and wk.loc[x, f"dir_ok_{rate}"]]
    matched = [x for x in cands if abs(wk.loc[x, f"pairs_{rate}"] - vol) <= 0.3 * vol]
    if matched:
        return matched[0], idx[w] - idx[matched[0]], "nearest quiet, volume-matched"
    if cands:
        return cands[0], idx[w] - idx[cands[0]], "nearest quiet, NOT volume-matched"
    return None, None, "no quiet week before"


def candidates(rate):
    out = []
    for w in full:
        if wk.loc[w, "group"] not in ("HIGH", "MEDIUM") or not wk.loc[w, f"dir_ok_{rate}"] or w == ELECTION:
            continue
        p, gap, how = pair_for(w, rate)
        if p:
            out.append({"week": w, "pair": p, "gap": gap, "how": how, "group": wk.loc[w, "group"], "clarity": wk.loc[w, "clarity"],
                        "cats": wk.loc[w, "categories"], "rate": rate})
    return out


def cost(sel):
    weeks = {}
    for c in sel:
        for x in (c["week"], c["pair"]):
            weeks[x] = c["rate"]
    return sum(wk.loc[x, f"hAB_todo_{r}"] for x, r in weeks.items()), weeks


def variety(sel):
    return len({cat for c in sel for cat in c["cats"].split(";") if cat in STRONG})


def best(cands, budget, need_high=2, need_med=2):
    hi = sorted([c for c in cands if c["group"] == "HIGH"], key=lambda c: -c["clarity"])[:8]
    me = sorted([c for c in cands if c["group"] == "MEDIUM"], key=lambda c: -c["clarity"])[:8]
    bestsel, bestkey = [], None
    hs = list(itertools.combinations(hi, min(need_high, len(hi))))
    ms = list(itertools.combinations(me, min(need_med, len(me))))
    for h in hs or [()]:
        for m in ms or [()]:
            sel = list(h) + list(m)
            if cost(sel)[0] * MARGIN > budget:
                continue
            rest = sorted([c for c in cands if c not in sel], key=lambda c: (-c["clarity"], cost([c])[0]))
            for c in rest:          # greedy fill by clarity
                if cost(sel + [c])[0] * MARGIN <= budget:
                    sel = sel + [c]
            key = (1, sum(c["clarity"] for c in sel), -cost(sel)[0], variety(sel))
            if bestkey is None or key > bestkey:
                bestkey, bestsel = key, sel
    if bestkey is None:     # minimum does not fit: best greedy without it
        sel = []
        for c in sorted(cands, key=lambda c: (-c["clarity"], cost([c])[0])):
            if cost(sel + [c])[0] * MARGIN <= budget:
                sel.append(c)
        bestsel = sel
    return bestsel


def finish(h_margin, restart=PRIMARY_RESTART):
    t = restart + timedelta(hours=h_margin)
    return t, (DEADLINE - t).total_seconds() / 3600


plans, plan_rows, md = {}, [], []


def record(name, sel, extra_note=""):
    h, weeks = cost(sel)
    t, slack = finish(h * MARGIN)
    plans[name] = (sel, h, weeks)
    for c in sel:
        for x, role in ((c["week"], c["group"]), (c["pair"], "BASELINE (pair of " + c["week"] + ")")):
            r = c["rate"]
            plan_rows.append({"plan": name, "week": x, "role": role, "paired_with": c["pair"] if x == c["week"] else c["week"], "rate": r,
                              "pair_gap_weeks": c["gap"], "pairing": c["how"], "clarity": wk.loc[x, "clarity"], "hours_A": wk.loc[x, f"hA_todo_{r}"],
                              "hours_B": wk.loc[x, f"hB_todo_{r}"], "hours_AB": wk.loc[x, f"hAB_todo_{r}"],
                              "hours_AB_margin": wk.loc[x, f"hAB_todo_{r}_margin"], "A_calls": wk.loc[x, f"A_calls_{r}"], "B_calls": wk.loc[x, f"B_calls_{r}"]})
    return h, t, slack


def overflow(cands, sel, rate):
    rest = [c for c in sorted(cands, key=lambda c: -c["clarity"]) if c not in sel]
    out = []
    for c in rest:
        for x in (c["week"], c["pair"]):
            out.append(f"{x} ({c['group'] if x == c['week'] else 'pair of ' + c['week']}, clarity {wk.loc[x, 'clarity']}): A {wk.loc[x, f'A_calls_{rate}']:,} calls, "
                       f"B {int(wk.loc[x, f'B_calls_{rate}'] * (1 - B_DONE[rate])):,} calls still to do, {wk.loc[x, f'hAB_todo_{rate}']:.2f} h at 3090 speed")
    return out


c5, c20 = candidates("0.05"), candidates("0.2")
print(f"\ncandidate event weeks with a clean pair: 5% {len(c5)} (HIGH {sum(c['group'] == 'HIGH' for c in c5)}, MEDIUM {sum(c['group'] == 'MEDIUM' for c in c5)}); "
      f"20% {len(c20)} (HIGH {sum(c['group'] == 'HIGH' for c in c20)}, MEDIUM {sum(c['group'] == 'MEDIUM' for c in c20)})")
p1 = best(c5, BUDGET)
r1 = record("PLAN 1 5% only", p1)
p3 = best(c20, BUDGET)
r3 = record("PLAN 3 full 20%", p3)
# Plan 2: start from Plan 1, upgrade the highest-clarity pairs to 20% while the budget allows (pairs keep one rate)
p2 = [dict(c) for c in p1]
for c in sorted(p2, key=lambda c: -c["clarity"]):
    up = [dict(x, rate="0.2") if x is c else x for x in p2]
    ok20 = wk.loc[c["week"], "dir_ok_0.2"] and wk.loc[c["pair"], "dir_ok_0.2"]
    if ok20 and cost(up)[0] * MARGIN <= BUDGET:
        c["rate"] = "0.2"
p2_extra = [c for c in sorted(c5, key=lambda c: -c["clarity"]) if c["week"] not in {x["week"] for x in p2}]
for c in p2_extra:
    if cost(p2 + [c])[0] * MARGIN <= BUDGET:
        p2.append(c)
r2 = record("PLAN 2 mixed", p2)
min20 = best(c20, 1e9)
hi20 = [c for c in sorted(c20, key=lambda c: -c["clarity"]) if c["group"] == "HIGH"][:2]
me20 = [c for c in sorted(c20, key=lambda c: -c["clarity"]) if c["group"] == "MEDIUM"][:2]
min_cost20 = cost(hi20 + me20)[0]

# Plan 4: consecutive block at 5% (Pipeline A only to do; B is complete at 5%)
h5 = wk.loc[full, "hAB_todo_0.05"]
blocks = {}
for L in (8, 10, 12, 16, 20, 26, 51):
    best_b = None
    for i in range(0, len(full) - L + 1):
        ws = full[i:i + L]
        k = (wk.loc[ws, "clarity"].sum(), -h5[ws].sum())
        if best_b is None or k > best_b[0]:
            best_b = (k, ws)
    ws = best_b[1]
    blocks[L] = {"weeks": ws, "hours": h5[ws].sum(), "hours_margin": h5[ws].sum() * MARGIN, "clarity": wk.loc[ws, "clarity"].sum(),
                 "dP": L - 1, "one_step_pairs": L - 2, "rolling_tests": max(0, L - 2 - 8)}
fit_L = max([L for L in range(2, len(full) + 1) if min(h5[full[i:i + L]].sum() for i in range(len(full) - L + 1)) * MARGIN <= BUDGET])
best4 = None
for i in range(0, len(full) - fit_L + 1):
    ws = full[i:i + fit_L]
    if h5[ws].sum() * MARGIN <= BUDGET:
        k = (wk.loc[ws, "clarity"].sum(), -h5[ws].sum())
        if best4 is None or k > best4[0]:
            best4 = (k, ws)
core4 = best4[1]
# extension to 16 weeks around the core, by clarity
ext = None
for i in range(0, len(full) - 16 + 1):
    ws = full[i:i + 16]
    if set(core4) <= set(ws):
        k = wk.loc[ws, "clarity"].sum()
        if ext is None or k > ext[0]:
            ext = (k, ws)
ext16 = ext[1] if ext else core4
for x in ext16:
    plan_rows.append({"plan": "PLAN 4 consecutive block 5%", "week": x, "role": ("3090 core" if x in core4 else "Colab overflow") + f" / {wk.loc[x, 'group']}",
                      "paired_with": "", "rate": "0.05", "pair_gap_weeks": "", "pairing": "consecutive", "clarity": wk.loc[x, "clarity"],
                      "hours_A": wk.loc[x, "hA_todo_0.05"], "hours_B": wk.loc[x, "hB_todo_0.05"], "hours_AB": wk.loc[x, "hAB_todo_0.05"],
                      "hours_AB_margin": wk.loc[x, "hAB_todo_0.05_margin"], "A_calls": wk.loc[x, "A_calls_0.05"], "B_calls": 0})
h4 = h5[core4].sum()
t4, s4 = finish(h4 * MARGIN)
ele5, ele20 = wk.loc[ELECTION, "hAB_todo_0.05"], wk.loc[ELECTION, "hAB_todo_0.2"]
wc = pair_for(WILDCARD, "0.05")

# ---------------- outputs ----------------
cols = (["partial", "group", "quiet", "n_tier1", "n_tier2", "n_tier3", "categories", "sides", "events_t12", "raw_clarity", "adjacent_t12_weeks", "clarity"]
        + [f"{c}_{r}" for r in ("0.05", "0.2") for c in ("n_LL", "n_LR", "n_RL", "n_RR", "min_dir", "dir_ok")]
        + [f"{c}_{r}" for r in ("0.05", "0.2") for c in ("pairs", "A_calls", "B_calls")]
        + [f"{c}_{r}{m}" for r in ("0.05", "0.2") for c in ("hA_full", "hB_full", "hAB_full", "hA_todo", "hB_todo", "hAB_todo") for m in ("",)]
        + [f"hAB_{k}_{r}_margin" for r in ("0.05", "0.2") for k in ("full", "todo")])
wk[cols].to_csv(OUT / "week_table.csv")
pd.DataFrame(plan_rows).to_csv(OUT / "plans.csv", index=False)

fig, ax = plt.subplots(figsize=(16, 5))
x = np.arange(len(full))
ax.bar(x - 0.2, wk.loc[full, "hAB_todo_0.05"], 0.4, label="5%: hours still to do (A; B done)", color="#4C78A8")
ax.bar(x + 0.2, wk.loc[full, "hAB_todo_0.2"], 0.4, label="20%: hours still to do (A+B)", color="#F58518")
sel1 = set(r["week"] for r in plan_rows if r["plan"].startswith("PLAN 4") and r["role"].startswith("3090"))
for i, w in enumerate(full):
    if w in sel1:
        ax.axvspan(i - 0.5, i + 0.5, color="#54A24B", alpha=0.15)
    if wk.loc[w, "n_tier1"]:
        ax.text(i, ax.get_ylim()[1] * 0.97 if False else wk.loc[w, "hAB_todo_0.2"] + 0.2, "T1", ha="center", fontsize=7, color="crimson")
    elif wk.loc[w, "n_tier2"]:
        ax.text(i, wk.loc[w, "hAB_todo_0.2"] + 0.2, "T2", ha="center", fontsize=7, color="darkorange")
ax.set_xticks(x); ax.set_xticklabels([w[5:] for w in full], rotation=90, fontsize=7)
ax.set_ylabel("predicted GPU hours (no margin)"); ax.set_title("Labelling hours per week (9B final setup); green = recommended plan (PLAN 4, 3090 core); T1/T2 = event tiers")
ax.legend(loc="upper left", fontsize=8)
plt.tight_layout(); plt.savefig(OUT / "weeks_hours.png", dpi=130)


def plan_md(name, sel, h, note):
    t, slack = finish(h * MARGIN)
    L = [f"### {name}", "", note, "",
         f"Predicted GPU time {h:.1f} h, {h * MARGIN:.1f} h with the 25% margin (usable budget {BUDGET:.1f} h for a 13:00 restart). "
         f"If restarted Thu 13:00: finish ~{t:%a %H:%M}, slack {slack:.1f} h before 08:00.", "",
         "| Week | Group | Clarity | Paired week (gap) | Rate | A h | B h | A+B h (margin) |", "|---|---|---|---|---|---|---|---|"]
    for c in sorted(sel, key=lambda c: c["week"]):
        r = c["rate"]
        for x in (c["week"], c["pair"]):
            L.append(f"| {x} | {c['group'] if x == c['week'] else 'baseline'} | {wk.loc[x, 'clarity']} | "
                     f"{c['pair'] + ' (' + str(c['gap']) + ', ' + c['how'] + ')' if x == c['week'] else 'pair of ' + c['week']} | {int(float(r) * 100)}% | "
                     f"{wk.loc[x, f'hA_todo_{r}']:.2f} | {wk.loc[x, f'hB_todo_{r}']:.2f} | {wk.loc[x, f'hAB_todo_{r}_margin']:.2f} |")
    L.append("")
    return L


b13, b14, b15 = (budget_h(r)[1] for r in RESTARTS)
bnow = budget_h(NOW_CAIRO)[1]
md += ["# Week selection for the labelling deadline", "",
       "Written for: the project team deciding which weeks to label before Friday 08:00 Cairo time.", "",
       "## Read this first", "",
       "- **Nothing is running now.** The labelling chain was stopped for good on Thu 26 Nov at 11:17. The 5% stance run used prompts that mislabelled stance, so its rows are not reused. The vLLM 9B server is up and idle.",
       "- **Pipeline A must be relabelled with the new prompts in every week. Pipeline B (Guo v2) is already complete at 5%** (617,041 pairs), so any 5% plan costs only Pipeline A time. "
       "At 20%, Pipeline B is about 13% done (982,590 v2 rows in the store minus 617,041 at 5%; the runner works through threads in the same random order in every week, so the done share is about equal per week). Per-week counts were not read from the live store.",
       "- **Throughput is today's measurement of the final setup**, not the older 13.9 pairs/s. "
       f"A1 stance+affect {SPEED['A1']} calls/s (every comment); A2 stance thinking {SPEED['A2']} calls/s on {ESC:.0%} of comments; A3 agreement {SPEED['A3']} calls/s (every reply pair); B {SPEED['B']} calls/s (every reply pair).",
       f"- **The old guidance numbers are too low.** \"2.7 h per average 20% week (A+B)\" was an earlier estimate from before the prompts were finalised. The measured figure is {F['hAB_full_0.2'].mean():.1f} h. "
       "The new stance thinking pass is the biggest cost.",
       f"- **It is already past 13:00.** At about {NOW_CAIRO:%H:%M} the usable budget is {bnow:.1f} h, not {BUDGET:.1f} h. All plans below assume the 13:00 restart, as asked; subtract the delay.",
       "- **The new labeller is not yet in the labelling code.** Allow time to implement and smoke-test it, plus a per-week filter (see Step 4), before any of these plans can start.", "",
       "## Budget", "",
       f"Deadline Fri 2026-11-27 08:00 Cairo (UTC+2). Safety margin 25% on all predicted times. Usable GPU time: restart 13:00 -> {b13:.1f} h; 14:00 -> {b14:.1f} h; 15:00 -> {b15:.1f} h; now ({NOW_CAIRO:%H:%M}) -> {bnow:.1f} h.", "",
       "## Week rating rule", "",
       "- **Event score:** tier 1 = 3, tier 2 = 2, tier 3 = 0.5. Multiplied by 1.0 for election, debate, convention and shock, and by 0.6 for the other categories (calendar, outside news, platform). A week's raw score is the sum over its events.",
       "- **Clarity:** raw score minus 0.75 for each adjacent week (t-1 or t+1) with a tier-1/2 event, and a further 0.75 if t-1 itself has a tier-1/2 event. Floored at 0.",
       "- **Quiet week:** no tier-1/2 event in the week or in the week before.",
       "- **Groups:** HIGH = a tier-1 event in the week; MEDIUM = tier-2 but no tier-1; BASELINE = quiet.",
       "- **No measure values used.** No ground-truth or measure values were read. Direction counts (n_LL, n_LR, n_RL, n_RR) and costs only.", "",
       "## Sizes and times", "",
       f"- **5%:** Pipeline A calls per week min/mean/max {F['A_calls_0.05'].min():,}/{F['A_calls_0.05'].mean():,.0f}/{F['A_calls_0.05'].max():,}. "
       f"Hours to do per week (A only, B done) mean {F['hAB_todo_0.05'].mean():.2f} h, max {F['hAB_todo_0.05'].max():.2f} h ({F['hAB_todo_0.05'].idxmax()}).",
       f"- **20%:** A calls per week mean {F['A_calls_0.2'].mean():,.0f}. Hours to do (A+B) mean {F['hAB_todo_0.2'].mean():.2f} h, max {F['hAB_todo_0.2'].max():.2f} h ({F['hAB_todo_0.2'].idxmax()}). "
       f"From scratch: {F['hAB_full_0.2'].mean():.2f} h per average week.",
       f"- **The 200-replies-per-direction rule:** passed by {int(F['dir_ok_0.05'].sum())} of {len(F)} full weeks at 5% and {int(F['dir_ok_0.2'].sum())} of {len(F)} at 20%. "
       "This rule, not the budget, is what removes most weeks at 5%.",
       f"- **Election week {ELECTION}:** {ele5:.1f} h at 5% (A only) and {ele20:.1f} h at 20%. It is left out of the pair plans; Plan 4 includes it only if it falls inside the chosen block.", ""]
note1 = "Every selected pair at 5%. Pipeline B is already done at 5%, so only Pipeline A costs time."
md += plan_md("PLAN 1 \"5% only\"", p1, r1[0], note1)
md += ["Colab overflow (lowest priority last):", ""] + [f"- {x}" for x in overflow(c5, p1, "0.05")[:20]] + [""]
note2 = ("The highest-clarity pairs are upgraded to 20% while the budget allows; the remaining pairs stay at 5%. Both weeks of a pair always use the same rate, "
         "and contrasts are only ever made within a pair, never across rates.")
md += plan_md("PLAN 2 \"mixed\"", p2, r2[0], note2)
note3 = (f"Every selected pair at 20%. The priority-(1) minimum (2 HIGH + 2 MEDIUM pairs) costs {min_cost20:.1f} h, {min_cost20 * MARGIN:.1f} h with the margin, "
         f"which {'fits' if min_cost20 * MARGIN <= BUDGET else 'does NOT fit'} the {BUDGET:.1f} h budget "
         f"(finish ~{finish(min_cost20 * MARGIN)[0]:%a %H:%M} if restarted 13:00).")
md += plan_md("PLAN 3 \"full 20%\"", p3, r3[0], note3)
md += ["Colab overflow (lowest priority last):", ""] + [f"- {x}" for x in overflow(c20, p3, "0.2")[:20]] + [""]
md += ["### PLAN 4 \"consecutive block\" (5%): the primary plan if the research question is forecasting", "",
       "RQ4 forecasts the change dP = P_t - P_(t-1) by rolling-origin out-of-sample error, so it needs an unbroken weekly series. "
       "Consecutive weeks cannot all be quiet, so the pair rules are relaxed here. Every block also needs Pipeline B's 5% labels, and those are already complete for all 51 weeks: "
       "a **Pipeline-B-only forecast is possible over the whole year now**. The block below adds Pipeline A.", "",
       "Definitions: L weeks give L-1 values of dP. One-step-ahead pairs (predict dP_t from dP_(t-1)) = L-2. Rolling-origin test points with an initial training window of 8 = L-10.", "",
       "| Block length | Best-clarity block | 3090 hours (margin) | dP values | one-step pairs | rolling test points |", "|---|---|---|---|---|---|"]
for L, b in blocks.items():
    md.append(f"| {L} | {b['weeks'][0]} to {b['weeks'][-1]} | {b['hours']:.1f} ({b['hours_margin']:.1f}) | {b['dP']} | {b['one_step_pairs']} | {b['rolling_tests']} |")
md += ["", f"**3090 core (fits {BUDGET:.1f} h):** {len(core4)} consecutive weeks, {core4[0]} to {core4[-1]}, {h4:.1f} h ({h4 * MARGIN:.1f} h with margin). "
       f"Finish ~{t4:%a %H:%M}, slack {s4:.1f} h. Weeks: " + ", ".join(f"{w} ({wk.loc[w, 'group']})" for w in core4) + ".", "",
       f"**Colab overflow to reach 16 weeks ({ext16[0]} to {ext16[-1]}):** " + "; ".join(
           f"{w} A {wk.loc[w, 'A_calls_0.05']:,} calls / {wk.loc[w, 'hAB_todo_0.05']:.2f} h at 3090 speed" for w in ext16 if w not in core4) + ".", "",
       f"**Is the test usable?** With the 8-week initial window, a block of {len(core4)} weeks gives {max(0, len(core4) - 10)} rolling test points. "
       "That is not a usable out-of-sample test. About 10 test points (a block of ~20 weeks) is the least I'd call usable. "
       f"{'That needs Colab or more time.' if blocks[20]['hours_margin'] > BUDGET else ''} "
       "Pipeline B alone can already be tested over all 51 weeks.", "",
       f"Wild-card pair (week {WILDCARD} with {wc[0]}): {wk.loc[WILDCARD, 'hAB_todo_0.05'] + (wk.loc[wc[0], 'hAB_todo_0.05'] if wc[0] else 0):.2f} h at 5%. Add only if a plan leaves slack.", ""]
md += ["## Recommendation", "",
       "PLAN 4's 3090 core (the consecutive 5% block), with the Colab overflow if Colab is available. Reasons:",
       "1. Pipeline B is already complete at 5% for every week, so 5% costs only Pipeline A, and a block can be compared with B over the same weeks.",
       "2. Few weeks pass the 200-per-direction rule at 5%, which makes the pair plans thin (see the counts above). A block does not depend on that rule.",
       "3. RQ4 needs an unbroken series. A block is the only shape that serves it, and it still contains the debates and event weeks for the event contrasts.",
       "4. 20% plans buy few weeks within the budget (Pipeline A at 20% is about 4x the 5% cost per week).",
       "5. If the team's priority is the event contrasts (not forecasting), use PLAN 1 instead.", "",
       "## Colab: comparability", "",
       "- **Same setup or the labels are not comparable.** The Colab run must use exactly the same model (Qwen3.5-9B, bf16, HF snapshot c202236235762e1c871ad0ccb60c8ee5ba337b9a), the same engine settings (vLLM 0.34, temperature 0, seed 0), "
       "the same prompts (results/llm/prompt_drafts/PROMPTS_IN_USE.md), 1,200-character truncation, the same output constraints and the same thinking settings (A2: 256-token budget).",
       "- **It may not fit.** In bf16 the 9B weights are about 19 GB, so they do not fit a 16 GB T4. It needs an L4 (24 GB, tight) or an A100.",
       "- **Check agreement.** Label the same fixed overlap sample of about 200 items on both machines and compare before mixing the two sets.",
       "- **Speed.** Colab speed is unknown: use the 3090 hours listed above to scale once it is measured.", "",
       "## Step 4: how to run a chosen week list (information only, nothing changed)", "",
       "- **No week filter exists today.** `scripts/llm/run_extraction.py` has no week option: it selects every week of the chosen sampling rate (`--rate`) and processes threads in the same random order in every week. "
       "Restricting to a week list needs a small new `--weeks` option, about 5 lines: filter the loaded edges by week before selection.",
       "- **The new labeller is not yet in that script.** It needs the A1 stance+affect call, the A2 thinking pass on side comments, the A3 agreement call and the keyed/regex outputs. Then a smoke test on about 200 comments. Rough guess: 1-2 hours of work.",
       "- **Finished work is reused.** The store is keyed by pair text hash and prompt version, so a relaunch skips finished pairs. Pipeline B v2 rows at 5% are reused as they are.",
       "- **Restart overhead is small.** About 2 minutes to start the vLLM server (already running), and a few minutes to load and select the edges.",
       "- **Nothing to stop.** No chain is running, so nothing has to be stopped.", "",
       "## Caveats", "",
       "- **Speed variation.** Speeds are from 1,000 random 5% comments; busy weeks have longer threads and may run a little slower.",
       "- **Thinking share.** The share sent to the stance thinking pass (31%) varies by week.",
       "- **Plan search.** Pair plans are a small search: the best 2 HIGH + 2 MEDIUM among the top 8 of each, then a greedy fill by clarity. Shared baseline weeks are counted once.",
       "- **Rating rule.** The clarity rule and its weights are judgement calls, stated above."]
(OUT / "plans.md").write_text("\n".join(md), encoding="utf-8")

print(f"\nPLAN 1: {len(p1)} pairs at 5%, {r1[0]:.1f} h ({r1[0] * MARGIN:.1f} with margin), finish {r1[1]:%a %H:%M}")
print(f"PLAN 2: {len(p2)} pairs ({sum(c['rate'] == '0.2' for c in p2)} at 20%), {r2[0]:.1f} h ({r2[0] * MARGIN:.1f}), finish {r2[1]:%a %H:%M}")
print(f"PLAN 3: {len(p3)} pairs at 20%, {r3[0]:.1f} h ({r3[0] * MARGIN:.1f}), finish {r3[1]:%a %H:%M}; 2H+2M minimum at 20% = {min_cost20:.1f} h ({min_cost20 * MARGIN:.1f})")
print(f"PLAN 4: {len(core4)} consecutive weeks {core4[0]}..{core4[-1]}, {h4:.1f} h ({h4 * MARGIN:.1f}), finish {t4:%a %H:%M}, slack {s4:.1f} h")
for L, b in blocks.items():
    print(f"   block {L:2d}: {b['weeks'][0]}..{b['weeks'][-1]} {b['hours']:.1f} h ({b['hours_margin']:.1f}), rolling tests {b['rolling_tests']}")
print("wrote", OUT / "week_table.csv", OUT / "plans.csv", OUT / "plans.md", OUT / "weeks_hours.png")
