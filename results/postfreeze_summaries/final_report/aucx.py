"""AUC rows for FINAL_RESULTS (same definitions as gcn_select.py: labelled-user-weighted weekly AUC, block-4 bootstrap over weeks; silver = users with no A side)."""
import os, sys, json, glob
import numpy as np, pandas as pd
from pathlib import Path
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.expanduser("~/sna_final/gcn_c_v2/code"))
import gcn_train as T
R = Path(os.path.expanduser("~/sna_final/gcn_c_v2")); SIL = T.silver_map()
def wm(x, n): ok = ~np.isnan(x); return float((x[ok] * n[ok]).sum() / n[ok].sum())
def boot(a, n, B=5000, L=4):
    rng = np.random.default_rng(0); m = len(a); o = np.empty(B)
    for i in range(B):
        s = rng.integers(0, m - L + 1, int(np.ceil(m / L))); j = (s[:, None] + np.arange(L)).ravel()[:m]; o[i] = wm(a[j], n[j])
    return np.percentile(o, [2.5, 97.5])
S = "C_signed__h32_l2_d0.3_soft_lt"
cells = [("20pct signed (chosen)", "out/20pct/6dcc6db8/" + S, "cache/20pct"), ("20pct 5%-config sensitivity", "out/20pct_sens5cfg/6dcc6db8/C_signed__h16_l2_d0.3_soft_lt", "cache/20pct"),
         ("A3 arm signed", "a3arm/out/20pct/6dcc6db8/" + S, "a3arm/cache/20pct"), ("B full + A20 signed", "bfull_a20/out/full/6dcc6db8/" + S, "bfull_a20/cache/full")]
for p in sorted(glob.glob(str(R / "bfull_a20/out/full/6dcc6db8/C_mlp*"))): cells.append(("B full + A20 no-graph " + Path(p).name, str(Path(p).relative_to(R)), "bfull_a20/cache/full"))
bw = sorted(p.stem for p in (R / cells[3][1]).glob("*.npz"))
rows, weekly = [], []
def one(name, d, cache, weeks):
    a, n, sa, sn, ac = [], [], [], [], []
    for w in weeks:
        z = np.load(R / d / f"{w}.npz"); i = json.loads(str(z["info"]))
        a.append(i["auc"]); n.append(i["n_labelled"]); ac.append(i["acc"])
        N = pd.read_parquet(R / cache / f"nodes_{w}.parquet", columns=["uid", "label"])
        sv = SIL.reindex(N.uid.to_numpy()).to_numpy(); use = np.isnan(N.label.to_numpy()) & ~np.isnan(sv)
        sa.append(roc_auc_score(sv[use], z["pred"][use]) if len(np.unique(sv[use])) == 2 else np.nan); sn.append(int(use.sum()))
        weekly.append({"series": name, "week": w, "S1": i["S1"]})
    a, n, sa, sn, ac = map(np.array, (a, n, sa, sn, ac)); lo, hi = boot(a, n); slo, shi = boot(sa, sn)
    rows.append({"series": name, "weeks": len(weeks), "auc_A_side": wm(a, n), "lo": lo, "hi": hi, "acc": wm(ac, n), "auc_silver_noA": wm(sa, sn), "silver_lo": slo, "silver_hi": shi,
                 "labelled_user_weeks": int(n.sum()), "silver_noA_user_weeks": int(sn.sum())})
for name, d, cache in cells:
    one(name, d, cache, sorted(p.stem for p in (R / d).glob("*.npz")))
one("20pct signed on the 28 B-full weeks", cells[0][1], "cache/20pct", bw)
out = R / "out/final_report"; out.mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv(out / "auc_extra.csv", index=False); pd.DataFrame(weekly).to_csv(out / "weekly_S1.csv", index=False)
print(pd.DataFrame(rows).round(4).to_string(index=False))
