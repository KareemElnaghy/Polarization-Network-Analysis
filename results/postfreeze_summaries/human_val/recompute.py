"""Human-sheet recomputation (post-freeze, exploratory). Run with D:/analysis_v3/.venv/Scripts/python.exe -I recompute.py [--dir D:/SNA_final/human_val/sheets_100] [--out OUTDIR]
Reads the two RETURNED sheets (sheet_Yasmina.csv, sheet_Kareem.csv; never writes to them) + key_100.csv (+ ../key_models.csv for separate A1/A2 sides).
Reports (everything printed, nothing selected):
 1. accuracy of A1 side, A2 side, A final side (A2 where it exists else A1), A3 agreement, B agreement against each annotator, pooled annotations, and the
    consensus items (both annotators gave the same label on a shared item); 95% bootstrap CI over items; cell-reweighted accuracy (cells = A final side x B agreement,
    sizes from sampling_summary.json) because the sample is stratified; Cohen kappa model vs human; confusion tables.
 2. inter-annotator agreement on the 30 shared items: raw agreement + Cohen kappa for side and for agreement_with_parent.
 3. human vs MODEL-DRAFTED REFERENCE: items that are in both the sheets and the model-drafted reference set (stance_random200.csv gold_v2 / gold_agreement; matched on comment text);
    if the overlap is empty this is printed as 'not computable' (design 2 Dec: the sheet items were sampled from the 5% store, not from the reference set).
Wording: the reference set is a model-drafted reference (drafted by Claude), never 'hand labels'."""
import argparse, json, re, sys
from pathlib import Path
import numpy as np, pandas as pd

HV = Path("D:/SNA_final/human_val")
REF = Path("C:/Users/admin/Desktop/SNA/Polarization-Network-Analysis/results/llm/stance_confusion/stance_random200.csv")
SIDE = {"dem": "Dem", "democratic": "Dem", "rep": "Rep", "republican": "Rep", "none": "none", "dont_know": "none", "no side": "none", "unclear": "unclear"}
AGR = {"agree": "agree", "yes": "agree", "disagree": "disagree", "no": "disagree", "neutral": "neutral", "dont_know": "neutral"}
rng = np.random.default_rng(20261206)

def norm(v, m):
    return np.nan if pd.isna(v) or str(v).strip() == "" else m.get(str(v).strip().lower(), "INVALID:" + str(v).strip())

def kappa(a, b):
    a, b = pd.Series(list(a)), pd.Series(list(b))
    if len(a) == 0: return np.nan
    po = float((a.values == b.values).mean()); cats = sorted(set(a) | set(b))
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else np.nan

def boot(correct, B=2000):
    c = np.asarray(correct, float)
    if len(c) == 0: return (np.nan, np.nan)
    m = rng.choice(c, (B, len(c))).mean(1)
    return tuple(np.percentile(m, [2.5, 97.5]))

