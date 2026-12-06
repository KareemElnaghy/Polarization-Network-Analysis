"""Collect the B full + A 20% GCN weekly scores (run on the 4080 after training). Writes extra_gcn_bfull_a20.csv (layout 'extra' format) and a week table; no GT read."""
import json, glob, os, numpy as np, pandas as pd
R = os.path.expanduser("~/sna_final/gcn_c_v2/bfull_a20")
rows = []
for f in sorted(glob.glob(R + "/out/full/*/*/*.npz")):
    cell = f.split("/")[-2]; i = json.loads(str(np.load(f)["info"]))
    v = "signed" if cell.startswith("C_signed") else "nograph"
    rows.append(dict(week=i["week"], variant=v, cell=cell, S1=i["S1"], S1_pred=i["S1_pred"], S1b=i["S1b"], S2=i["S2"], S3=i["S3"], auc=i["auc"], acc=i["acc"], n_users=i["n_users"], n_labelled=i["n_labelled"], seconds=i["seconds"]))
d = pd.DataFrame(rows); d.to_csv(R + "/weekly_scores_bfull_a20.csv", index=False)
print(d.groupby("variant").agg(weeks=("week", "nunique"), S1=("S1", "mean"), auc=("auc", "mean"), sec_mean=("seconds", "mean"), sec_max=("seconds", "max")).round(3))
w = d.pivot(index="week", columns="variant", values="S1")
x = pd.DataFrame({"week": w.index, "C2 signed S1 B-full+A20": w.signed.values, "C2 no-graph S1 B-full+A20": w.nograph.values})
for col, nm in (("S1_pred", "predicted sides"), ("S1b", "S1b"), ("S2", "S2"), ("S3", "S3")):
    p = d[d.variant == "signed"].set_index("week")[col]; x[f"C2 signed {nm} B-full+A20"] = p.reindex(w.index).values
x.to_csv(R + "/extra_gcn_bfull_a20.csv", index=False); print(len(x), "weeks")
