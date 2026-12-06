"""GCN monthly 20% split-half reliability with the side map REFIT on each half (~/sna_final/venv). POST-FREEZE, EXPLORATORY. Reads no ground truth.
For each pooled month, split seed 0-4 and half 0/1 (cache/20pct_monthly_s<seed>h<half>, from gcn_monthly_halves_prep.py) the frozen weekly-chosen config (C_signed, C_unsigned, C_shuffled; C_mlp = no graph, same hidden/layers/dropout)
is trained on that half alone (5 folds x 1 model seed), S1 from the half's own completed side map. Reliability = Spearman across the months of S1 between the halves, per split seed, mean over seeds, Spearman-Brown.
usage: gcn_monthly_halves_train.py train|table   (GCN_WORKERS env, default 10)"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import gcn_train as T

ROOT = T.ROOT; OUT = ROOT / "out/20pct_monthly_halves"
cfg = T.config("20pct"); c = json.loads((ROOT / "out/20pct/chosen.json").read_text())["config"]
tr = dict(cfg["train"]); tr["seeds"] = [0]
CELLS = {"signed": ("C_signed", c["hidden"], c["layers"], c["dropout"], c["weight"], c["label_trick"]),
         "unsigned": ("C_unsigned", c["hidden"], c["layers"], c["dropout"], c["weight"], c["label_trick"]),
         "shuffled": ("C_shuffled", c["hidden"], c["layers"], c["dropout"], c["weight"], c["label_trick"]),
         "nograph": ("C_mlp", c["hidden"], c["layers"], c["dropout"], "na", "na")}
months = sorted(p.stem for p in (ROOT / "cache/20pct_monthly").glob("*.done"))


def tasks():
    out = []
    for seed in range(5):
        for half in (0, 1):
            size = f"20pct_monthly_s{seed}h{half}"
            for cell in CELLS.values():
                d = OUT / f"{T.cell_name(*cell)}/s{seed}h{half}"; d.mkdir(parents=True, exist_ok=True)
                for w in months:
                    if (ROOT / f"cache/{size}/{w}.done").exists() and not (d / f"{w}.npz").exists():
                        out.append((size, *cell, w, tr, str(d / f"{w}.npz")))
    return out


def table():
    from scipy.stats import spearmanr
    rows, long = [], []
    for name, cell in CELLS.items():
        for score in ("S1", "S1b", "S3"):
            r = []
            for seed in range(5):
                v = {}
                for half in (0, 1):
                    d = OUT / f"{T.cell_name(*cell)}/s{seed}h{half}"
                    v[half] = pd.Series({w: json.loads(str(np.load(d / f"{w}.npz")["info"]))[score] for w in months if (d / f"{w}.npz").exists()})
                    if score == "S1":
                        for w, x in v[half].items():
                            long.append(dict(variant=name, seed=seed, half=half, month=w, S1=x))
                t = pd.DataFrame(v).dropna()
                if len(t) == len(months):
                    r.append(spearmanr(t[0], t[1])[0])
            if r:
                m = float(np.mean(r)); rows.append({"variant": name, "score": score, "months": len(months), "seeds": len(r), "mean_r_half": m, "reliability_SB": 2 * m / (1 + m),
                                                    "per_seed": [round(x, 3) for x in r], "tag": "post-freeze, exploratory, n=12 months; side map REFIT on each half (5 folds x 1 model seed per half)"})
    R = pd.DataFrame(rows); R.to_csv(OUT / "monthly_reliability_refit_20pct.csv", index=False); pd.DataFrame(long).to_csv(OUT / "monthly_halves_S1_long.csv", index=False)
    print(R.round(3).to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(); sys.exit(0)
    todo = tasks(); print("tasks", len(todo), flush=True); t0 = time.time()
    with ProcessPoolExecutor(int(os.environ.get("GCN_WORKERS", "10")), mp_context=get_context("spawn")) as ex:
        fs = [ex.submit(T.run_task, t) for t in todo]; n = 0
        for f in as_completed(fs):
            f.result(); n += 1
            if n % 10 == 0:
                print(n, len(todo), round(time.time() - t0), flush=True)
    print("done", n, round(time.time() - t0), flush=True)
