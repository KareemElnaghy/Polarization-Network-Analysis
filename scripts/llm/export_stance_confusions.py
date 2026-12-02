import sqlite3, json, os, sys
import pandas as pd
R0 = "/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis"
os.chdir("/home/ubuntu/pna"); sys.path.insert(0, R0)
from src.algorithms.llm.data import load_shared
run = f"{R0}/runs/llm/20261126T014950_tier5pct_stance2"
sel = pd.read_parquet(f"{run}/selected_edges.parquet")
e = load_shared(0.05)
body = e.set_index("comment_id").body; ptext = e.set_index("comment_id").parent
own = e.drop_duplicates("parent_comment_id").set_index("parent_comment_id").parent  # parent text keyed by parent id
def text_of(r):
    if r.role == "root": return own.get(r.comment_id, ""), ""
    return body.get(r.comment_id, ""), ptext.get(r.comment_id, "")
sel = sel.drop_duplicates("h")
tx = [text_of(r) for r in sel.itertuples()]
sel["comment1"] = [t[0] for t in tx]; sel["comment2"] = [t[1] for t in tx]
c = sqlite3.connect("file:/home/ubuntu/pna/data/llm/extractions.sqlite?mode=ro", uri=True)
st = pd.read_sql("select e.pair_hash,e.fields,p.field_probs from extractions e left join extraction_probs p using(pair_hash,model,quant,prompt_version,temperature,seed) where e.prompt_version='stance2'", c)
f = pd.json_normalize(st.fields.map(json.loads))
fp = st.field_probs.map(lambda s: json.loads(s)["comment1_stance"]["p"] if s else {})
P = pd.DataFrame(list(fp)).add_prefix("p_stance_")
st = pd.concat([st[["pair_hash"]], f, P], axis=1)
ex = st.comment1_stance_explanation.fillna(""); lab = st.comment1_stance
R = r"(Trump|Republican|GOP|Cruz|Rubio|Kasich|Christie|conservative|right[- ]wing)"
D = r"(Clinton|Hillary|HRC|Democrat|Sanders|Bernie|Obama|liberal|left[- ]wing)"
anti = lambda P_: ex.str.contains(r"(against|critici[sz]\w*|oppos\w*|mock\w*|attack\w*|disparag\w*|condemn\w*|ridicul\w*|skeptic\w* of|negative\w* (view|attitude|stance|tone) (of|toward|towards))\W+(\w+\W+){0,4}?" + P_, case=False)
pro = lambda P_: ex.str.contains(r"(support\w*|defend\w*|prais\w*|favou?r\w* of|endors\w*)\W+(\w+\W+){0,4}?" + P_, case=False)
aR, aD, pR, pD = anti(R), anti(D), pro(R), pro(D)
st["flag_rep_label_anti_R_expl"] = (lab == "republican") & aR & ~pR
st["flag_dem_label_anti_D_expl"] = (lab == "democratic") & aD & ~pD
st["flag_dontknow_but_side_in_expl"] = (lab == "dont_know") & (aR | aD | pR | pD) & ~ex.str.contains(r"without|neither|not (explicitly )?(support|oppos|tak)|no (clear|explicit)", case=False)
st["flag_low_confidence"] = st[[c for c in st if c.startswith("p_stance_")]].max(axis=1) < 0.7
st["flag_explanation_cut"] = ex.str.len() >= 199
fl = [c for c in st if c.startswith("flag_")]
out = sel[["h", "role", "comment_id", "parent_comment_id", "link_id", "week", "comment1", "comment2"]].merge(st, left_on="h", right_on="pair_hash").drop(columns="pair_hash")
d = f"{R0}/results/llm/stance_confusion"; os.makedirs(d, exist_ok=True)
out.to_parquet(f"{d}/stance2_5pct_all_labelled.parquet", index=False)
conf = out[out[[c for c in fl if c != "flag_explanation_cut"]].any(axis=1)]
conf.to_parquet(f"{d}/stance2_5pct_confusions.parquet", index=False)
conf.to_csv(f"{d}/stance2_5pct_confusions.csv", index=False)
# small hand-review sample: 50 per main flag
samp = pd.concat([out[out[f_]].sample(min(50, out[f_].sum()), random_state=0).assign(sample_flag=f_) for f_ in fl if f_ != "flag_explanation_cut"])
samp.to_csv(f"{d}/stance2_5pct_review_sample.csv", index=False)
print("labelled rows", len(out), "confusions", len(conf)); print(out[fl].sum().to_dict())
