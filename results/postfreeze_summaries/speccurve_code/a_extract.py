"""Spec curve for Pipeline A, step 1 (runs on the 4080, rq124_5pct .venv). POST-FREEZE, EXPLORATORY.
Builds the per-edge table of the SCORED A edges for one size from a COPY of the A snapshot, with the confidence of each label Table 1 uses.
Baseline construction = rq124.a_adapter (A2 stance else A1 stance, A1 affect, A3 agreement) + chowdhury.edge_scores UNCHANGED.
usage: a_extract.py 5pct|20pct  -> ~/sna_final/speccurve_A/edges_<size>.parquet + extract_<size>.json"""
import json, sqlite3, sys
from pathlib import Path
import numpy as np, pandas as pd

H = Path.home()
sys.path.insert(0, str(H / "analysis_v3/repo"))
from src.algorithms.pipeline_a import chowdhury as C

size = sys.argv[1]
SC = H / "sna_final/speccurve_A"
snap = SC / "scratch" / ("pipelineA_5pct_final_20261128_024702.sqlite" if size == "5pct" else "pipelineA_20pct_partial_20261203_173503.sqlite")
sel = pd.read_parquet(H / f"analysis_v3/rq124_5pct/cache/sel_{size}.parquet")
rep = pd.read_parquet(H / ("analysis_v3/rq3_5pct/edges/replies.parquet" if size == "5pct" else "analysis_v3/rq3_20pct/edges/replies.parquet"),
                      columns=["comment_id", "source", "target"])
con = sqlite3.connect(f"file:{snap}?mode=ro&immutable=1", uri=True)
q = ("SELECT call, h, json_extract(fields,'$.stance'), json_extract(fields,'$.affect'), json_extract(fields,'$.agreement'),"
     " json_extract(conf,'$.stance.p_chosen'), json_extract(conf,'$.affect.p_chosen'), json_extract(conf,'$.agreement.p_chosen') FROM labels WHERE ok=1")
raw = pd.DataFrame(con.execute(q).fetchall(), columns=["call", "h", "stance", "affect", "agreement", "c_stance", "c_affect", "c_agr"])
con.close()
a1 = raw[raw.call == "A1"].set_index("h"); a2 = raw[raw.call == "A2"].set_index("h"); a3 = raw[raw.call == "A3"].set_index("h")
hs = pd.Index(raw.h.unique(), name="h")
lab = pd.DataFrame(index=hs)
lab["a1_stance"] = a1.stance.reindex(hs); lab["a1_affect"] = a1.affect.reindex(hs); lab["a2_stance"] = a2.stance.reindex(hs)
lab["a3_agreement"] = a3.agreement.reindex(hs)
lab["c_a1_stance"] = a1.c_stance.reindex(hs); lab["c_a1_affect"] = a1.c_affect.reindex(hs); lab["c_a3"] = a3.c_agr.reindex(hs)
lab = lab.reset_index()
stance = lab.a2_stance.where(lab.a2_stance.notna(), lab.a1_stance)
ext = pd.DataFrame({"pair_hash": lab.h, "comment1_stance": stance, "comment1_affect": lab.a1_affect, "comments_agreement": lab.a3_agreement})
e = C.edge_scores(sel, ext)
e["week"] = e.week.astype(str)
# identity inputs
wk_baseline = C.weekly(e).set_index("week")
# own-call hash of the parent (same priority as chowdhury.own_labels)
pri = {"edge": 0, "parent": 1, "root": 2}
own = sel.assign(_p=sel.role.map(pri)).sort_values("_p").drop_duplicates("comment_id").set_index("comment_id").h
e["h_p"] = e.parent_comment_id.map(own)
L = lab.set_index("h")
s_conf = L.c_a1_stance.where(L.a2_stance.isna())  # stance came from A1 only if there is no A2 row; A2 rows store no confidence
e["conf_stance_r"] = e.h.map(s_conf); e["conf_stance_p"] = e.h_p.map(s_conf)
e["conf_affect_r"] = e.h.map(L.c_a1_affect); e["conf_affect_p"] = e.h_p.map(L.c_a1_affect)
e["conf_agr"] = e.h.map(L.c_a3)
e["stance_src_r"] = np.where(e.h.map(L.a2_stance).notna(), "A2", "A1"); e["stance_src_p"] = np.where(e.h_p.map(L.a2_stance).notna(), "A2", "A1")
s = e[e.score.notna()].merge(rep, on="comment_id", how="left")
cols = ["comment_id", "parent_comment_id", "link_id", "week", "source", "target", "score", "relation", "affect", "agree", "conf_stance_r", "conf_stance_p",
        "conf_affect_r", "conf_affect_p", "conf_agr", "stance_src_r", "stance_src_p"]
s = s[cols].copy(); s["affect"] = s.affect.astype(bool); s["agree"] = s.agree.astype(bool)
s.to_parquet(SC / f"edges_{size}.parquet", index=False)
wk_baseline.reset_index().to_csv(SC / f"baseline_weekly_{size}.csv", index=False)
meta = {"size": size, "snap": snap.name, "n_edges_extracted": int(len(e)), "n_scored": int(len(s)), "source_missing": int(s.source.isna().sum()),
        "drops": e["drop"].value_counts().to_dict(), "all_five_conf_present": int(s[["conf_stance_r", "conf_stance_p", "conf_affect_r", "conf_affect_p", "conf_agr"]].notna().all(axis=1).sum()),
        "stance_from_A2_either_end": int(((s.stance_src_r == "A2") | (s.stance_src_p == "A2")).sum())}
(SC / f"extract_{size}.json").write_text(json.dumps(meta, indent=1)); print(json.dumps(meta, indent=1))
