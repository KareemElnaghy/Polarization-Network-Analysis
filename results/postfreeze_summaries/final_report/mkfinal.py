"""Builds D:/SNA_final/reports/FINAL_RESULTS.md from the result files (no number is typed by hand except where marked)."""
import sys, ast
from pathlib import Path
import numpy as np, pandas as pd
REPO = Path(r"C:/Users/admin/Desktop/SNA/Polarization-Network-Analysis"); P = REPO / "results/postfreeze_summaries"; D = Path("D:/SNA_final")
sys.path.insert(0, "D:/analysis_v3/repo")
from rq3 import stats as S
O = []; w = O.append
LAY = P / "gt_layout/final_all20"; G20 = P / "W3b_gcn_c_v2/gt_eval_20pct"
f2 = lambda x: "-" if pd.isna(x) else f"{x:+.2f}"
f3 = lambda x: "-" if pd.isna(x) else f"{x:.3f}"
ci = lambda r, lo, hi: "-" if pd.isna(r) else f"{r:+.2f} [{lo:+.2f}, {hi:+.2f}]"
auc = lambda a, lo, hi: "-" if pd.isna(a) else f"{a:.3f} [{lo:.3f}, {hi:.3f}]"


def table(head, rows):
    w("| " + " | ".join(head) + " |"); w("|" + "---|" * len(head))
    for r in rows: w("| " + " | ".join(str(x) for x in r) + " |")
    w("")


def src(path, status): w(f"Source: `{path}`. **{status}**\n")


def boot2(a, b, y, B=5000, L=4):
    """paired moving-block bootstrap of rho(a,y) - rho(b,y)"""
    m = ~(np.isnan(a) | np.isnan(b) | np.isnan(y)); a, b, y = a[m], b[m], y[m]; n = len(y); rng = np.random.default_rng(0); o = []
    for _ in range(B):
        s = rng.integers(0, n - L + 1, int(np.ceil(n / L))); j = (s[:, None] + np.arange(L)).ravel()[:n]
        o.append(S.rho(a[j], y[j]) - S.rho(b[j], y[j]))
    return S.rho(a, y) - S.rho(b, y), *np.nanpercentile(o, [2.5, 97.5])


def boot1(a, y, B=5000, L=4):
    m = ~(np.isnan(a) | np.isnan(y)); a, y = a[m], y[m]; n = len(y); rng = np.random.default_rng(0); o = []
    for _ in range(B):
        s = rng.integers(0, n - L + 1, int(np.ceil(n / L))); j = (s[:, None] + np.arange(L)).ravel()[:n]; o.append(S.rho(a[j], y[j]))
    return S.rho(a, y), *np.nanpercentile(o, [2.5, 97.5])


SC = pd.read_csv(LAY / "scores_by_gt.csv"); V = SC[SC["gt"] == "gt2_vote_polarization"].set_index("score")
EV = pd.read_csv(LAY / "events.csv")
WK = pd.read_csv(LAY / "weekly_scores_all.csv", index_col=0); WK.index = WK.index.astype(str).str[:10]
AX = pd.read_csv(D / "reports/final_inputs/auc_extra.csv").set_index("series")
TW = pd.read_csv(D / "reports/final_inputs/targets_all.csv", dtype={"week": str}).set_index("week"); TW.index = TW.index.str[:10]


def gt_rows(names):
    out = []
    for lab, s in names:
        if s not in V.index: out.append([lab] + ["not in layout"] + ["-"] * 5); continue
        r = V.loc[s]
        rel = r.reliability if not pd.isna(r.reliability) else "-"
        out.append([lab, int(r.weeks), ci(r.rho, r.ci_lo, r.ci_hi), ci(r.partial_left_vol, r.partial_ci_lo, r.partial_ci_hi), ci(r.rho_diff, r.diff_ci_lo, r.diff_ci_hi),
                    ci(r.delta_vs_A, r.delta_lo, r.delta_hi) + ("" if pd.isna(r.p_circ_vs_A) else f", p {r.p_circ_vs_A:.2f}"), rel])
    return out


GH = ["series", "weeks", "rho vote GT [95% CI]", "residual (left share + volume)", "first differences", "minus A 5% [CI], circular-shift p", "reliability"]


