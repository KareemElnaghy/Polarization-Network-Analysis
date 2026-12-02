"""GT1 canonical (recomputed) and with the top 1% largest threads removed (rule in GT_ROLES.md). POST-FREEZE.
The computation itself is scripts/gt1_review/variants.py::compute, taken verbatim. Output: D:\\SNA_final\\gt_layout\\gt1_trim.csv"""
import ast
import ctypes
import math
import os
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_v] = "1"
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import sparse

ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(r"D:\SNA_final\gt_layout")
src = (ROOT / "scripts/gt1_review/variants.py").read_text(encoding="utf-8")
ns = {"np": np, "pd": pd, "math": math, "sparse": sparse, "VARIANTS": ["a_equal", "b_size", "c_sqrt", "d_cap95", "a2_equal_min2"], "MIN_USERS": 50}
mod = ast.parse(src)
exec(compile(ast.Module([n for n in mod.body if isinstance(n, ast.FunctionDef) and n.name in ("weights", "per_thread", "top_share", "compute")], []), "variants", "exec"), ns)
lab = pd.read_parquet(ROOT / "data/processed/labels/venue=shared/set=main.parquet", columns=["author", "side"])
side_map = dict(zip(lab.author, lab.side))
hv = pd.read_parquet(ROOT / "data/processed/labels/heavy_posters.parquet", columns=["week_start", "author"])
heavy = hv.groupby(hv.week_start.astype(str).str[:10]).author.apply(set).to_dict()
pkg = pd.read_csv(r"D:\SNA_gt\final\ground_truth_final_weekly.csv")
pkg["week"] = pkg.week_start.astype(str).str[:10]
weeks = [w for w in pkg.week if w not in ("2015-12-28", "2016-12-26")]
rows = []
for w in weeks:
    tu = pq.read_table(ROOT / f"data/processed/thread_user/week={w}/part.parquet", columns=["subreddit", "link_id", "author", "n_comments"]).to_pandas()
    tu = tu[tu.subreddit.isin(["politics", "PoliticalDiscussion"])]
    size = tu.groupby("link_id").agg(users=("author", "nunique"), com=("n_comments", "sum")).reset_index()
    size = size.sort_values(["users", "com", "link_id"], ascending=[False, False, True])
    k = math.ceil(0.01 * len(size)); drop = set(size.link_id.iloc[:k])
    out = {"week": w, "n_threads": len(size), "n_threads_removed": k, "min_users_removed": int(size.users.iloc[k - 1]),
           "share_thread_user_removed": float(size.users.iloc[:k].sum() / size.users.sum())}
    for name, t in (("canonical", tu), ("trimmed", tu[~tu.link_id.isin(drop)])):
        lb = t.author.map(side_map); t = t[lb.notna()].assign(label=lb[lb.notna()])
        t = t[~t.author.isin(heavy.get(w, set()))]
        r = ns["compute"](pd.DataFrame({"thread": t.link_id.to_numpy(), "user": t.author.to_numpy(), "side": (t.label == "rep").astype(float).to_numpy(),
                                        "n_comments": t.n_comments.to_numpy()}), 200)
        out[f"gt1_{name}"] = r["b_size"]["excess"]; out[f"{name}_n_dem"] = r["n_dem"]; out[f"{name}_n_rep"] = r["n_rep"]
    rows.append(out)
    print(w, round(out["gt1_canonical"], 4), round(out["gt1_trimmed"], 4), k, flush=True)
d = pd.DataFrame(rows)
ref = pkg.set_index("week").gt1_excess.reindex(d.week).to_numpy()
diff = float(np.nanmax(np.abs(d.gt1_canonical.to_numpy() - ref)))
print("max |canonical - package gt1_excess| =", diff)
assert diff < 1e-9, "canonical GT1 not reproduced"
OUT.mkdir(parents=True, exist_ok=True)
d.assign(tag="post-freeze").to_csv(OUT / "gt1_trim.csv", index=False)
