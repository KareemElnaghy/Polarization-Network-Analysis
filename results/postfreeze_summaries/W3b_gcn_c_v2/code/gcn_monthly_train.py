"""GCN monthly 20% (~/sna_final/venv). POST-FREEZE, EXPLORATORY; rules in RULES.md (GCN monthly 20%). Reads no ground truth.
Trains the weekly-chosen config (no new grid) on the 12 pooled monthly graphs: C_signed, C_unsigned, C_shuffled, C_mlp, 5 folds x 5 seeds. usage: gcn_monthly_train.py train|table"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import gcn_train as T

ROOT = T.ROOT; OUT = ROOT / "out/20pct_monthly"; SIZE = "20pct_monthly"
cfg = T.config("20pct"); c = json.loads((ROOT / "out/20pct/chosen.json").read_text())["config"]
tr = cfg["train"]
CELLS = {"C_signed": ("C_signed", c["hidden"], c["layers"], c["dropout"], c["weight"], c["label_trick"]),
         "C_unsigned": ("C_unsigned", c["hidden"], c["layers"], c["dropout"], c["weight"], c["label_trick"]),
         "C_shuffled": ("C_shuffled", c["hidden"], c["layers"], c["dropout"], c["weight"], c["label_trick"]),
         "C_mlp": ("C_mlp", c["hidden"], c["layers"], c["dropout"], "na", "na")}
months = sorted(p.stem for p in (ROOT / f"cache/{SIZE}").glob("*.done"))


def wmean(x, n):
    return float((x * n).sum() / n.sum())


def table():
    rows = {}
    for k, cell in CELLS.items():
        d = OUT / T.cell_name(*cell)
        rows[k] = pd.DataFrame([json.loads(str(np.load(d / f"{m}.npz")["info"])) for m in months if (d / f"{m}.npz").exists()]).set_index("week")
    ref = rows["C_signed"]; n = ref.n_labelled.to_numpy(float); rng = np.random.default_rng(0); B = 5000
    idx = rng.integers(0, len(ref), (B, len(ref)))
    out = []
    for k, df in rows.items():
        a = df.auc.reindex(ref.index).to_numpy(); bs = np.array([wmean(a[i], n[i]) for i in idx])
        rec = {"variant": k, "months": len(df), "auc": wmean(a, n), "lo": np.percentile(bs, 2.5), "hi": np.percentile(bs, 97.5)}
        if k != "C_signed":
            r = ref.auc.to_numpy(); bd = np.array([wmean(r[i], n[i]) - wmean(a[i], n[i]) for i in idx])
            rec |= {"signed_minus": wmean(r, n) - wmean(a, n), "d_lo": np.percentile(bd, 2.5), "d_hi": np.percentile(bd, 97.5)}
        out.append(rec)
    R = pd.DataFrame(out); R["tag"] = "post-freeze, exploratory, n = 12 months (suggestive); bootstrap over months"
    R.to_csv(OUT / "auc_monthly_20pct.csv", index=False); print(R.round(4).to_string(index=False))
    S = pd.concat([df.reset_index().assign(variant=k)[["week", "variant", "auc", "n_labelled", "n_users", "S1", "S1_pred", "S1b", "S2", "S3", "S3_pred"]] for k, df in rows.items()])
    S.to_csv(OUT / "monthly_scores_20pct.csv", index=False)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(); sys.exit(0)
    todo = []
    for cell in CELLS.values():
        d = OUT / T.cell_name(*cell); d.mkdir(parents=True, exist_ok=True)
        todo += [(SIZE, *cell, m, tr, str(d / f"{m}.npz")) for m in months if not (d / f"{m}.npz").exists()]
    print("tasks", len(todo), flush=True); t0 = time.time()
    with ProcessPoolExecutor(min(28, max(1, len(todo))), mp_context=get_context("spawn")) as ex:
        for f in as_completed([ex.submit(T.run_task, t) for t in todo]):
            f.result()
    print("done", round(time.time() - t0), flush=True)
