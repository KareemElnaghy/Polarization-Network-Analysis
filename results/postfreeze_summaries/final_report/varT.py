"""T2/T3 inputs for the other GCN 20% variants: spec-curve baseline spec applied to each variant's stored side map (same code as run_C.py)."""
import sys, os, glob
from pathlib import Path
sys.argv = ["x", "20pct"]; sys.path.insert(0, os.path.expanduser("~/sna_final/speccurve/code"))
import run_C as C, pandas as pd
base = C.G / f"out/20pct/{C.ch['train_id']}"
out = C.G / "out/final_report"; out.mkdir(exist_ok=True)
for d in sorted(base.glob("C_*")):
    if d.name.startswith("C_silver"): continue
    C.cell = d.name; C.D.clear(); C.OUT = out / ("var_" + d.name); C.OUT.mkdir(exist_ok=True)
    print(d.name, C.one(C.specs()[0]), flush=True)
