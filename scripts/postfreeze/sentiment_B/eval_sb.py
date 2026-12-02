"""Sentiment-B evaluation (post-freeze, exploratory, not part of the frozen results; GT package sha256 e298552ea126...).
Scored exactly like P_B: final GT package (load_gt.py, manifest roles), 51 full weeks, Spearman on weekly levels (primary) and first
differences, one-sided circular-shift p per correlation (rq3.stats), plain and left-share / log-volume / both partial Spearman with
moving-block bootstrap CIs (rq124.partial_controls rule), deltas vs P_B and P_A on the SAME weeks (paired block bootstrap CI, two-sided
circular-shift p, rq124.stats2), split-half reliability (Spearman-Brown of the mean over seeds), size effect on completed full weeks,
RQ IV (rq124.stats2 harness: expanding window, 20 initial, DM-HLN one-sided, combined A + sentiment-B vs A-only).
Writes results/sentiment_B_e298552ea126/results/ and mirrors to D:\\sentiment_B_e298552ea126\\results_mirror\\."""
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import sb  # noqa: E402

sys.path.insert(0, str(sb.RQ3REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
from rq3 import stats as S  # noqa: E402
from rq3.evaluate_gt import tr  # noqa: E402
import stats2 as S2  # noqa: E402  (copy of ~/analysis_v3/repo/rq124/stats2.py, unchanged)
import pcontrols as PC  # noqa: E402  (pspear/boot copied from rq124/partial_controls.py, unchanged)

sys.path.insert(0, r"D:\SNA_gt\final")
from load_gt import load_gt  # noqa: E402

RES = sb.OUT / "results"
MIR = sb.W / "results_mirror"
REF = sb.W / "ref"
NB, BLOCK = 5000, 4
SENT = ["rob_soft", "rob_hard", "vader_soft", "vader3", "tox_soft", "tox_hard"]
PRIMARY_ARM = "rob_soft"
HARD = {"rob_hard", "vader3", "tox_hard"}


def man():
    return json.loads(Path(r"D:\SNA_gt\final\manifest.json").read_text(encoding="utf-8"))


def gt():
    g = load_gt(full_weeks_only=True)
    g["week"] = g.week_start.astype(str).str[:10]
    return g.set_index("week")


def read_point(size, arm):
    """Weekly P_B-type score of an arm at a size. Own outputs first; RQ III point outputs for llm_cont / llm_bin / vader3 at 5% and 20%."""
    fs = glob.glob(str(sb.WK / f"score/{size}/{arm}/point__*.parquet"))
    if not fs and size in sb.RQ3W and arm in ("llm_cont", "llm_bin", "vader3"):
        fs = glob.glob(str(sb.RQ3W[size] / f"week=*/point__{arm}.parquet"))
    if not fs:
        return pd.DataFrame()
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d["week"] = d.week.astype(str)
    return d.drop_duplicates("week", keep="last").set_index("week")


def read_split(size, arm):
    fs = glob.glob(str(sb.WK / f"score/{size}/{arm}/split__*.parquet"))
    d = [pd.read_parquet(f) for f in fs]
    if size in sb.RQ3W and arm in ("llm_cont", "llm_bin", "vader3"):   # RQ III seed 0
        d += [pd.read_parquet(f) for f in glob.glob(str(sb.RQ3W[size] / f"week=*/split__{arm}__s0.parquet"))]
    if size == "5pct" and arm in ("llm_cont", "llm_bin"):              # rq124 b_split seeds 0-4 (copy from the 4080)
        d += [pd.read_parquet(f) for f in glob.glob(str(REF / f"b_split/weekly/week=*/split__{arm}__s*.parquet"))]
    if size == "20pct" and arm == "llm_cont":                           # split20 seeds 0-4
        d += [pd.read_parquet(f).assign(seed=lambda x: x.seed) for f in glob.glob(str(REF / "results/split20/parts/*.parquet"))]
    if not d:
        return pd.DataFrame()
    d = pd.concat(d, ignore_index=True)
    d["week"] = d.week.astype(str)
    d["seed"] = d.seed.astype(int)
    return d.drop_duplicates(["week", "seed", "half"], keep="first")


def reliability(size, arm, F):
    d = read_split(size, arm)
    if d.empty:
        return None
    rows = []
    for s, g in d.groupby("seed"):
        h0 = g[g.half == 0].set_index("week").P_B.reindex(F)
        h1 = g[g.half == 1].set_index("week").P_B.reindex(F)
        n = int((h0.notna() & h1.notna()).sum())
        rows.append({"seed": int(s), "n_weeks": n, "r": S.rho(h0, h1)})
    p = pd.DataFrame(rows)
    full = p[p.n_weeks == len(F)]
    use = full if len(full) else p[p.n_weeks == p.n_weeks.max()]
    rm = float(use.r.mean())
    return {"size": size, "score": arm, "seeds": len(use), "seed_list": ",".join(map(str, use.seed)), "n_weeks": int(use.n_weeks.min()),
            "complete_51": bool(len(full)), "r_mean": rm, "reliability_SB": S.spearman_brown(rm), "flag": "UNRELIABLE" if S.spearman_brown(rm) < 0.5 else ""}


def a_series():
    a5 = pd.read_csv(REF / "weekly/A_final_af90107326d8.csv", dtype={"week": str}).set_index("week").P_A
    try:
        p = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "sna-ubuntu",
                            "f=$(ls -t ~/analysis_v3/rq124_5pct/results/compare_5v20/A20_final_*.csv | head -1); echo $f; cat $f"],
                           capture_output=True, text=True, timeout=60, creationflags=0x08000000)
        lines = p.stdout.splitlines()
        a20 = pd.read_csv(io.StringIO("\n".join(lines[1:])), dtype={"week": str}).set_index("week").P_A
        src = lines[0]
    except Exception:
        a20 = pd.read_csv(REF / "results/compare_5v20/A20_final_7a01687f1c16.csv", dtype={"week": str}).set_index("week").P_A
        src = "ref copy A20_final_7a01687f1c16.csv"
    return a5, a20, src


