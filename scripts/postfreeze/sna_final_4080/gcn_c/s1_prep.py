"""W3 stage 1 (rq124 .venv): build user-week nodes, features, labels, edges for the 5% GCN. POST-FREEZE, EXPLORATORY."""
import os, sys, json, time
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS"):
    os.environ[k] = "2"
sys.path.insert(0, os.path.expanduser("~/analysis_v3/repo"))
from pathlib import Path
import numpy as np, pandas as pd
from rq124 import a_adapter as AD, common as K

OUT = Path(os.path.expanduser("~/sna_final/gcn_c/cache")); OUT.mkdir(parents=True, exist_ok=True)
SHA = "af90107326d8398ad1ef352de5710bbcc4a6c19686952766b2936329f2f0e43c"
SNAP = os.path.expanduser("~/analysis_v3/snap/pipelineA_5pct_final_20261128_024702.sqlite")
c = K.cfg()["paths"]
cache = K.WORK / "cache"
lab = AD.extract_labels(SNAP, cache, SHA)
sel = AD.build_sel(str(K.ex(c["edges"])), str(K.ex(c["edges_sampled_parent"])), str(K.ex(c["worklist_a"])), cache)
R = pd.read_parquet(K.ex(c["replies"]))
R["week"] = R.week.astype(str)
R = R.drop_duplicates("comment_id").reset_index(drop=True)
e = AD.edges_scored(sel, lab, "final")
e["week"] = e.week.astype(str)
keep = ["comment_id", "stance_r", "stance_p", "affect_r", "affect_p", "agreement", "relation", "affect", "agree", "drop", "score"]
E = R.merge(e[keep], on="comment_id", how="left")
print("edges", len(E), "A rows", E.stance_r.notna().sum())

# own labels per comment (edge > parent > root priority), with A1, A2, affect, A3
pri = {"edge": 0, "parent": 1, "root": 2}
own = sel.assign(_p=sel.role.map(pri)).sort_values("_p").drop_duplicates("comment_id")[["comment_id", "h", "role"]].merge(lab, on="h", how="left")
own["final"] = own.a2_stance.where(own.a2_stance.notna(), own.a1_stance)
own = own.set_index("comment_id")

# comments with author and week
rep = E[["comment_id", "source", "week"]].rename(columns={"source": "author"})
par = E.merge(sel[sel.role == "edge"][["comment_id", "parent_comment_id"]], on="comment_id")[["parent_comment_id", "target", "week"]]
par = par.rename(columns={"parent_comment_id": "comment_id", "target": "author"}).drop_duplicates("comment_id")
cm = pd.concat([rep, par]).drop_duplicates("comment_id")
cm = cm.join(own[["a1_stance", "final", "a1_affect", "a3_agreement", "role"]], on="comment_id")
cm["a3_agreement"] = cm.a3_agreement.where(cm.role == "edge")
print("comments", len(cm), "with A1", cm.a1_stance.notna().sum())

# nodes
nodes = pd.concat([E[["source", "week"]].rename(columns={"source": "user"}), E[["target", "week"]].rename(columns={"target": "user"})]).drop_duplicates().reset_index(drop=True)
nodes["node"] = np.arange(len(nodes))
key = {(u, w): i for u, w, i in zip(nodes.user, nodes.week, nodes.node)}
cm["node"] = [key.get((u, w), -1) for u, w in zip(cm.author, cm.week)]
assert (cm.node >= 0).all()
g = cm.groupby("node")
f = pd.DataFrame({"n_comments": g.size()})
a1 = cm[cm.a1_stance.notna()]
ga = a1.groupby("node")
f["share_dem"] = ga.a1_stance.apply(lambda x: (x == "democratic").mean())
f["share_rep"] = ga.a1_stance.apply(lambda x: (x == "republican").mean())
f["share_dk"] = ga.a1_stance.apply(lambda x: (x == "dont_know").mean())
f["share_side"] = f.share_dem + f.share_rep
af = cm[cm.a1_affect.isin(["yes", "no"])]
f["share_affect"] = af.groupby("node").a1_affect.apply(lambda x: (x == "yes").mean())
ag = cm[cm.a3_agreement.isin(["yes", "no"])]
f["share_agree"] = ag.groupby("node").a3_agreement.apply(lambda x: (x == "yes").mean())
fin = cm[cm.final.isin(["democratic", "republican"])]
cnt = fin.groupby(["node", "final"]).size().unstack(fill_value=0)
f["n_dem_final"] = cnt.get("democratic", pd.Series(dtype=float)); f["n_rep_final"] = cnt.get("republican", pd.Series(dtype=float))
f = f.reindex(nodes.node)
f[["n_dem_final", "n_rep_final"]] = f[["n_dem_final", "n_rep_final"]].fillna(0)
f["label"] = np.where(f.n_rep_final > f.n_dem_final, 1.0, np.where(f.n_dem_final > f.n_rep_final, 0.0, np.nan))
f["has_comment"] = f.n_comments.notna().astype(float)
f["n_comments"] = f.n_comments.fillna(0)
for k in ("share_dem", "share_rep", "share_dk", "share_side", "share_affect", "share_agree"):
    f[k] = f[k].fillna(0.0)
# graph edges
E["ns"] = [key[(u, w)] for u, w in zip(E.source, E.week)]
E["nt"] = [key[(u, w)] for u, w in zip(E.target, E.week)]
E["w_soft"] = E.p_agree - E.p_disagree
E["w_vader"] = E.vader
deg = np.bincount(np.r_[E.ns.values[E.ns != E.nt], E.nt.values[E.ns != E.nt]], minlength=len(nodes))
f["log_deg"] = np.log1p(deg); f["log_comments"] = np.log1p(f.n_comments)
N = pd.concat([nodes.reset_index(drop=True), f.reset_index(drop=True)], axis=1)
N.to_parquet(OUT / "nodes_5pct.parquet", index=False)
E.drop(columns=["f_agreement"]).to_parquet(OUT / "edges_5pct.parquet", index=False)
print("nodes", len(N), "labelled", int(N.label.notna().sum()), "rep share of labels", float(N.label.mean()))
json.dump({"nodes": len(N), "labelled": int(N.label.notna().sum()), "edges": len(E), "weeks": int(N.week.nunique())}, open(OUT / "prep_summary.json", "w"))
