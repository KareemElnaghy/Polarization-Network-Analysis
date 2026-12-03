"""Pipeline C v2 selection on held-out AUC only (~/sna_final/venv). POST-FREEZE, EXPLORATORY. usage: gcn_select.py 5pct|20pct choose|table
choose: after the grid; writes out/<size>/chosen.json (never overwritten) and appends to RULES_final.md. table: AUC table for all variants. No GT."""
import json, os, sys, time
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
sys.path.insert(0, str(Path(__file__).parent))
import gcn_train as T

ROOT = T.ROOT
size, mode = sys.argv[1], sys.argv[2]
cfg = T.config(size); OUT = ROOT / f"out/{size}"
HALVING = "train_r1" in cfg
tid = T.train_id(cfg["train"]); tid1 = T.train_id(cfg["train_r1"]) if HALVING else tid; tid2 = T.train_id(cfg["train_r2"]) if HALVING else tid
RULES = ROOT / ("RULES_final_20pct.md" if HALVING else "RULES_final.md")
weeks = sorted(p.stem for p in (ROOT / f"cache/{size}").glob("*.done"))


def load(cell, t=None):
    d = OUT / (t or tid) / T.cell_name(*cell)
    r = [json.loads(str(np.load(d / f"{w}.npz")["info"])) for w in weeks if (d / f"{w}.npz").exists()]
    return pd.DataFrame(r).set_index("week") if r else None


def wmean(x, n):
    ok = ~np.isnan(x); return float((x[ok] * n[ok]).sum() / n[ok].sum())


def boot(a, n, b=None, B=5000, L=4):
    """moving-block bootstrap over weeks of the labelled-user-weighted mean AUC (or of the difference a - b)"""
    rng = np.random.default_rng(0); m = len(a); out = np.empty(B)
    for i in range(B):
        s = rng.integers(0, m - L + 1, int(np.ceil(m / L))); j = (s[:, None] + np.arange(L)).ravel()[:m]
        out[i] = wmean(a[j], n[j]) - (wmean(b[j], n[j]) if b is not None else 0)
    return np.percentile(out, [2.5, 97.5])


def auc_of(cell, t=None):
    d = load(cell, t)
    if d is None or len(d) < len(weeks):
        return None, d
    return wmean(d.auc.to_numpy(), d.n_labelled.to_numpy()), d


if mode in ("choose", "round2") and (OUT / ("chosen.json" if mode == "choose" else "round2_cells.json")).exists():
    print("already written, not overwritten"); sys.exit(0)
if HALVING and mode == "round2":
    R1 = []
    for c in T.grid_cells(cfg):
        a, d = auc_of(c, tid1); assert a is not None, f"round-1 cell incomplete: {c}"
        R1.append((c, a))
    R1df = pd.DataFrame([dict(variant=c[0], hidden=c[1], layers=c[2], dropout=c[3], weight=c[4], label_trick=c[5], auc=a) for c, a in R1])
    R1df.sort_values(["variant", "auc"], ascending=[True, False]).to_csv(OUT / "auc_round1.csv", index=False)
    sg = R1df[R1df.variant == "C_signed"].sort_values(["auc", "hidden", "layers", "dropout"], ascending=[False, True, True, True]).head(max(1, round(0.25 * (R1df.variant == "C_signed").sum())))
    cells = [("C_signed", int(r.hidden), int(r.layers), float(r.dropout), str(r.weight), str(r.label_trick)) for r in sg.itertuples()]
    (OUT / "round2_cells.json").write_text(json.dumps({"cells": cells, "r1_train_id": tid1, "at": time.strftime("%F %T")}, indent=1))
    with open(RULES, "a") as fh:
        fh.write(f"\n## 20pct round 1 done {time.strftime('%F %T')} (3 folds x 1 seed, {len(weeks)} weeks, held-out AUC only, no GT read)\n"
                 f"Round 2 cells (top 25% of {int((R1df.variant == 'C_signed').sum())} C_signed cells, AUC in round 1): "
                 + "; ".join(f"h{r.hidden} l{r.layers} d{r.dropout} {r.weight} lt={r.label_trick} ({r.auc:.4f})" for r in sg.itertuples()) + "\n")
    print(sg.to_string()); sys.exit(0)
