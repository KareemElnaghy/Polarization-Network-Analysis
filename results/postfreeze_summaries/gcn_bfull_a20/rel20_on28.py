"""Context only (added after the B-full reliability was seen): existing 20% GCN half models, reliability restricted to the 28 B-full weeks. No new training. usage (4080): ~/sna_final/venv/bin/python rel20_on28.py"""
import json, os
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import spearmanr
R = Path(os.path.expanduser("~/sna_final/gcn_c_v2"))
W = sorted(p.stem for p in (R / "bfull_a20/cache/full").glob("*.done"))
rows = []
for d in sorted((R / "out/20pct_halves").glob("C_*")):
    for score in ("S1", "S1b", "S3"):
        r = []
        for s in range(5):
            v = [np.array([json.loads(str(np.load(d / f"s{s}h{h}/{w}.npz")["info"]))[score] for w in W], float) for h in (0, 1)]
            r.append(spearmanr(v[0], v[1])[0])
        m = float(np.mean(r)); rows.append(dict(variant="signed" if d.name.startswith("C_signed") else "nograph", score=score, weeks=len(W), mean_r_half=m, reliability_SB=2 * m / (1 + m), per_seed=[round(x, 3) for x in r]))
T = pd.DataFrame(rows); T.to_csv(R / "bfull_a20/out/full_halves/reliability_20pct_on_28weeks.csv", index=False); print(T.drop(columns="per_seed").round(3).to_string(index=False))