def event_rows(names):
    e = EV[EV.series.isin([s for _, s in names]) & (EV.tier.astype(str) == "tier1") & (EV.variant.astype(str) == "all")]
    out = []
    for lab, s in names:
        x = e[e.series == s]
        for _, r in x.iterrows():
            p = r.p_main
            out.append([lab, r.family, r.test, f"{r.effect:+.3f}", r.direction, f"{p:.3f}", f"{r.bh_q:.3f}"])
    return out


EH = ["series", "BH family", "test (tier-1 events)", "effect", "direction", "p", "BH q"]

w("# FINAL RESULTS: everything since Fri 4 Dec 00:27")
w("Generated 7 Dec 2026. Ground truth: frozen package sha256 `e298552ea126...`. **All of it was produced after the pre-registration freeze, so none is confirmatory.**")
w("Status column meaning: **pre-specified (post-freeze)** = settings and tests written in a RULES file before the thing was scored; **exploratory** = added or defined after other results were seen, or underpowered by design. Spearman rho; 95% CIs from moving-block bootstrap over weeks (block 4; monthly block 2).\n")

# 1
w("## 1. GCN 20% weekly (Pipeline C v2)")
w("**Chosen config** (successive halving on held-out side AUC only, no ground truth): hidden 32, 2 layers, dropout 0.3, soft weights, label trick on; round-2 AUC .692.")
src("W3b_gcn_c_v2/RULES.md, gt_eval_20pct/{chosen.json, auc_round1.csv, round2_cells.json}", "Pre-specified (post-freeze)")
A = pd.read_csv(G20 / "auc_variants_20pct.csv")
rows = [[r.variant, auc(r.auc, r.lo, r.hi) if not pd.isna(r.auc) else f"silver target {auc(r.auc_heldout_silver_target, r.lo, r.hi)}",
         "-" if pd.isna(r.delta_signed_minus) else f"{r.delta_signed_minus:+.3f} [{r.delta_lo:+.3f}, {r.delta_hi:+.3f}]",
         auc(r.auc_silver_unknown, r.silver_lo, r.silver_hi)] for _, r in A.iterrows()]
s = AX.loc["20pct 5%-config sensitivity"]
rows.append(["**Sensitivity: fixed 5% config** (h16, 2 layers, d 0.3, soft, label trick)", auc(s.auc_A_side, s.lo, s.hi), "-", auc(s.auc_silver_noA, s.silver_lo, s.silver_hi)])
table(["variant", "held-out AUC, A side [CI]", "signed minus variant [CI]", "AUC vs silver, users with no A side [CI]"], rows)
src("gt_eval_20pct/auc_variants_20pct.csv; sensitivity row: final_inputs/auc_extra.csv", "Pre-specified (post-freeze). The sensitivity row was pre-specified on 4 Dec but only run on 7 Dec, after the GT results were known.")
names = [("signed S1 (primary)", "C2 signed S1 20%"), ("no graph", "C2 no-graph S1 20%"), ("unsigned", "C2 unsigned S1 20%"), ("shuffled signs", "C2 shuffled S1 20%"), ("leaky", "C2 leaky S1 20%"), ("silver-trained", "C2 silver S1 20%"),
         ("signed, predicted sides", "C2 signed S1, predicted sides 20%"), ("signed S1b", "C2 signed S1b 20%"), ("signed S2", "C2 signed S2 20%"), ("signed S3", "C2 signed S3 20%"), ("A 20% (comparison)", "A 20% (finished weeks)"), ("B LLM 20% (comparison)", "B LLM (P_B) 20%")]
