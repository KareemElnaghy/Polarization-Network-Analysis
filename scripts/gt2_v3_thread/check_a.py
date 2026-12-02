"""Check A: per-side split of the main GT2 v3 gap, from results/gt2_v3/weekly.csv only (no recomputation)."""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"
from pathlib import Path

try:
    import psutil
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
except Exception:
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)

import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "gt2_v3_thread"
OUT.mkdir(parents=True, exist_ok=True)
w = pd.read_csv(ROOT / "results/gt2_v3/weekly.csv")
L = ["## Check A: per-side split of the main gap (from results/gt2_v3/weekly.csv)", "",
     "Left half = L->R minus L->L (how L users reply to R vs to L); right half = R->L minus R->R. "
     "gap = (left half + right half) / 2. All 53 weeks (as in the main run); the 51-full-week figures are in brackets.", "",
     "| measure | mean gap | mean left half | mean right half | left half >0 / <0 weeks | right half >0 / <0 weeks | weeks both halves same sign as gap | Spearman left vs right half |",
     "|---|---|---|---|---|---|---|---|"]
rows = []
for m in ("dict", "contro", "vote"):
    if f"{m}_LR" not in w:
        L.append(f"| {m} | skipped (not in main run) |")
        continue
    cell = []
    for sub in (w, w[~w["partial"].astype(bool)]):
        lh = sub[f"{m}_LR"] - sub[f"{m}_LL"]
        rh = sub[f"{m}_RL"] - sub[f"{m}_RR"]
        g = sub[f"{m}_gap"]
        ok = lh.notna() & rh.notna()
        r, p = spearmanr(lh[ok], rh[ok])
        same = int((((lh > 0) == (g > 0)) & ((rh > 0) == (g > 0)) & ok).sum())
        cell.append(dict(g=g.mean(), lh=lh.mean(), rh=rh.mean(), lp=int((lh > 0).sum()), ln=int((lh < 0).sum()),
                         rp=int((rh > 0).sum()), rn=int((rh < 0).sum()), same=same, n=int(ok.sum()), r=r, p=p))
        rows.append(dict(measure=m, weeks=int(ok.sum()), mean_gap=g.mean(), mean_left_half=lh.mean(),
                         mean_right_half=rh.mean(), left_pos=cell[-1]["lp"], left_neg=cell[-1]["ln"],
                         right_pos=cell[-1]["rp"], right_neg=cell[-1]["rn"], spearman=r, spearman_p=p))
    a, b = cell
    L.append(f"| {m} | {a['g']:.3g} [{b['g']:.3g}] | {a['lh']:.3g} [{b['lh']:.3g}] | {a['rh']:.3g} [{b['rh']:.3g}] | "
             f"{a['lp']} / {a['ln']} | {a['rp']} / {a['rn']} | {a['same']} of {a['n']} | "
             f"{a['r']:+.2f} (p={a['p']:.2g}) [{b['r']:+.2f}] |")
pd.DataFrame(rows).to_csv(OUT / "check_a_per_side.csv", index=False)
(OUT / "check_a.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
