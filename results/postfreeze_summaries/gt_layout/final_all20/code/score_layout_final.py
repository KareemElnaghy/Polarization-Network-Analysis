"""All pipeline scores in the fixed ground-truth layout (GT_ROLES.md): primary, events, secondary, structural reference. POST-FREEZE.
Statistics reused from the sentiment-B / rq124 code; event functions verbatim from scripts/crossside/csanalysis.py.
Extra weekly series (e.g. Pipeline C v2) are picked up from D:\\SNA_final\\gt_layout\\inputs\\extra_*.csv (week, <score columns>).
usage: D:\\analysis_v3\\.venv\\Scripts\\python.exe score_layout.py"""
import ast
import ctypes
import glob
import json
import os
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_v] = "1"
import numpy as np
import pandas as pd

ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
ROOT = Path(r"C:/Users/admin/Desktop/SNA/Polarization-Network-Analysis")
SBC = ROOT / "results/sentiment_B_e298552ea126/code"
sys.path.insert(0, str(SBC))
import eval_sb as E  # noqa: E402  (loaders and the statistics modules S, S2, PC)

S, S2, PC, sb = E.S, E.S2, E.PC, E.sb
D = Path(r"D:\SNA_final\gt_layout"); IN = D / "inputs"
OUT = Path(os.environ.get("LAYOUT_OUT", str(ROOT / "results/postfreeze_summaries/gt_layout")))
EXTRA = Path(os.environ.get("LAYOUT_EXTRA", str(IN)))  # extra_*.csv / rel_*.csv series
MAIN_EXTRA = ("C2 signed S1 5%", "B A3 signs 5%")  # Yasmina 2 Dec: only these join the main event BH family
exploratory = lambda name: ((name.startswith("C2 ") or "A3" in name) and name not in MAIN_EXTRA) or name.startswith("B toxicity") or (name.endswith(" 20%") and not name.startswith(("B LLM", "B VADER signs")))  # FINAL: new 20% arms (RoBERTa, VADER soft, toxicity) (and all toxicity series) go to the exploratory family, so the main family keeps its 12 scores
primary_only = lambda name: "silver" in name  # GT_ROLES.md: C_silver is scored against the vote ground truth only
F = sb.weeks_full()
# FINAL edit: 20% sentiment-B series are read fresh from a snapshot of the chain's weekly_scores_20pct.csv (READ ONLY on the chain's file; snapshot copy kept in OUT)
import hashlib, shutil
OUT.mkdir(parents=True, exist_ok=True)
_SRC = Path(r"D:/sentiment_B_e298552ea126/results_mirror/weekly_scores_20pct.csv"); _SNAP = OUT / "sentiment_weekly_scores_20pct.snapshot.csv"
shutil.copyfile(_SRC, _SNAP)
SENT20 = pd.read_csv(_SNAP, dtype={"week": str}).set_index("week")
SNAPINFO = f"{_SRC} copied {time.strftime('%F %T')}, source mtime {time.strftime('%F %T', time.localtime(_SRC.stat().st_mtime))}, sha256 {hashlib.sha256(_SNAP.read_bytes()).hexdigest()[:16]}"
_orig_rp = E.read_point
def _rp(size, arm):
    if size == "20pct":
        col = f"P_B[{arm}]"
        if col not in SENT20.columns:
            return pd.DataFrame()
        d = SENT20[[col]].rename(columns={col: "P_B"}).dropna()
        d.index = d.index.astype(str)
        return d
    return _orig_rp(size, arm)
E.read_point = _rp
NB, BLOCK = 5000, 4
LABEL_GT1 = "structural reference; sides from subreddit posting; giant-thread sensitive"
GTS = [("gt2_vote_polarization", "PRIMARY: vote polarization"), ("gt2_dict_abs_excess", "SECONDARY: dictionary (absolute)"),
       ("gt1_excess", f"GT1 canonical ({LABEL_GT1})"), ("gt1_trim1", f"GT1 without top 1% threads ({LABEL_GT1})")]