w("**Ground-truth evaluation**")
table(GH, gt_rows(names))
src("gt_layout/final_all20/scores_by_gt.csv", "Exploratory (20% GCN series are in the exploratory event family)")
rel = pd.read_csv(G20 / "reliability_refit_20pct.csv")
w("**Reliability method: confirmed.** The .93 for signed S1 is the refit-per-half method (side map retrained on each half, 5 folds x 1 model seed per half, 5 split seeds). The reliability column above (e.g. .96) is the older version without refit and is overstated; quote the table below.")
table(["variant", "score", "split-half reliability (refit)", "seeds"], [[r.variant, r.score, f3(r.reliability_SB), int(r.seeds)] for _, r in rel.iterrows()])
src("gt_eval_20pct/reliability_refit_20pct.csv", "Pre-specified (post-freeze)")
w("**Four targets** (T0 raw; T1 residual, rank version; T2 fixed panel of users active in >= 26 weeks; T3 post-stratified to the year-average side mix). T2/T3 also change the replies the score is computed on.")
vk = {"signed": "C_signed__h32_l2_d0.3_soft_lt", "no graph": "C_mlp__h32_l2_d0.3_na", "unsigned": "C_unsigned__h32_l2_d0.3_soft_lt", "shuffled signs": "C_shuffled__h32_l2_d0.3_soft_lt", "leaky": "C_leaky__h32_l2_d0.3_soft_lt"}
tcols = {t: [c for c in TW.columns if c.upper().startswith(t)] for t in ("T0", "T1", "T2", "T3")}
assert all(len(v) >= 1 for v in tcols.values()), (list(TW.columns))
rows = []
for lab, d in vk.items():
    x = pd.read_csv(next((D / f"reports/final_inputs/var_{d}").glob("*.csv")), dtype={"week": str})
    row = [lab]
    for t in ("T0", "T1", "T2", "T3"):
        inp = "base" if t in ("T0", "T1") else t
        a = x[x.input == inp].set_index("week").S1.reindex(TW.index).to_numpy(float)
        row.append(ci(*boot1(a, TW[tcols[t][0]].to_numpy(float))))
    rows.append(row)
table(["variant (S1)", "T0 raw", "T1 residual", "T2 fixed panel", "T3 post-stratified"], rows)
src("final_inputs/var_*/ + final_inputs/targets_all.csv (spec-curve targets)", "Signed row = pre-specified spec-curve baseline; other variants computed 7 Dec for this report (exploratory)")
w("**Events**")
table(EH, event_rows(names[:2] + [("A 20%", "A 20% (finished weeks)")]))
src("gt_layout/final_all20/events.csv", "Exploratory for the GCN series (own BH family)")

# 2
w("## 2. Monthly 20% (n = 12 months: suggestive only)")
am = pd.read_csv(P / "W3b_gcn_c_v2/monthly_20pct/auc_monthly_20pct.csv")
table(["GCN variant", "held-out AUC [CI]", "signed minus variant [CI]"], [[r.variant, auc(r.auc, r.lo, r.hi), "-" if pd.isna(r.signed_minus) else f"{r.signed_minus:+.3f} [{r.d_lo:+.3f}, {r.d_hi:+.3f}]"] for _, r in am.iterrows()])
src("W3b_gcn_c_v2/monthly_20pct/auc_monthly_20pct.csv", "Exploratory")
mr = pd.read_csv(P / "monthly20/monthly20_rho.csv"); mrel = pd.read_csv(P / "monthly20/monthly20_reliability.csv").set_index("arm")
gr = pd.read_csv(D / "speccurve/monthly_gcn_rho.csv"); grel = pd.read_csv(P / "monthly20/gcn_halves/monthly_reliability_refit_20pct.csv")
get = lambda d, t: ci(*d[d.target == t][["rho", "lo", "hi"]].iloc[0]) if len(d[d.target == t]) else "-"
rows = []
for a in mr.arm.unique():
    d = mr[mr.arm == a]
    rows.append([a, get(d, "vote GT"), get(d, "vote GT residual"), f"{mrel.reliability_SB[a]:.3f} ({int(mrel.seeds[a])} seeds)" if a in mrel.index else "not run"])
for v in gr.variant.unique():
    d = gr[(gr.variant == v) & (gr.score == "S1")]
    key = {"C_signed": "signed", "C_unsigned": "unsigned", "C_shuffled": "shuffled", "C_mlp": "mlp|nograph|no"}.get(v, v)
    g = grel[(grel.score == "S1") & grel.variant.str.contains(key)]
    rows.append(["GCN " + v, get(d, "vote GT"), get(d, "vote GT residual"), f"{g.reliability_SB.iloc[0]:.3f} (5 seeds, refit)" if len(g) else "-"])
table(["pipeline (monthly, 20%)", "rho vote GT [CI]", "rho residual [CI]", "split-half reliability"], rows)
src("monthly20/{monthly20_rho, monthly20_reliability, gcn_halves/...}.csv; D:/SNA_final/speccurve/monthly_gcn_rho.csv", "Exploratory. Only B-LLM's CI excludes 0 (lower bound about 0; no multiplicity correction). Series and GT both trend over the year.")

