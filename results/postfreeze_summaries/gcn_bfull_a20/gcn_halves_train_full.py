"""[B full + A 20% variant: weeks = the 28 B-full weeks, caches cache/full_s<seed>h<half> from gcn_prep_full_halves.py; no-graph cell = chosen signed config without graph (hidden 32), as the 20% recipe]
GCN 20% split-half reliability with the side map REFIT on each half (~/sna_final/venv). POST-FREEZE, EXPLORATORY. Reads no ground truth.
For each week, split seed 0-4 and half 0/1 (cache/20pct_s<seed>h<half>, from gcn_halves_prep.py) the chosen C_signed config (and C_mlp, same config) is trained on that half alone
(5 folds x 1 model seed, otherwise the final training settings), S1 from the half's own completed side map. Reliability = Spearman across weeks of S1 between the halves, per split seed,
mean over seeds, Spearman-Brown. usage: gcn_halves_train.py train|table"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import gcn_train_full as T

ROOT = T.ROOT; OUT = ROOT / "out/full_halves"
cfg = T.config("full"); ch = json.loads((ROOT / "out/full/chosen.json").read_text()); c = ch["config"]
tr = dict(cfg["train"]); tr["seeds"] = [0]
CELLS = [("C_signed", c["hidden"], c["layers"], c["dropout"], c["weight"], c["label_trick"]), ("C_mlp", c["hidden"], c["layers"], c["dropout"], "na", "na")]
weeks = sorted(p.stem for p in (ROOT / "cache/full").glob("*.done"))


def tasks():
    out = []
    for seed in range(5):
        for half in (0, 1):
            size = f"full_s{seed}h{half}"
            for cell in CELLS:
                d = OUT / f"{T.cell_name(*cell)}/s{seed}h{half}"; d.mkdir(parents=True, exist_ok=True)
                for w in weeks:
                    if (ROOT / f"cache/{size}/{w}.done").exists() and not (d / f"{w}.npz").exists():
                        out.append((size, *cell, w, tr, str(d / f"{w}.npz")))
    return out


def table():
    rows = []
    from scipy.stats import spearmanr
    for cell in CELLS:
        name = "signed" if cell[0] == "C_signed" else "nograph"
        for score in ("S1", "S1b", "S3"):
            r = []
            for seed in range(5):
                v = {}
                for half in (0, 1):
                    d = OUT / f"{T.cell_name(*cell)}/s{seed}h{half}"
                    v[half] = pd.Series({w: json.loads(str(np.load(d / f"{w}.npz")["info"]))[score] for w in weeks if (d / f"{w}.npz").exists()})
                t = pd.DataFrame(v).dropna()
                if len(t) >= 20:  # 28 weeks
                    r.append(spearmanr(t[0], t[1])[0])
            if r:
                m = float(np.mean(r)); rows.append({"variant": name, "score": score, "seeds": len(r), "mean_r_half": m, "reliability_SB": 2 * m / (1 + m), "per_seed": [round(x, 3) for x in r],
                                                    "tag": "post-freeze; side map REFIT on each half (5 folds x 1 model seed per half)"})
    R = pd.DataFrame(rows); R.to_csv(OUT / "reliability_refit_bfull_a20.csv", index=False); print(R.round(3).to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(); sys.exit(0)
    todo = tasks(); print("tasks", len(todo), flush=True); t0 = time.time()
    with ProcessPoolExecutor(int(os.environ.get("GCN_WORKERS", "28")), mp_context=get_context("spawn")) as ex:
        fs = [ex.submit(T.run_task, t) for t in todo]; n = 0
        for f in as_completed(fs):
            f.result(); n += 1
            if n % 50 == 0:
                print(n, len(todo), round(time.time() - t0), flush=True)
    print("done", n, round(time.time() - t0), flush=True)
