"""[SPLIT-HALF VARIANT, 7 Dec: per seed 0-4 / half 0-1 re-prep of each B-full week into cache/full_s<seed>h<half>; usage: gcn_prep_full_halves.py <shard> <nshards>; weeks assigned round-robin by size]
GCN "B full + A 20%" prep (4080, rq124 venv). Rules: RULES.md. Same as gcn_prep.py (20% branch) except R = B full-week reply tables with B probabilities from
(full store U 20% labels); replies without a B label are dropped. Weeks already prepared are skipped. Reads no ground truth. usage: gcn_prep_full.py [week ...]"""
import glob, hashlib, json, os, sys, time
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS"):
    os.environ[k] = "2"
sys.path.insert(0, os.path.expanduser("~/analysis_v3/repo"))
from pathlib import Path
import numpy as np, pandas as pd
from rq124 import a_adapter as AD, common as K
from rq124 import compare_5v20 as CM

ROOT = Path(os.path.expanduser("~/sna_final/gcn_c_v2/bfull_a20")); OUT = ROOT / "cache/full"
MJ = Path(os.path.expanduser("~/sna_final/misc_join"))
c = K.cfg()["paths"]; cache = K.WORK / "cache"
done = set()
snap = sorted(glob.glob(os.path.expanduser("~/analysis_v3/snap/pipelineA_20pct_*.sqlite")))[-1]
a20 = set(CM.a20_weeks(snap))
allw = sorted(p.name[13:23] for p in MJ.glob("full_replies_*.parquet"))
_sh, _n = int(sys.argv[1]), int(sys.argv[2])
weeks = [w for i, w in enumerate(sorted(allw)) if w in a20]  # all weeks; shard filter below after size sort
assert set(allw) <= a20, "B full weeks not all in the A snapshot"
if not weeks:
    print("no new weeks"); sys.exit(0)