def load(dir_, out):
    kp = Path(dir_) / "key_100.csv"
    key = pd.read_csv(kp if kp.exists() else HV / "sheets_100/key_100.csv")
    mod = pd.read_csv(HV / "key_models.csv") if (HV / "key_models.csv").exists() else None
    sheets = {}
    for n in ("Yasmina", "Kareem"):
        d = pd.read_csv(Path(dir_) / f"sheet_{n}.csv", dtype=str)
        d["h_side"] = d.side.map(lambda v: norm(v, SIDE)); d["h_agr"] = d.agreement_with_parent.map(lambda v: norm(v, AGR))
        d["conf"] = pd.to_numeric(d.confidence, errors="coerce")
        bad = d[d.h_side.astype(str).str.startswith("INVALID") | d.h_agr.astype(str).str.startswith("INVALID")]
        print(f"[{n}] rows {len(d)}, side filled {d.h_side.notna().sum()}, agreement filled {d.h_agr.notna().sum()}, invalid values {len(bad)}")
        if len(bad): print(bad[["item_id", "side", "agreement_with_parent"]].to_string())
        d.loc[d.h_side.astype(str).str.startswith("INVALID"), "h_side"] = np.nan; d.loc[d.h_agr.astype(str).str.startswith("INVALID"), "h_agr"] = np.nan
        sheets[n] = d
    key = key.rename(columns={"A_side(thinking pass A2, else A1)": "A_final", "A_agreement_A3": "A3", "B_agreement": "B"})
    key["A_final"] = key.A_final.map(lambda v: norm(v, SIDE)); key["A3"] = key.A3.map(lambda v: norm(v, AGR)); key["B"] = key.B.map(lambda v: norm(v, AGR))
    if mod is not None:
        mod["A1"] = mod.A1.map(lambda v: norm(v, SIDE)); mod["A2"] = mod.A2.map(lambda v: norm(v, SIDE))
        mod["B_prod"] = mod.B_prod_5pct.map(lambda v: norm(v, AGR)) if "B_prod_5pct" in mod.columns else np.nan
        key = key.merge(mod[["item_id", "A1", "A2", "B_prod"]], on="item_id", how="left")
    else:
        print("key_models.csv missing: A1 / A2 separate rows skipped")
    return key, sheets

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", default=str(HV / "sheets_100")); ap.add_argument("--out", default=str(HV / "recompute_out")); ap.add_argument("--ref", default=str(REF))
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    key, sheets = load(a.dir, out)
    cells = json.load(open(HV / "sampling_summary.json"))["cell_sizes"]
    ann = pd.concat([s.assign(annotator=n) for n, s in sheets.items()]).merge(key, on="item_id", how="left", suffixes=("", "_k"))
    if ann.A_final.isna().any(): print("WARNING: items not in key:", ann[ann.A_final.isna()].item_id.tolist()[:10])
    ann["cell"] = ann.A_final.astype(str) + "|" + ann.B.astype(str)
    # ---- consensus items (shared, same label)
    both = ann[ann.item_id.isin(set(sheets["Yasmina"].item_id) & set(sheets["Kareem"].item_id))]
    def consensus(col):
        p = both.pivot(index="item_id", columns="annotator", values=col).dropna()
        p = p[p.Yasmina == p.Kareem]
        return p.Yasmina.rename(col)
    rows = []
    # (model column, human column, label)
    tasks = [("A1", "h_side", "A1 side (one-shot)"), ("A2", "h_side", "A2 side (thinking pass; only items it re-checked)"), ("A_final", "h_side", "A final side (A2 where it exists, else A1)"),
             ("A3", "h_agr", "A3 agreement (yes/no/dont_know mapped to agree/disagree/neutral: cross-prompt mapping, see decisive-only rows)"),
             ("B_prod", "h_agr", "B agreement, PRODUCTION labels (vLLM bf16, 5% replies table f_agreement) [primary B]"),
             ("B", "h_agr", "B agreement, stratification labels (Ollama q4, prompt v2) [sensitivity; these defined the sampling cells]")]
    sets = {"Yasmina": ann[ann.annotator == "Yasmina"], "Kareem": ann[ann.annotator == "Kareem"], "pooled annotations": ann}
    for mcol, hcol, lab in tasks:
        if mcol not in ann.columns: continue
        for sname, s in sets.items():
            s = s.dropna(subset=[mcol, hcol]); s = s[s[hcol] != "unclear"]
            if len(s) == 0: continue
            ok = (s[mcol] == s[hcol]).astype(float).values; lo, hi = boot(ok)
            w = s.cell.map(lambda c: cells.get(c, np.nan) / max((s.cell == c).sum(), 1)).values
            rw = float(np.nansum(w * ok) / np.nansum(w)) if np.isfinite(w).any() else np.nan
            rows.append(dict(task=lab, set=sname, n=len(s), accuracy=ok.mean(), ci_lo=lo, ci_hi=hi, accuracy_cell_reweighted=rw, kappa=kappa(s[mcol], s[hcol])))
        cons = consensus(hcol)  # consensus on shared items
        k = key.set_index("item_id")
        if len(cons):
            m = k.loc[cons.index, mcol].dropna() if mcol in k.columns else pd.Series(dtype=object)
            c2 = cons.loc[m.index]; c2 = c2[c2 != "unclear"]; m = m.loc[c2.index]
            if len(m): rows.append(dict(task=lab, set="shared items, both annotators agree", n=len(m), accuracy=float((m == c2).mean()), ci_lo=np.nan, ci_hi=np.nan, accuracy_cell_reweighted=np.nan, kappa=kappa(m, c2)))
        for sname, s in sets.items():  # confusion table (rows human, cols model)
            s = s.dropna(subset=[mcol, hcol])
            if len(s): pd.crosstab(s[hcol], s[mcol]).to_csv(out / f"confusion_{mcol}_{sname.split()[0]}.csv")
    for mcol in ("A3", "B_prod", "B"):  # decisive only: model and human both agree/disagree (neutral / dont_know are a different category across prompts)
        if mcol not in ann.columns: continue
        s = ann.dropna(subset=[mcol, "h_agr"]); s = s[s[mcol].isin(["agree", "disagree"]) & s.h_agr.isin(["agree", "disagree"])]
        if len(s):
            ok = (s[mcol] == s.h_agr).astype(float).values; lo, hi = boot(ok)
            rows.append(dict(task=f"{mcol} agreement, decisive only (model and human both agree/disagree)", set="pooled annotations", n=len(s), accuracy=ok.mean(), ci_lo=lo, ci_hi=hi, accuracy_cell_reweighted=np.nan, kappa=kappa(s[mcol], s.h_agr)))
    acc = pd.DataFrame(rows); acc.to_csv(out / "accuracy_vs_human.csv", index=False)
    print("\n== 1. Model labels vs HUMAN labels (post-freeze, exploratory; stratified sample, raw accuracy is not population accuracy) ==")
    print(acc.round(3).to_string(index=False))
    # ---- inter-annotator
    print("\n== 2. Inter-annotator agreement on shared items ==")
    ia = []
    y, k_ = sheets["Yasmina"].set_index("item_id"), sheets["Kareem"].set_index("item_id")
    shared = sorted(set(y.index) & set(k_.index))
    for col, lab in (("h_side", "side"), ("h_agr", "agreement_with_parent")):
        p = pd.DataFrame({"Yasmina": y.loc[shared, col], "Kareem": k_.loc[shared, col]}).dropna()
        ia.append(dict(field=lab, n_shared_filled=len(p), n_shared=len(shared), raw_agreement=float((p.Yasmina == p.Kareem).mean()) if len(p) else np.nan, cohen_kappa=kappa(p.Yasmina, p.Kareem)))
        if len(p): pd.crosstab(p.Yasmina, p.Kareem).to_csv(out / f"interannotator_{lab}.csv")
    ia = pd.DataFrame(ia); ia.to_csv(out / "interannotator.csv", index=False); print(ia.round(3).to_string(index=False))
    if len(shared) != 30: print(f"WARNING: expected 30 shared items, found {len(shared)}")
    # ---- model-drafted reference
    print("\n== 3. Human vs MODEL-DRAFTED REFERENCE ==")
    ref = pd.read_csv(a.ref); nz = lambda t: re.sub(r"\s+", " ", str(t)).strip()[:150].lower()
    ref["k"] = ref.comment1.map(nz); ref["ref_side"] = ref.gold_v2.map(lambda v: norm(v, SIDE)); ref["ref_agr"] = ref.gold_agreement.map(lambda v: norm(v, AGR))
    ann["k"] = ann.comment_text.map(nz)
    m = ann.merge(ref[["k", "ref_side", "ref_agr"]].drop_duplicates("k"), on="k", how="inner")
    res = []
    for hcol, rcol, lab in (("h_side", "ref_side", "side"), ("h_agr", "ref_agr", "agreement")):
        s = m.dropna(subset=[hcol, rcol])
        res.append(dict(field=lab, n_overlap_annotations=len(s), agreement=float((s[hcol] == s[rcol]).mean()) if len(s) else np.nan, kappa=kappa(s[hcol], s[rcol]) if len(s) else np.nan))
    res = pd.DataFrame(res); res.to_csv(out / "human_vs_model_drafted_reference.csv", index=False); print(res.round(3).to_string(index=False))
    if m.empty: print("No sheet item is in the model-drafted reference set (not computable). Context only: earlier model-vs-reference accuracy is in docs/final_milestone_summary.md / THINKING_PASS_CHECK.md.")
    print("\nfiles in", out)

if __name__ == "__main__": main()
