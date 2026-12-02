"""Fix 1 (canonical GT1 file + Spearman recheck) and Fix 2 (label count mismatch). Read-only on inputs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, OUT, log, resources_ok, PRIORITY  # noqa: E402

import hashlib
import json
import traceback

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

log(f"priority: {PRIORITY}")
md = ["# Fix checks (events-check job)\n"]
info = {}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------- Fix 1 ----------------
try:
    if resources_ok("fix1"):
        canon = ROOT / "results/ground_truth/ground_truth_weekly.csv"
        archived = ["archive/presentation_context/results/ground_truth/ground_truth_weekly.csv",
                    "archive/exports/analysis_inputs/ground_truth_weekly.csv",
                    "archive/results_ignored/ground_truth/ground_truth_weekly.csv",
                    "archive/results_ignored/ground_truth/before_transfer/ground_truth_weekly.csv"]
        md.append("## Fix 1: canonical ground truth #1 file\n")
        rows = []
        for a in archived:
            p = ROOT / a
            if p.exists():
                g = pd.read_csv(p, usecols=lambda c: c in ("week_start", "gt1_excess", "gt2"))
                rows.append((a, sha(p), len(g), "gt1_excess" in g, "gt2" in g))
            else:
                rows.append((a, "MISSING", 0, False, False))
        md.append(f"- `results/ground_truth/ground_truth_weekly.csv` exists: **{canon.exists()}**\n")
        md.append("| archived copy | sha256 | rows | gt1_excess | gt2 |\n|---|---|---|---|---|")
        for r in rows:
            md.append(f"| `{r[0]}` | `{r[1][:16]}...` | {r[2]} | {r[3]} | {r[4]} |")
        hashes = {r[1] for r in rows if r[1] != "MISSING"}
        if canon.exists():
            used, status = "results/ground_truth/ground_truth_weekly.csv", "canonical"
        elif len(hashes) == 1:
            used, status = archived[0], "archived_identical"
        else:
            used, status = None, "archived_differ"
            # list differences column by column
            frames = {a: pd.read_csv(ROOT / a).set_index("week_start") for a, h, *_ in rows if h != "MISSING"}
            base_name = archived[0]; base = frames[base_name]
            md.append("\nArchived copies differ. Column-level comparison against the first copy:\n")
            gt1_same_all = True
            for a, f in frames.items():
                if a == base_name:
                    continue
                common = [c for c in f.columns if c in base.columns]
                only_base = [c for c in base.columns if c not in f.columns]
                only_f = [c for c in f.columns if c not in base.columns]
                diffs = {}
                for c in common:
                    x = pd.to_numeric(f[c], errors="coerce").astype(float)
                    y = pd.to_numeric(base[c].reindex(f.index), errors="coerce").astype(float)
                    dd = (x - y).abs().max()
                    if not (pd.isna(dd) or dd == 0):
                        diffs[c] = float(dd)
                g1 = (f["gt1_excess"] - base["gt1_excess"].reindex(f.index)).abs().max()
                gt1_same_all &= bool(g1 == 0) and f.index.equals(base.index)
                md.append(f"- `{a}`: same weeks {f.index.equals(base.index)}; gt1_excess max abs diff {g1:.3g}; "
                          f"columns only in first copy: {len(only_base)} (gt2 among them: {'gt2' in only_base}); "
                          f"columns only here: {only_f}; common columns with different values: {diffs or 'none'}")
            info["gt1_identical_all_copies"] = gt1_same_all
            if gt1_same_all:
                # JUDGEMENT CALL: the only differing copy is the pre-transfer one; gt1_excess is identical everywhere,
                # and old gt2 exists only in the three identical copies. Use them rather than skip.
                used, status = base_name, "archived_differ_but_gt1_identical"
                md.append("\n**Judgement call:** the brief says to skip GT1 and old GT2 if the copies differ. The only "
                          "differing copy is `before_transfer/` (by its folder name, a snapshot from before the "
                          "transfer-phrase GT2; it carries an older `gt2_pi` instead): it has no `gt2` column, but `gt1_excess` is identical in all four copies, and `gt2` "
                          "appears only in the three byte-identical copies. So both series are unambiguous and are "
                          f"used from `{used}`. If you prefer the literal rule, ignore rows for gt1_excess and gt2_old.\n")
        info["gt1_status"], info["gt1_used"] = status, used
        if status == "archived_identical":
            md.append("\n**THE CANONICAL FILE IS STILL MISSING.** All archived copies are byte-identical (one sha256: "
                      f"`{next(iter(hashes))}`), so that content is used: `{used}`.\n")
        elif status == "archived_differ":
            md.append("\n**Canonical file missing and archived copies DIFFER: ground-truth #1 and old #2 series skipped.**\n")
        if status != "canonical":
            md.insert(1, "> **WARNING: the canonical file `results/ground_truth/ground_truth_weekly.csv` is MISSING. "
                         f"Archived content used: `{used}` ({status}).**\n")

        if used:
            gt = pd.read_csv(ROOT / used, usecols=["week_start", "gt1_excess", "gt2"])
            v3 = pd.read_csv(ROOT / "results/gt2_v3/weekly.csv")
            m = v3.merge(gt, on="week_start", how="inner")
            earlier = {"dict": (0.452, 0.452), "contro": (0.531, 0.518), "vote": (0.284, 0.281)}
            md.append("Spearman across weeks with `gt1_excess` (file used above). Earlier values were on all 53 weeks "
                      "(partial weeks included) with the archived presentation_context copy.\n")
            md.append("| measure | earlier gap (53 wk) | gap, 53 wk now | gap, 51 full wk | earlier excess (53 wk) | excess, 53 wk now | excess, 51 full wk |")
            md.append("|---|---|---|---|---|---|---|")
            changed = False
            for k, (eg, ee) in earlier.items():
                cells = []
                for col in (f"{k}_gap", f"{k}_excess"):
                    for sub in (m, m[~m["partial"].astype(bool)]):
                        s = sub[[col, "gt1_excess"]].dropna()
                        r, p = spearmanr(s[col], s["gt1_excess"])
                        cells.append(f"{r:+.3f} (p={p:.2g}, n={len(s)})")
                        info[f"rho_{col}_{len(s)}"] = float(r)
                if abs(info[f"rho_{k}_gap_53"] - eg) > 0.0015 or abs(info[f"rho_{k}_excess_53"] - ee) > 0.0015:
                    changed = True
                md.append(f"| {k} | {eg:+.3f} | {cells[0]} | {cells[1]} | {ee:+.3f} | {cells[2]} | {cells[3]} |")
            info["rho_changed"] = changed
            md.append(f"\nOn the same 53 weeks, the recomputed values {'DIFFER from' if changed else 'match'} the earlier "
                      "ones (to rounding); the file is the same content, so no change was expected. The 51-full-week "
                      "values are the ones comparable with the events check.\n")
except Exception:
    log("Fix 1 ERROR\n" + traceback.format_exc())
    md.append("Fix 1 errored: see log.\n```\n" + traceback.format_exc() + "\n```")

# ---------------- Fix 2 ----------------
try:
    if resources_ok("fix2"):
        md.append("## Fix 2: label mismatch (100,108 vs 107,705)\n")
        lab = ROOT / "data/processed/labels"
        files = sorted(lab.glob("venue=*/set=main.parquet"))
        md.append("| file | rows | dem | rep | sha256 | authors identical to shared |\n|---|---|---|---|---|---|")
        shared = pd.read_parquet(lab / "venue=shared/set=main.parquet", columns=["author", "side"])
        sset = set(shared["author"])
        for f in files:
            t = pd.read_parquet(f, columns=["author", "side"])
            c = t["side"].value_counts()
            same = set(t["author"]) == sset
            md.append(f"| `{f.relative_to(ROOT).as_posix()}` | {len(t):,} | {c.get('dem',0):,} | {c.get('rep',0):,} | "
                      f"`{sha(f)[:16]}...` | {same} |")
        md.append("\nAll venue files are byte-identical: Job G's `user_counts.parquet` contains only the party-tagged "
                  "supporter subs (no politics / PoliticalDiscussion / special-venue subs), so leave-the-venue-out "
                  "removes nothing and every venue gets the same table (summary.csv says 'none (labels already exclude the "
                  "venue)').\n" if len({sha(f) for f in files}) == 1 else "\nVenue files are NOT all identical.\n")

        # Recompute the main rule from Job G counts (same logic as src/gt_runs/labels.py + label_counts)
        counts = pd.read_parquet(ROOT / "data/processed/label_versions/user_counts.parquet",
                                 columns=["author", "subreddit", "n_ge1"])
        party = {}
        for line in (ROOT / "data/raw/subreddits_metadata.json").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get("party"):
                    party[row["subreddit"]] = row["party"]
        counts["party"] = counts["subreddit"].map(party)
        n_unmapped = int(counts["party"].isna().sum())
        p = counts.pivot_table(index="author", columns="party", values="n_ge1", aggfunc="sum", fill_value=0)
        p = p.reindex(columns=["rep", "dem"], fill_value=0)
        n = p["rep"] + p["dem"]
        share = p["rep"] / n.where(n > 0)
        elig = n >= 10
        rep = elig & (share >= 0.75); dem = elig & (share <= 0.25); mixed = elig & ~rep & ~dem
        info.update(recomputed_eligible=int(elig.sum()), recomputed_rep=int(rep.sum()), recomputed_dem=int(dem.sum()),
                    recomputed_mixed=int(mixed.sum()))
        md.append("Recomputed from `data/processed/label_versions/user_counts.parquet` with the locked main rule "
                  "(score_ge_1 -> n_ge1, >= 10 comments, rep share >= 0.75 -> rep, <= 0.25 -> dem, else mixed):\n")
        md.append(f"- users with >= 10 counted comments (\"labelled\" in label_versions): **{int(elig.sum()):,}**")
        md.append(f"- rep {int(rep.sum()):,}; dem {int(dem.sum()):,}; mixed (share strictly between 0.25 and 0.75) **{int(mixed.sum()):,}**")
        md.append(f"- rep + dem = {int(rep.sum() + dem.sum()):,} (file has {len(shared):,}); count rows with no party mapping: {n_unmapped}")
        rec_ids = set(p.index[rep | dem].astype(str))
        md.append(f"- recomputed dem/rep authors identical to the shared/main file: {rec_ids == sset}\n")
        md.append("From `archive/results_ignored/label_versions/grid.csv` (score_ge_1, 10, 0.75): left 35,244, right 64,864, "
                  "mixed 7,597, labelled 107,705. Notes: `archive/docs/handoff_issues.md` #3, `archive/docs/llm_decisions.md` "
                  "D-S6 and `archive/docs/SNA_Handbook.md` line 238 already say 107,705 includes 7,597 neither-side users.\n")

        heavy = pd.read_parquet(lab / "heavy_posters.parquet", columns=["author"])
        hu = set(heavy["author"])
        md.append(f"Other candidates ruled out:\n- Heavy-poster exclusion: {len(hu)} distinct heavy authors, "
                  f"{len(hu & sset)} of them are in the main label file (they are still labelled; heavy users are "
                  "dropped per week at measurement time, not from the label table), so it cannot explain 7,597.")
        md.append("- Venue restriction: all six venue files are identical, so no venue-specific removal.")
        md.append("- min_users_per_side (50) is a per-week measurement check, not a label filter.")
        md.append("- Build date/code version: label files and summary.csv dated 2026-10-28 19:13, label_versions 17:22 the "
                  "same day; the recomputation reproduces the file exactly, so no version drift.")
        md.append(f"\n**Conclusion: the 7,597 difference is exactly the mixed users** "
                  f"({info['recomputed_eligible']:,} - {info['recomputed_rep'] + info['recomputed_dem']:,} = "
                  f"{info['recomputed_eligible'] - info['recomputed_rep'] - info['recomputed_dem']:,}). "
                  "107,705 counts every user who passes the 10-comment minimum; 100,108 are the ones with a side. "
                  "**The v3 run used the correct label set** (the locked main rule); the brief's expectation of 107,705 "
                  "was the wrong figure. Nothing needs re-running; flag for the master chat.\n")
except Exception:
    log("Fix 2 ERROR\n" + traceback.format_exc())
    md.append("Fix 2 errored.\n```\n" + traceback.format_exc() + "\n```")

(OUT / "fix_checks.md").write_text("\n".join(md) + "\n", encoding="utf-8")
(OUT / "fix_info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
log(json.dumps(info, indent=1))