# 3
w("## 3. B full + A 20% (28 early-stopped, non-random weeks)")
w("**Join:** all 1,568,509 A 20% reply comments are in B full (100%, 28 weeks); GT comment match 99.996% with identical source and target; B labels (two stores) cover 96.4% of full-week replies. Users: 44.5% of user-weeks have an A1 label, 21.4% a usable A2 side.")
src("gcn_bfull_a20/{join_by_week, bfull_union_coverage, join_gt_bfull}.csv (figures from the join check report)", "Descriptive")
rows = [[k, int(r.weeks), auc(r.auc_A_side, r.lo, r.hi), auc(r.auc_silver_noA, r.silver_lo, r.silver_hi), f"{int(r.labelled_user_weeks):,} / {int(r.silver_noA_user_weeks):,}"]
        for k, r in AX.iterrows() if k.startswith("B full") or k.endswith("B-full weeks")]
table(["model", "weeks", "AUC, users WITH an A side [CI]", "AUC vs silver, users WITHOUT [CI]", "user-weeks with / without"], rows)
src("final_inputs/auc_extra.csv", "Exploratory. AUC is weighted by labelled users per week (a plain weekly mean gives slightly lower values, e.g. .693). 'With/without A text' is read as with/without an A side label; the without group can only be scored against silver (partisan-subreddit) sides.")
bn = [("signed S1", "C2 signed S1 B-full+A20 (28 B-full weeks)"), ("no graph S1", "C2 no-graph S1 B-full+A20 (28 B-full weeks)"), ("signed, predicted sides", "C2 signed predicted sides B-full+A20 (28 B-full weeks)")]
table(GH, gt_rows(bn))
br = pd.read_csv(P / "gcn_bfull_a20/reliability_refit_bfull_a20.csv")
w('**Split-half reliability, side map refit per half:**'); table(['variant', 'score', 'reliability (Spearman-Brown)', 'seeds'], [[r.variant, r.score, f3(r.reliability_SB), int(r.seeds)] for _, r in br.iterrows()])
src("gt_layout/final_all20/scores_by_gt.csv; gcn_bfull_a20/reliability_refit_bfull_a20.csv", "Exploratory. The reliability column in the GT table is not the refit one. The B-full GT script ran once before its rules addendum. No-graph halves use hidden 32; the scored no-graph series uses hidden 64.")

# 4
w("## 4. GCN A3 arm and A3-signed B (20%)")
s = AX.loc["A3 arm signed"]; m = AX.loc["20pct signed (chosen)"]
table(["model", "AUC, A side [CI]", "AUC vs silver, no A side [CI]"], [["GCN, A3 edge signs", auc(s.auc_A_side, s.lo, s.hi), auc(s.auc_silver_noA, s.silver_lo, s.silver_hi)], ["GCN, B edge signs (main)", auc(m.auc_A_side, m.lo, m.hi), auc(m.auc_silver_noA, m.silver_lo, m.silver_hi)]])
an = [("GCN A3 arm S1", "C2 A3arm signed S1 20%"), ("GCN A3 arm S1b", "C2 A3arm signed S1b 20%"), ("GCN A3 arm S3", "C2 A3arm signed S3 20%"), ("B with A3 signs 20%", "B A3 signs 20%"), ("B with A3 signs 5% (primary A3 series)", "B A3 signs 5%")]
table(GH, gt_rows(an))
ar = pd.read_csv(P / "gcn_a3arm/reliability_refit_a3arm_20pct.csv")
w('**Split-half reliability, side map refit per half:**'); table(['variant', 'score', 'reliability (Spearman-Brown)', 'seeds'], [[r.variant, r.score, f3(r.reliability_SB), int(r.seeds)] for _, r in ar.iterrows()])
w("B with A3 signs 20%: split-half reliability .165 (3 seeds; typed from RUNNING_SUMMARY, source `D:/SNA_final/a3signs/`).\n")
table(EH, event_rows(an))
src("final_inputs/auc_extra.csv; gt_layout/final_all20/{scores_by_gt, events}.csv; gcn_a3arm/reliability_refit_a3arm_20pct.csv", "Exploratory, except B A3 signs 5%, which was pre-declared as a main-event-family member. A3 shares model error with the A labels. The reliability column in the GT table (GCN rows) is without refit and overstated; use the refit table.")

