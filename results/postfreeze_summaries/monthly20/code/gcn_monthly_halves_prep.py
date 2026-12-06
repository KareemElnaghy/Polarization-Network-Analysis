"""Monthly 20% split-half prep (rq124 .venv). POST-FREEZE, EXPLORATORY. Rebuilds each pooled month from the threads of each split-half (seed 0-4, half 0/1, K.split_halves(universe, month key, seed)) into cache/20pct_monthly_s<seed>h<half>; prepared ones skipped. Reads no ground truth."""
import glob, hashlib, json, os, sys, time
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS"):
    os.environ[k] = "2"
sys.path.insert(0, os.path.expanduser("~/analysis_v3/repo"))
from pathlib import Path
import numpy as np, pandas as pd
from rq124 import a_adapter as AD, common as K

SIZE = "20pct"  # per-half re-prep of the chosen 20% weeks (RULES.md: side map refit on each half)
ROOT = Path(os.path.expanduser("~/sna_final/gcn_c_v2")); OUT = ROOT / "cache" / SIZE
SHA5 = "af90107326d8398ad1ef352de5710bbcc4a6c19686952766b2936329f2f0e43c"
c = K.cfg()["paths"]; cache = K.WORK / "cache"
done = set()
if SIZE == "5pct":
    snap = os.path.expanduser("~/analysis_v3/snap/pipelineA_5pct_final_20261128_024702.sqlite")
    weeks = [w for w in K.weeks_full() if w not in done]
else:
    from rq124 import compare_5v20 as CM
    snap = sorted(glob.glob(os.path.expanduser("~/analysis_v3/snap/pipelineA_20pct_*.sqlite")))[-1]
    weeks = [w for w in CM.a20_weeks(snap) if w not in done]
if not weeks:
    print("no new weeks"); sys.exit(0)
sha = SHA5 if SIZE == "5pct" else AD.sha256(snap)
lab = AD.extract_labels(snap, cache, sha)
if SIZE == "5pct":
    sel = AD.build_sel(str(K.ex(c["edges"])), str(K.ex(c["edges_sampled_parent"])), str(K.ex(c["worklist_a"])), cache)
    R = pd.read_parquet(K.ex(c["replies"]))
else:
    sel = AD.build_sel_rate(0.2, str(CM.SAMPLED), str(CM.LAB / "data/worklist_A_20pct.jsonl.gz"), cache)
    R = pd.read_parquet(os.path.expanduser("~/analysis_v3/rq3_20pct/edges/replies.parquet"))
R["week"] = R.week.astype(str)
R = R.drop_duplicates("comment_id"); R = R[R.week.isin(weeks)].reset_index(drop=True)
assert R.p_agree.notna().all() and R.p_disagree.notna().all(), "B labels missing"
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
uid = lambda s: int(hashlib.sha1(str(s).encode()).hexdigest()[:15], 16)  # no user names leave this stage
SIDES = ["democratic", "republican"]
summary = []
HALFROOT = ROOT / "cache"
MON = json.loads((ROOT / "inputs/monthly_windows.json").read_text())
for mkey, mweeks in MON.items():
    w = "2016-" + mkey[1:3]
    mweeks = [x for x in mweeks if x in set(weeks)]
    if len(mweeks) < 3:
        continue
    Ew0 = E[E.week.isin(mweeks)].reset_index(drop=True); C0 = cm[cm.week.isin(mweeks)]
    universe = np.sort(Ew0.link_id.unique())
    for seed in range(5):
        for half, th in enumerate(K.split_halves(universe, mkey, seed)):
            ths = set(th); OUTH = HALFROOT / f"20pct_monthly_s{seed}h{half}"; OUTH.mkdir(parents=True, exist_ok=True)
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
            rec = {"week": w, "snapshot": os.path.basename(snap), "sha12": sha[:12], "users": int(len(users)), "replies": int(len(T)),
                   "labelled_a2": int(f.label.notna().sum()), "labelled_final_rule": int(f.label_final.notna().sum()),
                   "rep_share": float(f.label.mean()), "a_rows_missing": int(Ew.stance_r.isna().sum()), "prepared": time.strftime("%F %T")}
            (OUTH / f"{w}.done").write_text(json.dumps(rec)); summary.append(rec)
            print(w, rec["users"], rec["replies"], rec["labelled_a2"], rec["labelled_final_rule"], rec["a_rows_missing"], flush=True)