def main():
    t0 = time.time()
    RES.mkdir(parents=True, exist_ok=True)
    M = man()
    G = gt()
    F = sb.weeks_full()
    G = G.reindex(F)
    series = {n: s for n, s in M["series"].items() if s.get("column", n) in G.columns}
    prim = ["gt2_vote_polarization", "gt1_excess"]
    ctl = pd.read_csv(REF / "inputs/gt_final/e298552ea126/package/regression_control.csv", dtype={"week_start": str})
    ctl["week"] = ctl.week_start.str[:10]
    ctl = ctl.set_index("week").reindex(F)
    Z = {"plain": None, "left": ctl[["left_share"]].to_numpy(float), "vol": np.log(ctl[["n_replies"]].to_numpy(float)),
         "both": np.c_[ctl.left_share.to_numpy(float), np.log(ctl.n_replies.to_numpy(float))]}
    a5, a20, a20src = a_series()

    # ---------------- weekly score tables
    W_ = {}
    for size in ("5pct", "20pct", "full"):
        cols = {}
        for arm in SENT + ["llm_cont", "llm_bin"]:
            d = read_point(size, arm)
            if not d.empty:
                cols[f"P_B[{arm}]"] = d.P_B
                cols[f"neg_share[{arm}]"] = d.neg_share
        if not cols:
            continue
        t = pd.DataFrame(cols)
        t.index.name = "week"
        t = t.reindex(sorted(t.index))
        W_[size] = t
        t.assign(tag=sb.TAG).to_csv(RES / f"weekly_scores_{size}.csv")

    # ---------------- correlations (E3 style) + partial controls + deltas + reliability
    corr, part, delt, rel = [], [], [], []
    for size in ("5pct", "20pct"):
        if size not in W_:
            continue
        t = W_[size].reindex(F)
        scores = {c: t[c] for c in t.columns if c.startswith("P_B[")}
        scores["P_A (5%)"] = a5.reindex(F)
        if size == "20pct":
            scores["P_A (20%, A20 weeks)"] = a20.reindex(F)
        for name, x in scores.items():
            x = x.to_numpy(float)
            nw = int(np.isfinite(x).sum())
            for g in series:
                y = G[series[g].get("column", g)].to_numpy(float)
                for mode in ("levels", "diff"):
                    xx, yy = tr(x, mode), tr(y, mode)
                    corr.append({"size": size, "score": name, "gt": g, "gt_role": series[g]["role"], "mode": mode, "n_weeks": nw,
                                 "spearman": S.rho(xx, yy), "p_circ_one_sided": S.circ_shift_p_rho(xx, yy) if nw == len(F) else np.nan})
            if nw >= 20:
                for g in prim:
                    y = G[g].to_numpy(float)
                    row = {"size": size, "score": name, "gt": g, "n_weeks": nw}
                    for k, z in Z.items():
                        row[f"rho_{k}"] = PC.pspear(x, y, z)
                        row[f"ci_lo_{k}"], row[f"ci_hi_{k}"] = PC.boot(x, y, z)
                    part.append(row)
        # deltas on the SAME weeks: sentiment arm vs P_B (llm_cont = pre-registered P_B; llm_bin beside for the hard arms) and vs P_A
        refs = {"P_B[llm_cont]": scores.get("P_B[llm_cont]"), "P_B[llm_bin]": scores.get("P_B[llm_bin]"), "P_A (5%)": scores["P_A (5%)"]}
        if size == "20pct":
            refs["P_A (20%, A20 weeks)"] = scores["P_A (20%, A20 weeks)"]
        for arm in SENT:
            c = f"P_B[{arm}]"
            if c not in scores:
                continue
            for rn, rx in refs.items():
                if rx is None or (rn == "P_B[llm_bin]" and arm not in HARD):
                    continue
                ok = scores[c].notna() & rx.notna()
                wk = [w for w, o in zip(F, ok) if o]
                if len(wk) < 10:
                    continue
                contiguous = len(wk) == len(F)
                for g in prim:
                    for mode in ("levels", "diff"):
                        a_ = tr(scores[c].reindex(wk).to_numpy(float), mode)
                        b_ = tr(rx.reindex(wk).to_numpy(float), mode)
                        y_ = tr(G.loc[wk, g].to_numpy(float), mode)
                        stat = lambda p, q, z: S.rho(p, z) - S.rho(q, z)
                        pt, lo, hi = S.block_boot(stat, [a_, b_, y_], NB, BLOCK, 0)
                        pc_ = S2.circ_p_delta_two_sided(a_, b_, y_)[0]
                        delt.append({"size": size, "arm": arm, "vs": rn, "gt": g, "mode": mode, "n_weeks": len(wk), "weeks_contiguous_51": contiguous,
                                     "rho_arm": S.rho(a_, y_), "rho_ref": S.rho(b_, y_), "delta_arm_minus_ref": pt, "ci_lo": lo, "ci_hi": hi,
                                     "p_circ_two_sided": pc_, "note": "" if contiguous else "weeks not the full contiguous 51: circular-shift p only indicative"})
        for arm in SENT + ["llm_cont", "llm_bin"]:
            r = reliability(size, arm, F)
            if r:
                rel.append(r)

    # ---------------- full weeks and size effect (descriptive)
    size_rows, full_corr = [], []
    if "full" in W_:
        fw = [w for w in W_["full"].index if w in F]
        dr = sb.BFULL.parent / "results/bfull/density_rows.csv"
        dens = pd.read_csv(dr, dtype={"week": str}) if dr.exists() else pd.DataFrame()
        ck = dens[(dens.kind == "checkpoint") & (dens.coverage_threads >= 0.999)].groupby("week").tail(1).set_index("week") if len(dens) else pd.DataFrame()
        for w in fw:
            for arm in SENT + ["llm_cont", "llm_bin"]:
                c = f"P_B[{arm}]"
                row = {"week": w, "score": c}
                for size in ("5pct", "20pct", "full"):
                    row[size] = W_[size][c].get(w, np.nan) if size in W_ and c in W_[size] else np.nan
                if arm == "llm_cont" and w in ck.index:
                    row["full_density_b_check"] = ck.P_B[w]
                size_rows.append(row)
        for size in ("5pct", "20pct", "full"):
            if size not in W_:
                continue
            for c in W_[size].columns:
                if not c.startswith("P_B["):
                    continue
                x = W_[size][c].reindex(fw)
                for g in prim:
                    full_corr.append({"weeks": "completed B full weeks", "n_weeks": int(x.notna().sum()), "size": size, "score": c, "gt": g,
                                      "spearman": S.rho(x.to_numpy(float), G.loc[fw, g].to_numpy(float)), "note": "descriptive only (few, non-contiguous weeks)"})
            for g in prim:
                full_corr.append({"weeks": "completed B full weeks", "n_weeks": len(fw), "size": size, "score": "P_A (5%)", "gt": g,
                                  "spearman": S.rho(a5.reindex(fw).to_numpy(float), G.loc[fw, g].to_numpy(float)), "note": "descriptive only"})

    # ---------------- RQ IV
    rq4 = []
    for size in ("5pct", "20pct"):
        if size not in W_:
            continue
        for arm in SENT + ["llm_cont"]:
            c = f"P_B[{arm}]"
            if c not in W_[size]:
                continue
            x = W_[size][c].reindex(F)
            if x.isna().any():
                rq4.append({"size": size, "score": c, "gt": "all", "note": f"not estimable: {int(x.isna().sum())} of 51 weeks missing (needs consecutive weeks)"})
                continue
            for g in prim:
                d = S2.design(G[g].to_numpy(float), a5.reindex(F).to_numpy(float), x.to_numpy(float))
                f = S2.rolling_forecasts(d, init=20)
                m = S2.forecast_metrics(f).set_index("model")
                e = {k: v.set_index("t").err for k, v in f.groupby("model")}
                st, p, n = S2.dm_hln(e["combined"], e["a_only"], 1, "less")
                st2, p2, _ = S2.dm_hln(e["b_only"], e["persistence"], 1, "less")
                rq4.append({"size": size, "score": c, "gt": g, "n_forecasts": n, "MAE_ratio_persistence_a_only": m.MAE_ratio_persistence["a_only"],
                            "MAE_ratio_persistence_b_only": m.MAE_ratio_persistence["b_only"], "MAE_ratio_persistence_combined": m.MAE_ratio_persistence["combined"],
                            "RMSE_ratio_persistence_combined": m.RMSE_ratio_persistence["combined"], "dm_hln_combined_vs_a_only": st, "p_one_sided": p,
                            "dm_hln_b_only_vs_persistence": st2, "p_b_only_vs_persistence": p2})

    # ---------------- coverage
    cov = []
    sc = pd.read_csv(sb.W / "coverage_suite_scores_per_week.csv", dtype={"week": str})
    for size in ("5pct", "20pct", "full"):
        g = sc[sc["size"] == size]
        for model in ("roberta", "toxicity"):
            m = "roberta_cov" if model == "roberta" else "toxicity_cov"
            built = {Path(f).stem for f in glob.glob(str(sb.WK / f"sent/{model}/{size}/*.parquet"))}
            cov.append({"size": size, "model": model, "weeks_in_size": len(g), "suite_weeks_full": int((g[m] >= 1).sum()),
                        "suite_weeks_partial": int(((g[m] > 0) & (g[m] < 1)).sum()), "suite_weeks_none": int((g[m] == 0).sum()),
                        "suite_share_replies": float((g[m] * g.n_replies).sum() / max(g.n_replies.sum(), 1)),
                        "weeks_100pct_after_this_job": len(built), "weeks_100pct_full51": len([w for w in built if w in F])})
        cov.append({"size": size, "model": "vader", "weeks_in_size": len(g), "weeks_100pct_after_this_job":
                    (53 if size != "full" else len(W_["full"]) if "full" in W_ else 0), "note": "VADER compound on every reply"})

    out = {"correlations": corr, "partial_controls": part, "deltas": delt, "reliability": rel, "size_effect_full_weeks": size_rows,
           "full_weeks_correlations": full_corr, "rq4": rq4, "coverage": cov}
    for k, v in out.items():
        pd.DataFrame(v).assign(tag=sb.TAG).to_csv(RES / f"{k}.csv", index=False)
    summary(out, a20src, time.time() - t0)
    MIR.mkdir(parents=True, exist_ok=True)
    for f in RES.glob("*"):
        shutil.copy(f, MIR / f.name)
    for f in ("NOTES_FOR_USER.md", "PLAN.md", "priority_20pct_weeks.csv"):
        if (sb.OUT / f).exists():
            shutil.copy(sb.OUT / f, MIR / f)
    print(f"eval done {time.time() - t0:.0f}s")