G = E.gt().reindex(F)
trim = pd.read_csv(D / "gt1_trim.csv", dtype={"week": str}).set_index("week")
G["gt1_trim1"] = trim.gt1_trimmed.reindex(F)
ctl = pd.read_csv(sb.W / "ref/inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str})
ctl.index = ctl.week_start.str[:10]; ctl = ctl.reindex(F)
Z = np.c_[ctl.left_share.to_numpy(float), np.log(ctl.n_replies.to_numpy(float))]

# ---------------------------------------------------------------- weekly scores
a5, a20, a20src = E.a_series()
SC = {"A 5%": a5.reindex(F), "A 20% (finished weeks)": a20.reindex(F)}
REL = {"A 5%": ("0.87", "rq124 b_split, 5 seeds")}
sbrel = pd.read_csv(E.RES / "reliability.csv")
NAMES = {"llm_cont": "B LLM (P_B)", "llm_bin": "B LLM binary signs", "vader3": "B VADER signs", "rob_soft": "B RoBERTa soft",
         "rob_hard": "B RoBERTa hard", "vader_soft": "B VADER soft", "tox_soft": "B toxicity soft", "tox_hard": "B toxicity hard"}
for size in ("5pct", "20pct"):
    for arm, nm in NAMES.items():
        d = E.read_point(size, arm)
        if d.empty or d.P_B.reindex(F).notna().sum() < 20:
            continue
        key = f"{nm} {size[:-3]}%"
        SC[key] = d.P_B.reindex(F)
        r = sbrel[(sbrel["size"] == size) & (sbrel.score == arm)]
        if len(r):
            REL[key] = (f"{r.reliability_SB.iloc[0]:.2f}", f"{int(r.seeds.iloc[0])} seed(s)")
c = pd.read_csv(IN / "w3_c_weekly.csv", index_col=0)
c.index = c.index.astype(str)
cr = pd.read_csv(IN / "w3_c_reliability.csv").set_index("score")
for col, nm in (("C_signed", "C (W3 signed GCN) 5%"), ("C_mlp", "C (W3 no-graph MLP) 5%")):
    SC[nm] = c[col].reindex(F)
    if col in cr.index:
        REL[nm] = (f"{cr.reliability_SB[col]:.2f}", "5 seeds; side map not refit per half")
for f in sorted(glob.glob(str(EXTRA / "extra_*.csv"))):
    x = pd.read_csv(f, dtype={"week": str}).set_index("week")
    rp = Path(f.replace("extra_", "rel_"))
    rl = pd.read_csv(rp).set_index("score") if rp.exists() else None
    for col in x.columns:
        SC[col] = x[col].reindex(F)
        if rl is not None and col in rl.index:
            REL[col] = (f"{rl.reliability_SB[col]:.2f}", str(rl.note[col]))
pd.DataFrame(SC).rename_axis("week").assign(tag="post-freeze table; underlying frozen or exploratory as in the source").to_csv(OUT / "weekly_scores_all.csv")


def fdiff(x):
    """first differences between consecutive calendar weeks only (NaN where either week is missing)"""
    return np.diff(np.asarray(x, float))


def ci(x, y):
    m = ~np.isnan(x) & ~np.isnan(y)
    if m.sum() < 8:
        return np.nan, np.nan, np.nan
    return S.block_boot(lambda u, v: S.rho(u, v), [x[m], y[m]], NB, BLOCK, 0)


def delta(a, b, y):
    m = ~np.isnan(a) & ~np.isnan(b) & ~np.isnan(y)
    a, b, y = a[m], b[m], y[m]
    pt, lo, hi = S.block_boot(lambda p, q, z: S.rho(p, z) - S.rho(q, z), [a, b, y], NB, BLOCK, 0)
    return pt, lo, hi, S2.circ_p_delta_two_sided(a, b, y)[0], int(m.sum())


def run_rows():
    rows = []
    for name, s in SC.items():
        x = s.to_numpy(float); n = int(np.isfinite(x).sum())
        for g, glab in GTS:
            if primary_only(name) and g != "gt2_vote_polarization":
                continue
            y = G[g].to_numpy(float)
            r, lo, hi = ci(x, y); rd, dlo, dhi = ci(fdiff(x), fdiff(y)); p = PC.pspear(x, y, Z)
            m = np.isfinite(x)
            plo, phi = PC.boot(x[m], y[m], Z[m])
            row = {"score": name, "gt": g, "gt_label": glab, "weeks": n, "rho": r, "ci_lo": lo, "ci_hi": hi,
                   "reliability": REL.get(name, ("n/a", ""))[0], "reliability_note": REL.get(name, ("", ""))[1],
                   "rho_diff": rd, "diff_ci_lo": dlo, "diff_ci_hi": dhi, "n_diffs": int((~np.isnan(fdiff(x))).sum()),
                   "partial_left_vol": p, "partial_ci_lo": plo, "partial_ci_hi": phi}
            if name != "A 5%":
                d_, l_, h_, pc, nw = delta(x, SC["A 5%"].to_numpy(float), y)
                row |= {"delta_vs_A": d_, "delta_lo": l_, "delta_hi": h_, "p_circ_vs_A": pc, "delta_weeks": nw}
            rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- events (verbatim functions)
cs = ast.parse((ROOT / "scripts/crossside/csanalysis.py").read_text(encoding="utf-8"))
ens = {"np": np, "pd": pd, "SEED": 20161108, "NDRAW": 10_000, "ELECTION": "2016-11-07", "ROOT": ROOT}
exec(compile(ast.Module([n for n in cs.body if isinstance(n, ast.FunctionDef) and n.name in ("events", "test1", "jumps", "test_jump", "bh", "event_table")], []), "csanalysis", "exec"), ens)
T1 = ens["events"]()


class Safe:
    def wait_ok(self, _):
        return True


def run_events():
    full = {k: v.astype(float) for k, v in SC.items() if v.notna().sum() == len(F) and not primary_only(k)}
    fm = {k: v for k, v in full.items() if not exploratory(k)}; fe = {k: v for k, v in full.items() if exploratory(k)}
    et = ens["event_table"](fm, T1, Safe(), "pipeline_scores").assign(family="main BH family")
    if fe:
        et = pd.concat([et, ens["event_table"](fe, T1, Safe(), "pipeline_scores_exploratory").assign(family="exploratory BH family (own BH)")])
    ref = ens["event_table"]({"GT vote polarization": G.gt2_vote_polarization.astype(float), "GT dictionary (absolute)": G.gt2_dict_abs_excess.astype(float),
                              "GT1 canonical": G.gt1_excess.astype(float), "GT1 trimmed": G.gt1_trim1.astype(float)}, T1, Safe(), "ground_truths_rerun")
    old = pd.read_csv(r"D:\SNA_gt\crossside\event_tests.csv")
    old = old[(old.family == "C0_gt2_v4") & old.series.isin(["vote_gap_excess (signed, reference)", "dict_abs_gap_excess"])]
    chk = []
    for a, b, sign in (("GT vote polarization", "vote_gap_excess (signed, reference)", -1), ("GT dictionary (absolute)", "dict_abs_gap_excess", 1)):
        for t in ("2_jump_t", "3_jump_t+1"):
            n_ = ref[(ref.series == a) & (ref.variant == "all") & (ref.test == t)].iloc[0]
            o_ = old[(old.series == b) & (old.variant == "all") & (old.test == t)].iloc[0]
            chk.append({"series": a, "test": t, "effect_sd_rerun": n_.effect_sd, "effect_sd_final_table_signed": sign * o_.effect_sd,
                        "p_rerun": n_.p_main, "p_final": o_.p_main, "q_final_table": o_.bh_q})
    chk = pd.DataFrame(chk)
    assert np.allclose(chk.effect_sd_rerun, chk.effect_sd_final_table_signed, atol=1e-6), chk
    return et, ref, chk, (len(fm), len(fe))


def run_rq34():
    r3, r4 = [], []
    for size in ("5", "20"):
        a, b = f"B LLM binary signs {size}%", f"B VADER signs {size}%"
        if a in SC and b in SC:
            for g, glab in GTS:
                d_, l_, h_, p, n = delta(SC[a].to_numpy(float), SC[b].to_numpy(float), G[g].to_numpy(float))
                dd = delta(fdiff(SC[a]), fdiff(SC[b]), fdiff(G[g]))
                r3.append({"size": size + "%", "gt": g, "rho_llm": S.rho(SC[a], G[g]), "rho_vader": S.rho(SC[b], G[g]), "llm_minus_vader": d_, "ci_lo": l_, "ci_hi": h_,
                           "p_circ": p, "diff_delta": dd[0], "diff_lo": dd[1], "diff_hi": dd[2], "diff_p": dd[3], "weeks": n})
    for name, s in SC.items():
        if name == "A 5%" or s.notna().sum() < len(F):
            continue
        for g, glab in GTS:
            if primary_only(name) and g != "gt2_vote_polarization":
                continue
            d = S2.design(G[g].to_numpy(float), SC["A 5%"].to_numpy(float), s.to_numpy(float))
            f = S2.rolling_forecasts(d, init=20); m = S2.forecast_metrics(f).set_index("model")
            e = {k: v.set_index("t").err for k, v in f.groupby("model")}
            st, p, n = S2.dm_hln(e["combined"], e["a_only"], 1, "less"); st2, p2, _ = S2.dm_hln(e["b_only"], e["persistence"], 1, "less")
            r4.append({"score": name, "gt": g, "n_forecasts": n, "MAE_ratio_persistence_score_only": m.MAE_ratio_persistence["b_only"], "p_score_only_vs_persistence": p2,
                       "MAE_ratio_persistence_A_only": m.MAE_ratio_persistence["a_only"], "MAE_ratio_persistence_A_plus_score": m.MAE_ratio_persistence["combined"], "p_A_plus_score_vs_A_only": p})
    return pd.DataFrame(r3), pd.DataFrame(r4)


f2 = lambda v: "n/a" if pd.isna(v) else f"{v:+.2f}"
iv = lambda v, lo, hi: "n/a" if pd.isna(v) else f"{v:+.2f} [{lo:+.2f}, {hi:+.2f}]"


def table(R, g):
    L = ["| score | weeks | Spearman, levels [95% CI] | split-half reliability | minus A 5% [95% CI], circular-shift p | first differences [95% CI] | partial: left share + volume [95% CI] |", "|---|---|---|---|---|---|---|"]
    for _, r in R[R["gt"] == g].iterrows():
        vs = "—" if r.score == "A 5%" else f"{iv(r.delta_vs_A, r.delta_lo, r.delta_hi)}, p {r.p_circ_vs_A:.2f}"
        L.append(f"| {r.score} | {r.weeks} | {iv(r.rho, r.ci_lo, r.ci_hi)} | {r.reliability} | {vs} | {iv(r.rho_diff, r.diff_ci_lo, r.diff_ci_hi)} | {iv(r.partial_left_vol, r.partial_ci_lo, r.partial_ci_hi)} |")
    return L


def event_lines(et, names):
    L = ["| score | jump at event week (SD), p, q | jump week after (SD), p, q | without election: jump at t (SD), q |", "|---|---|---|---|"]
    for n in names:
        d = et[et.series == n].set_index(["variant", "test"])
        a, b, c_ = d.loc[("all", "2_jump_t")], d.loc[("all", "3_jump_t+1")], d.loc[("no_election", "2_jump_t")]
        L.append(f"| {n} | {a.effect_sd:+.2f}, {a.p_main:.4f}, {a.bh_q:.4f} | {b.effect_sd:+.2f}, {b.p_main:.4f}, {b.bh_q:.4f} | {c_.effect_sd:+.2f}, {c_.bh_q:.3f} |")
    return L


def main():
    t0 = time.time(); OUT.mkdir(parents=True, exist_ok=True)
    R = run_rows(); R.assign(tag="post-freeze").to_csv(OUT / "scores_by_gt.csv", index=False)
    et, ref, chk, nfam = run_events()
    pd.concat([et, ref]).assign(tag="post-freeze").to_csv(OUT / "events.csv", index=False); chk.to_csv(OUT / "events_reproduction_check.csv", index=False)
    r3, r4 = run_rq34(); r3.assign(tag="post-freeze").to_csv(OUT / "rq3.csv", index=False); r4.assign(tag="post-freeze").to_csv(OUT / "rq4.csv", index=False)
    L = ["# All scores in the ground-truth layout (post-freeze tables; GT package e298552ea126, unchanged)", "",
         f"Built {time.strftime('%F %T')}. Roles and rules: ../GT_ROLES.md. 5% A, B (LLM) and VADER numbers were frozen results; sentiment and W3 C are post-freeze exploratory; everything computed on the "
         "dictionary-absolute and trimmed GT1 columns and all event tests is new (post-freeze). No B-type score reaches reliability 0.5: treat every B-based correlation as exploratory. "
         f"A 20% source: {a20src.split('/')[-1]}.", "", "## 1. PRIMARY: vote polarization (RQ I)", ""]
    L += table(R, "gt2_vote_polarization")
    L += ["", f"## 2. Event validity: tier-1 events (main BH family: {nfam[0]} complete scores x 3 tests; exploratory family, own BH: {nfam[1]} scores)", ""]
    ok = [n for n in SC if SC[n].notna().sum() == len(F) and not primary_only(n)]
    L += event_lines(et, [n for n in ok if not exploratory(n)])
    L += ["", "Exploratory family (all other GCN v2 series and the A3 arm; BH within this family only; label: EXPLORATORY):", ""] + event_lines(et, [n for n in ok if exploratory(n)])
    L += ["", "Ground truths through the same functions (q within this 4-series family; the final table's own q for vote is 0.0009 at t):", ""]
    L += event_lines(ref, ["GT vote polarization", "GT dictionary (absolute)", "GT1 canonical", "GT1 trimmed"])
    L += ["", "## 3. SECONDARY: dictionary measure (absolute)", ""] + table(R, "gt2_dict_abs_excess")
    L += ["", f"## 4. GT1, canonical ({LABEL_GT1})", ""] + table(R, "gt1_excess")
    L += ["", f"## 5. GT1 without the top 1% largest threads ({LABEL_GT1})", "",
          f"Trimming removes a median {trim.n_threads_removed.median():.0f} threads a week holding {100 * trim.share_thread_user_removed.median():.0f}% of thread-user pairs; Spearman with canonical GT1 over weeks {S.rho(G.gt1_excess, G.gt1_trim1):.2f}.", ""] + table(R, "gt1_trim1")
    L += ["", "## RQ III: LLM binary signs minus VADER signs", "", "| size | ground truth | rho LLM | rho VADER | difference [95% CI], p | first differences: difference [95% CI], p |", "|---|---|---|---|---|---|"]
    for _, r in r3.iterrows():
        L.append(f"| {r['size']} | {r['gt']} | {r.rho_llm:+.2f} | {r.rho_vader:+.2f} | {iv(r.llm_minus_vader, r.ci_lo, r.ci_hi)}, p {r.p_circ:.2f} | {iv(r.diff_delta, r.diff_lo, r.diff_hi)}, p {r.diff_p:.2f} |")
    L += ["", "## RQ IV: one-week-ahead forecasts (primary vote GT; MAE relative to persistence; other GTs in rq4.csv)", "",
          "| score added to A | score only | p vs persistence | A only | A + score | p A+score vs A only |", "|---|---|---|---|---|---|"]
    for _, r in r4[r4["gt"] == "gt2_vote_polarization"].iterrows():
        L.append(f"| {r.score} | {r.MAE_ratio_persistence_score_only:.2f} | {r.p_score_only_vs_persistence:.2f} | {r.MAE_ratio_persistence_A_only:.2f} | {r.MAE_ratio_persistence_A_plus_score:.2f} | {r.p_A_plus_score_vs_A_only:.2f} |")
    L += ["", "Appendix series (controversy, cross-side, modularity, other GT1 variants): existing files in results/sentiment_B_e298552ea126/results/correlations.csv and the rq124 results."]
    (OUT / "LAYOUT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
    # FINAL: weeks used per series (the chain may still be updating the sentiment series; every series is named with its weeks)
    wk = pd.DataFrame([{"series": k, "n_weeks": int(v.notna().sum()), "first": v.dropna().index.min() if v.notna().any() else "", "last": v.dropna().index.max() if v.notna().any() else "",
                        "weeks": ";".join(v.dropna().index)} for k, v in SC.items()])
    wk.to_csv(OUT / "weeks_used_per_series.csv", index=False)
    L = ["", "## Weeks used per series (final run)", "", f"Sentiment-B 20% source: {SNAPINFO}.", "",
         "Series with fewer than 51 weeks are scored on their available weeks only (rho rows) and are excluded from the event tests (complete series only). Full week lists: weeks_used_per_series.csv.", "",
         "| series | weeks | first | last |", "|---|---|---|---|"] + [f"| {r.series} | {r.n_weeks} | {r['first']} | {r['last']} |" for _, r in wk.iterrows()]
    with open(OUT / "LAYOUT.md", "a", encoding="utf-8") as fh:
        fh.write(chr(10).join(L) + chr(10))