# 5
w("## 5. RQ III at 20%: which reply signs (Pipeline B)")
rq = [("LLM binary signs", "B LLM binary signs 20%"), ("LLM soft (P_B)", "B LLM (P_B) 20%"), ("A3 signs (soft)", "B A3 signs 20%"), ("VADER signs", "B VADER signs 20%"), ("VADER soft", "B VADER soft 20%"),
      ("RoBERTa hard", "B RoBERTa hard 20%"), ("RoBERTa soft", "B RoBERTa soft 20%"), ("toxicity hard", "B toxicity hard 20%"), ("toxicity soft", "B toxicity soft 20%")]
y = TW[tcols["T0"][0]]
base = WK["B LLM binary signs 20%"].reindex(y.index).to_numpy(float)
rows = []
for lab, s in rq:
    r = V.loc[s]; d = "-"
    if s != "B LLM binary signs 20%":
        e, lo, hi = boot2(base, WK[s].reindex(y.index).to_numpy(float), y.to_numpy(float)); d = ci(e, lo, hi)
    rows.append([lab, int(r.weeks), ci(r.rho, r.ci_lo, r.ci_hi), ci(r.partial_left_vol, r.partial_ci_lo, r.partial_ci_hi), ci(r.rho_diff, r.diff_ci_lo, r.diff_ci_hi), "-" if pd.isna(r.reliability) else r.reliability, d])
table(["signs", "weeks", "rho vote GT", "residual", "first differences", "reliability", "LLM binary minus this [CI]"], rows)
rq3 = pd.read_csv(LAY / "rq3.csv"); r = rq3[(rq3["size"] == "20%") & (rq3["gt"] == "gt2_vote_polarization")].iloc[0]
w(f"Pre-registered RQ III contrast, LLM binary minus VADER signs at 20%: {ci(r.llm_minus_vader, r.ci_lo, r.ci_hi)}, circular-shift p {r.p_circ:.3f}; first differences {ci(r.diff_delta, r.diff_lo, r.diff_hi)}.\n")
src("gt_layout/final_all20/{scores_by_gt, rq3}.csv; last column computed for this report from weekly_scores_all.csv", "The LLM-vs-VADER contrast is the pre-registered test form (computed post-freeze); all other rows exploratory. No B series reaches reliability .5.")

# 6
w("## 6. Specification curves")
rows = []
a = pd.read_csv(P / "speccurve_A/summary.csv")
for sz in ("5pct", "20pct"):
    for _, r in a[a["size"] == sz].iterrows():
        rows.append([f"A {sz}", r.target, int(r.n_specs), f"{r.median_rho:+.2f}", f"{r.share_CI_excludes_0:.0%}", f"{r.min_rho:+.2f} to {r.max_rho:+.2f}"])
for nm, p in [("C 5pct", "speccurve_C/5pct/speccurve_C_5pct_summary.csv"), ("C 20pct", "speccurve_C/20pct/speccurve_C_20pct_summary.csv"), ("B 5pct", "speccurve_B5/speccurve_B_5pct_summary.csv"), ("B 20pct", "speccurve_B20/speccurve_B_20pct_summary.csv")]:
    d = pd.read_csv(P / p, index_col=0)
    for t, r in d.iterrows():
        rows.append([nm, t, int(r.n_specs), f"{r.median_rho:+.2f}", f"{r.share_ci_excl_0:.0%}", f"{r.min_rho:+.2f} to {r.max_rho:+.2f}"])
table(["pipeline", "target", "specs x targets", "median rho", "CI excludes 0", "range"], rows)
w("Figures (under `results/postfreeze_summaries/`): speccurve_A/speccurve_A_{5pct,20pct}.png; speccurve_C/{5pct,20pct}/speccurve_C_*.png; speccurve_B5/speccurve_B_5pct.png; speccurve_B20/speccurve_B_20pct.png.\n")
src("speccurve_*/ summaries; rules D:/SNA_final/speccurve/RULES*.md", "Pre-specified (post-freeze): every spec ran and is reported; do not quote the best one. A's F1 omits stance confidence (not stored).")