grid = []
cellsrc = T.round2_cells(size) if (HALVING and mode == "choose") else T.grid_cells(cfg)
for c in cellsrc:
    a, d = auc_of(c, tid2 if (HALVING and mode == "choose") else tid)
    if mode == "choose":
        assert a is not None, f"grid cell incomplete: {c}"
    if a is not None:
        grid.append({"variant": c[0], "hidden": c[1], "layers": c[2], "dropout": c[3], "weight": c[4], "label_trick": c[5], "auc": a,
                     "acc": wmean(d.acc.to_numpy(), d.n_labelled.to_numpy()), "weeks": len(d), "epochs_mean": d.epochs.mean()})
G = pd.DataFrame(grid)
if mode == "choose":
    G.sort_values(["variant", "auc"], ascending=[True, False]).to_csv(OUT / "auc_grid.csv", index=False)
    pick = lambda v: G[G.variant == v].sort_values(["auc", "hidden", "layers"], ascending=[False, True, True]).iloc[0]
    if HALVING:  # C_mlp is not in round 2: its own best is the round-1 best (3 folds x 1 seed), labelled as such
        R1m = pd.read_csv(OUT / "auc_round1.csv"); R1m = R1m[R1m.variant == "C_mlp"].sort_values(["auc", "hidden", "layers"], ascending=[False, True, True]).iloc[0]
        m = R1m
    s = pick("C_signed")
    if not HALVING:
        m = pick("C_mlp")
    f = lambda r: {"hidden": int(r.hidden), "layers": int(r.layers), "dropout": float(r.dropout), "weight": str(r.weight), "label_trick": str(r.label_trick), "auc": float(r.auc)}
    ch = {"config": f(s), "mlp_best": f(m), "weeks": weeks, "train_id": tid2, "round2_train_id": tid2, "chosen_at": time.strftime("%F %T")}
    (OUT / "chosen.json").write_text(json.dumps(ch, indent=1))
    with open(ROOT / "RULES_final.md", "a") as fh:
        fh.write(f"\n## {size}: chosen {ch['chosen_at']} (before any ground-truth correlation for {size} v2)\n"
                 f"Rule: highest C_signed held-out AUC in round 2 (successive halving: {int((G.variant == 'C_signed').sum())} cells, 5 folds x 2 seeds), {len(weeks)} weeks. No GT file was read.\n"
                 f"- C_signed (primary): hidden {s.hidden}, layers {s.layers}, dropout {s.dropout}, {s.weight} weights, label trick {s.label_trick}; AUC {s.auc:.4f}\n"
                 f"- C_mlp own best: hidden {m.hidden}, layers {m.layers}, dropout {m.dropout}; AUC {m.auc:.4f}\n"
                 f"- C_signed range over the grid: {G[G.variant == 'C_signed'].auc.min():.4f} to {G[G.variant == 'C_signed'].auc.max():.4f}\n"
                 f"- best C_signed AUC with the label trick off {G[(G.variant == 'C_signed') & (G.label_trick == 'off')].auc.max():.4f}, on {G[(G.variant == 'C_signed') & (G.label_trick == 'on')].auc.max():.4f}\n"
                 f"- training settings id {tid}; weeks: {', '.join(weeks)}\n")
    print(json.dumps(ch)[:400]); sys.exit(0)
ch = json.loads((OUT / "chosen.json").read_text()); c = ch["config"]; m = ch["mlp_best"]
base = (c["hidden"], c["layers"], c["dropout"]); sig = (c["weight"], c["label_trick"])
rows = [("C_signed (primary)", ("C_signed", *base, *sig)), ("C_mlp, same config (no graph)", ("C_mlp", *base, "na", "na")),
        ("C_mlp, own best", ("C_mlp", m["hidden"], m["layers"], m["dropout"], "na", "na"))] + [(v, (v, *base, *sig)) for v in cfg["at_chosen_variants"]]
data = {nm: load(x) for nm, x in rows}
ref = data["C_signed (primary)"]
common = sorted(set.intersection(*[set(d.index) for d in data.values() if d is not None]))
SIL = T.silver_map()