def summary(o, a20src, secs):
    D = pd.DataFrame(o["deltas"])
    C = pd.DataFrame(o["correlations"])
    R = pd.DataFrame(o["reliability"])
    L = [f"# Sentiment-B results ({time.strftime('%F %T')})", "", f"**{sb.TAG}.** Preliminary while the chain runs; final after the Fri 05:00 cutoff.", "",
         "Correlation = Spearman over weeks with gt2_vote_polarization (PRIMARY) / gt1_excess, weekly levels; [first differences]. "
         "Deltas: paired moving-block bootstrap 95% CI, two-sided circular-shift p, same weeks for both scores.", ""]
    L += ["| size | score | weeks | rho vote (levels) [diff] | rho thread seg. | reliability (SB, seeds) |", "|---|---|---|---|---|---|"]
    for size in ("5pct", "20pct"):
        c = C[C["size"] == size] if len(C) else C
        for sc in sorted(set(c.score)) if len(c) else []:
            def g(gt_, mode):
                r = c[(c.score == sc) & (c["gt"] == gt_) & (c["mode"] == mode)]
                return r.spearman.iloc[0] if len(r) else np.nan
            nw = c[c.score == sc].n_weeks.iloc[0]
            arm = sc[4:-1] if sc.startswith("P_B[") else None
            rr = R[(R["size"] == size) & (R.score == arm)] if arm and len(R) else pd.DataFrame()
            rs = f"{rr.reliability_SB.iloc[0]:.2f} ({rr.seeds.iloc[0]}{'' if rr.complete_51.iloc[0] else ', partial weeks'})" if len(rr) else "-"
            L.append(f"| {size} | {sc} | {nw} | {g('gt2_vote_polarization', 'levels'):+.2f} [{g('gt2_vote_polarization', 'diff'):+.2f}] | "
                     f"{g('gt1_excess', 'levels'):+.2f} | {rs} |")
    L += ["", "## Sentiment arm minus reference (vote GT, levels; same weeks)", "", "| size | arm | vs | weeks | rho arm | rho ref | delta [95% CI] | p |", "|---|---|---|---|---|---|---|---|"]
    if len(D):
        for _, r in D[(D["gt"] == "gt2_vote_polarization") & (D["mode"] == "levels")].iterrows():
            L.append(f"| {r['size']} | {r.arm} | {r.vs} | {r.n_weeks} | {r.rho_arm:+.2f} | {r.rho_ref:+.2f} | {r.delta_arm_minus_ref:+.2f} [{r.ci_lo:+.2f}, {r.ci_hi:+.2f}] | {r.p_circ_two_sided:.2f} |")
    L += ["", f"A at 20%: {a20src}. Eval took {secs:.0f} s. Files: correlations.csv, partial_controls.csv, deltas.csv, reliability.csv, "
          "size_effect_full_weeks.csv, full_weeks_correlations.csv, rq4.csv, coverage.csv, weekly_scores_*.csv."]
    (RES / "SUMMARY.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