sha = AD.sha256(snap)
lab = AD.extract_labels(snap, cache, sha)
sel = AD.build_sel_rate(0.2, str(CM.SAMPLED), str(CM.LAB / "data/worklist_A_20pct.jsonl.gz"), cache)
P1 = pd.read_parquet(MJ / "bfull_store_probs.parquet", columns=["h", "p_agree", "p_disagree"]).drop_duplicates("h")
P2 = pd.read_parquet(os.path.expanduser("~/analysis_v3/rq3_20pct/edges/replies.parquet"), columns=["h", "p_agree", "p_disagree"]).drop_duplicates("h")
P = pd.concat([P1, P2[~P2.h.isin(set(P1.h))]]).set_index("h")
print("B label table", len(P1), len(P2), len(P), flush=True)
_sz = {w: len(pd.read_parquet(MJ / f"full_replies_{w}.parquet", columns=["h"])) for w in weeks}
weeks = [w for i, w in enumerate(sorted(weeks, key=lambda w: -_sz[w])) if i % _n == _sh]; print("shard", _sh, weeks, flush=True)
R = pd.concat([pd.read_parquet(MJ / f"full_replies_{w}.parquet") for w in weeks], ignore_index=True)
R["week"] = R.week.astype(str); R = R.drop_duplicates("comment_id")
R = R.join(P, on="h"); cover = R.groupby("week").p_agree.apply(lambda s: s.notna().mean()); R = R[R.p_agree.notna()].reset_index(drop=True)
e = AD.edges_scored(sel, lab, "final"); e["week"] = e.week.astype(str)
E = R.merge(e[["comment_id", "stance_r", "stance_p", "affect", "agree", "score"]], on="comment_id", how="left")
pri = {"edge": 0, "parent": 1, "root": 2}
own = sel.assign(_p=sel.role.map(pri)).sort_values("_p").drop_duplicates("comment_id")[["comment_id", "h", "role", "parent_comment_id"]]
own = own.merge(lab, on="h", how="left").set_index("comment_id")
rep = E[["comment_id", "source", "week", "link_id"]].rename(columns={"source": "author"})
par = E[["comment_id", "target", "week", "link_id"]].join(own[["parent_comment_id"]], on="comment_id").dropna(subset=["parent_comment_id"])
par = par[["parent_comment_id", "target", "week", "link_id"]].rename(columns={"parent_comment_id": "comment_id", "target": "author"}).drop_duplicates("comment_id")
cm = pd.concat([rep, par]).drop_duplicates("comment_id")
cm = cm.join(own[["a1_stance", "a2_stance", "a1_affect", "a3_agreement", "role"]], on="comment_id")
cm["a3_agreement"] = cm.a3_agreement.where(cm.comment_id.isin(set(rep.comment_id)))
cm["final"] = cm.a2_stance.where(cm.a2_stance.notna(), cm.a1_stance)
uid = lambda s: int(hashlib.sha1(str(s).encode()).hexdigest()[:15], 16)
SIDES = ["democratic", "republican"]
for w in weeks:
  Ew0 = E[E.week == w].reset_index(drop=True); C0 = cm[cm.week == w]; universe = np.sort(Ew0.link_id.unique())
  for seed in range(5):
    for half, th in enumerate(K.split_halves(universe, w, seed)):
        ths = set(th); OUTH = ROOT / f"cache/full_s{seed}h{half}"; OUTH.mkdir(parents=True, exist_ok=True)
        if (OUTH / f"{w}.done").exists():
            continue
        Ew = Ew0[Ew0.link_id.isin(ths)].reset_index(drop=True); C = C0[C0.link_id.isin(ths)]
        users = pd.unique(pd.concat([Ew.source, Ew.target], ignore_index=True)); idx = pd.Series(np.arange(len(users)), index=users)
        node = C.author.map(idx); assert node.notna().all(); C = C.assign(node=node.astype(int))
        f = pd.DataFrame(index=pd.RangeIndex(len(users)))
        f["n_comments"] = C.groupby("node").size(); f["n_comments"] = f.n_comments.fillna(0)

        def share(col, yes, among):
            x = C[C[col].isin(among)]
            return (x[col] == yes).groupby(x.node).mean()
        f["affect_share"] = share("a1_affect", "yes", ["yes", "no"])
        f["agree_rate"] = share("a3_agreement", "yes", ["yes", "no"])
        for nm, side in (("share_dem", "democratic"), ("share_rep", "republican"), ("share_dk", "dont_know")):
            f[nm] = share("a1_stance", side, ["democratic", "republican", "dont_know"])
        for col, name in (("a2_stance", "label"), ("final", "label_final")):
            x = C[C[col].isin(SIDES)]; n = x.groupby(["node", col]).size().unstack(fill_value=0).reindex(columns=SIDES, fill_value=0)
            f[name] = pd.Series(np.where(n.republican > n.democratic, 1.0, np.where(n.democratic > n.republican, 0.0, np.nan)), index=n.index)
        ns, nt = idx[Ew.source].to_numpy(), idx[Ew.target].to_numpy()
        deg = np.bincount(np.r_[ns[ns != nt], nt[ns != nt]], minlength=len(users))
        f["log_deg"] = np.log1p(deg); f["log_comments"] = np.log1p(f.n_comments)
        f["has_comment"] = (f.n_comments > 0).astype(float); f["share_side"] = f.share_dem.fillna(0) + f.share_rep.fillna(0)
        f["uid"] = [uid(u) for u in users]
        f.to_parquet(OUTH / f"nodes_{w}.parquet", index=False)
        T = pd.DataFrame({"ns": ns, "nt": nt, "link_id": Ew.link_id.to_numpy(), "w": (Ew.p_agree - Ew.p_disagree).to_numpy(float),
                          "aff": Ew.affect.map({True: 1.0, False: 0.0}).astype(float).to_numpy(), "agr": Ew.agree.map({True: 1.0, False: 0.0}).astype(float).to_numpy(),
                          "ps_a": Ew.stance_r.map({"republican": 1.0, "democratic": 0.0}).astype(float).to_numpy(),
                          "pt_a": Ew.stance_p.map({"republican": 1.0, "democratic": 0.0}).astype(float).to_numpy()})
        T.to_parquet(OUTH / f"edges_{w}.parquet", index=False)
        rec = {"week": w, "seed": seed, "half": half, "users": int(len(users)), "replies": int(len(T)), "labelled_a2": int(f.label.notna().sum()), "prepared": time.strftime("%F %T")}
        (OUTH / f"{w}.done").write_text(json.dumps(rec)); print(w, seed, half, rec["users"], rec["replies"], rec["labelled_a2"], flush=True)
print("shard done", _sh, flush=True)