# 7
w("## 7. Perturbations and synthetic check")
table(["item", "one-line result", "figures (under results/postfreeze_summaries/)"], [
    ["B 5% (stage 1)", "Unreadable: baseline rho -.05, reliability .09; all settings -.14 to +.13", "perturb/stage1/"],
    ["B 20%", "Baseline .23 at R=5 (R=20: .32, reliability .18); dropout .07 to .11 (10-50%), sign shuffle -.15, rewiring -.04", "perturb_stage2/fig_B20_*.png"],
    ["C 5%", "Baseline .49; holds to 70% dropout; falls at 90% (.16), rewiring (.12), sign shuffle (.03)", "perturb_stage2/fig_C5_*.png"],
    ["C 20%", "Baseline .59; 90% dropout .56; rewiring .16, sign shuffle .18 (3 draws)", "perturb_stage2/fig_C20_*.png"],
    ["Synthetic signed SBM", "No cell met rho >= .9; at B's sign accuracy P_B barely moves at 5%; C's ordering comes from noisy labels, not the graph", "sbm/fig_sbm_recovery.png"]])
src("perturb_stage2/perturb_table_*.csv, REPORT.md; perturb/; sbm/summary_rho.csv (lines typed from those reports)", "Pre-specified (post-freeze); effect sizes only, no p-values. C window settings not run.")
sb = pd.read_csv(P / "sbm/summary_rho.csv")
sb = sb[sb.score.isin(["P_B", "C_signed S1", "C_mlp S1 (no graph)"])]
accs = ["acc100", "accB73", "accA3_70", "acc50"]
table(["score", "density", "sign accuracy 1.00", ".73 (B)", ".70 (A3)", ".50"], [[a, b] + [f"{g.set_index('acc').rho_pi_score.get(c, np.nan):.2f}" for c in accs] for (a, b), g in sb.groupby(["score", "density"])])
w("Cells = Spearman rho between planted polarization and the score.")
w("")

# 8
w("## 8. LLM self-consistency (2,000 pairs)")
table(["label", "same prompt, temp 0, 3 repeats (Fleiss kappa)", "temp 0.7, new seeds (Fleiss kappa)", "new seed + paraphrased prompt (agreement / kappa vs stored)"], [
    ["A side (final stance)", ".876 [.859, .894]", ".405", ".841 / .511"], ["A3 agreement", ".993", ".527", ".875 / .638"], ["B agreement", ".980 [.973, .986]", ".538", ".927 / .869"]])
src("selfcons/summary.md (typed from it)", "Exploratory. The paraphrase arm is one repeat with our own paraphrases, no CI. Reproducibility is not validity.")

# 9
w("## 9. Freeze status")
w("- **The Sat 5 Dec ~20:00 final freeze was NOT done.** No freeze package, tag or manifest was made; work was extended by Yasmina's approval on 6 Dec and results were produced until 7 Dec.")
w("- **Ground-truth package:** frozen (declared by the user, marker 29 Nov 02:48), `D:/SNA_gt/final/ground_truth_final_weekly.csv`, sha256 `e298552ea126553b2fd09fd0e62a0a4d9494a4de0f0156c5699a4f7fad34fc6b`.")
w("- Pre-registration tags in the repo: `eval-spec-v1` (31 Oct), `prereg-final-v1` (11 Nov).")
w("- State of the post-freeze results: branch `postfreeze-final`.\n")
w("## Also produced (not tabled here)")
w("- Final layout also scores every series on the secondary dictionary GT and both GT1 columns, plus RQ IV forecasts: `results/postfreeze_summaries/gt_layout/final_all20/{LAYOUT.md, rq4.csv}`.")
w("- Labelling completed at the 4 Dec cutoff: B full 28 weeks, A 20% 53 weeks, A full 1 week (`results/postfreeze_exploratory/completed_at_cutoff.csv`).")
w("")
w("## Not run")
w("- Human-label recomputation: sheets not returned (`D:/SNA_final/human_val/recompute.py` is ready). The 100-item reference set is a model-drafted reference.")
w("- C window (2/4 week) perturbations: pooled-week A labels cannot be rebuilt from the weekly caches.")
(D / "reports/FINAL_RESULTS.md").write_text("\n".join(O), encoding="utf-8")
print("lines", len(O)); print("targets cols", list(TW.columns))
