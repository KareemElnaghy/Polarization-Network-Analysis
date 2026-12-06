"""Builds final_inputs/ fresh: existing 20% layout inputs + A3 arm 20% + GCN B-full+A20 (weeks labelled in the column names). POST-FREEZE, EXPLORATORY."""
import shutil
from pathlib import Path
import pandas as pd
R = Path(r"D:/SNA_final/layout_all20"); I = R / "final_inputs"; I.mkdir(exist_ok=True)
for f in (R / "inputs").glob("*.csv"):
    shutil.copyfile(f, I / f.name)
# A3 arm: extra_gcn_a3arm_20.csv / rel_gcn_a3arm_20.csv already written by gcn_layout_inputs_a3arm.py (from the 4080 eval files)
assert (I / "extra_gcn_a3arm_20.csv").exists() and (I / "rel_gcn_a3arm_20.csv").exists()
b = pd.read_csv(r"D:/SNA_final/gcn_bfull_a20/extra_gcn_bfull_a20.csv", dtype={"week": str}).set_index("week")
n = len(b)
b.columns = [f"{c} ({n} B-full weeks)" for c in b.columns]
b.to_csv(I / "extra_gcn_bfull_a20.csv")
print("final_inputs:", sorted(p.name for p in I.glob("*.csv")), "| B-full+A20 weeks:", n, b.index.min(), b.index.max())