def silver_unknown(cell):
    """AUC of the GCN probability against silver (partisan-subreddit) sides, only for users with no A side (never a training target)"""
    d = OUT / tid / T.cell_name(*cell); au, ns = [], []
    for w in common:
        N = pd.read_parquet(ROOT / f"cache/{size}/nodes_{w}.parquet", columns=["uid", "label"])
        sv = SIL.reindex(N.uid.to_numpy()).to_numpy(); use = np.isnan(N.label.to_numpy()) & ~np.isnan(sv)
        p = np.load(d / f"{w}.npz")["pred"]
        au.append(roc_auc_score(sv[use], p[use]) if len(np.unique(sv[use])) == 2 else np.nan); ns.append(int(use.sum()))
    return np.array(au), np.array(ns)


lines = [f"# Pipeline C v2, {size}: held-out AUC (post-freeze, exploratory; provisional design)", "",
         f"{time.strftime('%F %T')}; {len(common)} weeks; chosen on C_signed A-side AUC: hidden {c['hidden']}, layers {c['layers']}, dropout {c['dropout']}, {c['weight']} weights, label trick {c['label_trick']}. No ground truth used.", "",
         "| variant | AUC for A side [95% CI] | C_signed minus variant [95% CI] | accuracy | AUC vs silver, users with no A side [95% CI] | C_signed minus variant, silver [95% CI] |", "|---|---|---|---|---|---|"]
tab = []; ref_s = silver_unknown(rows[0][1])
for name, cell in rows:
    d = data[name]
    if d is None:
        lines.append(f"| {name} | not run yet | | | | |"); continue
    d, r = d.loc[common], ref.loc[common]; n = r.n_labelled.to_numpy(); a = d.auc.to_numpy(); own_n = d.n_labelled.to_numpy()
    if name == "C_silver":  # its target is silver, so the A-side columns do not apply
        est = wmean(a, own_n); lo, hi = boot(a, own_n)
        lines.append(f"| C_silver (trained on silver) | not comparable; held-out AUC for the silver target {est:.4f} [{lo:.4f}, {hi:.4f}] | | {wmean(d.acc.to_numpy(), own_n):.4f} (silver) | not applicable | |")
        tab.append({"size": size, "variant": name, "weeks": len(common), "auc_heldout_silver_target": est, "lo": lo, "hi": hi}); continue
    sa, sn = silver_unknown(cell); sest = wmean(sa, sn); slo, shi = boot(sa, sn)
    est = wmean(a, n); lo, hi = boot(a, n); diff = sdiff = ""
    rec = {"size": size, "variant": name, "weeks": len(common), "auc": est, "lo": lo, "hi": hi, "auc_silver_unknown": sest, "silver_lo": slo, "silver_hi": shi, "n_silver_unknown": int(sn.sum())}
    if name != "C_signed (primary)":
        dl, dh = boot(r.auc.to_numpy(), n, a); dv = wmean(r.auc.to_numpy(), n) - est; diff = f"{dv:+.4f} [{dl:+.4f}, {dh:+.4f}]"
        sl_, sh_ = boot(ref_s[0], sn, sa); sv_ = wmean(ref_s[0], sn) - sest; sdiff = f"{sv_:+.4f} [{sl_:+.4f}, {sh_:+.4f}]"
        rec |= {"delta_signed_minus": dv, "delta_lo": dl, "delta_hi": dh, "silver_delta_signed_minus": sv_, "silver_delta_lo": sl_, "silver_delta_hi": sh_}
    lines.append(f"| {name} | {est:.4f} [{lo:.4f}, {hi:.4f}] | {diff} | {wmean(d.acc.to_numpy(), n):.4f} | {sest:.4f} [{slo:.4f}, {shi:.4f}] | {sdiff} |"); tab.append(rec)
lines += ["", f"Labelled user-weeks (A side): {int(ref.loc[common].n_labelled.sum())}. Users with no A side but a silver side: {int(ref_s[1].sum())}.",
          "The best-of-grid AUC of C_signed is slightly optimistic. C_leaky's features contain the one-shot side of the same comments, so its AUC is not a fair test.",
          "Silver = posting in partisan subreddits over all of 2016, the same kind of definition as the ground truths' sides. Human-labelled sample: not yet labelled."]
(OUT / f"AUC_{size}.md").write_text("\n".join(lines) + "\n"); pd.DataFrame(tab).to_csv(OUT / f"auc_variants_{size}.csv", index=False)
print("\n".join(lines))
