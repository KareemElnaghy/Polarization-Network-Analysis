"""W7 silver-label check of A's sides (post-freeze, exploratory). Rules: D:\SNA_final\silver\RULES.md"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd, psutil
try: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
except Exception: pass
OUT = Path(r"D:\SNA_final\silver"); SCR = Path(r"C:\Users\admin\sna_final_scratch")
REP_S = ["The_Donald", "Republican", "Conservative", "HillaryForPrison", "trump"]
DEM_S = ["hillaryclinton", "SandersForPresident", "democrats", "Liberal", "BernieSanders"]
act = pd.read_parquet(r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis\data\processed\user_profiles\user_subreddit_activity.parquet", columns=["author", "subreddit", "n_comments"])
r = act[act.subreddit.isin(REP_S)].groupby("author").n_comments.sum(); d = act[act.subreddit.isin(DEM_S)].groupby("author").n_comments.sum()
u = pd.concat([r.rename("r"), d.rename("d")], axis=1).fillna(0)
silver = pd.Series("none", index=u.index)
silver[(u.r >= 5) & (u.d == 0)] = "republican"; silver[(u.d >= 5) & (u.r == 0)] = "democratic"
silver = silver[silver != "none"]
rep = pd.read_parquet(r"D:\analysis_v3\rq3_5pct\edges\replies.parquet", columns=["comment_id", "source", "target"])
log = {"silver_users": silver.value_counts().to_dict()}
out_rows = []; md = ["# W7 REPORT (post-freeze, exploratory; sha e298552ea126)\n", "Silver set (same kind of definition as GT1's sides): " + json.dumps(log["silver_users"]) + "\n"]
def rate(m): return None if len(m) == 0 else float(m.mean())
for tag in ("final", "oneshot"):
    e = pd.read_parquet(SCR / f"A_edges_{tag}_5pct.parquet", columns=["comment_id", "parent_comment_id", "stance_r", "stance_p"]).merge(rep, on="comment_id")
    c1 = e[["comment_id", "source", "stance_r"]].rename(columns={"source": "author", "stance_r": "A"})
    c2 = e[["parent_comment_id", "target", "stance_p"]].rename(columns={"parent_comment_id": "comment_id", "target": "author", "stance_p": "A"}).dropna(subset=["comment_id"])
    c = pd.concat([c1, c2]).drop_duplicates("comment_id")
    c["silver"] = c.author.map(silver); c = c.dropna(subset=["silver"])
    c["Aside"] = c.A.where(c.A.isin(["democratic", "republican"]), "dont_know")
    ct = pd.crosstab(c.silver, c.Aside); ct.to_csv(OUT / f"confusion_comments_{tag}.csv")
    lab = c[c.Aside != "dont_know"]
    acc = float((lab.silver == lab.Aside).mean()); maj = lab.silver.value_counts(normalize=True).max()
    # user level
    g = lab.groupby("author").Aside.agg(["size", lambda s: (s == "democratic").sum(), lambda s: (s == "republican").sum()]); g.columns = ["n", "dem", "rep"]
    g = g[g.n >= 2]; g["Au"] = np.where(g.dem > g.rep, "democratic", np.where(g.rep > g.dem, "republican", "none")); g = g[g.Au != "none"]
    g["silver"] = g.index.map(silver)
    uacc = float((g.silver == g.Au).mean()); umaj = g.silver.value_counts(normalize=True).max()
    rng = np.random.default_rng(0); au = g.index.values; ok = (g.silver == g.Au).values
    boot = [ok[rng.integers(0, len(ok), len(ok))].mean() for _ in range(2000)]
    ctu = pd.crosstab(g.silver, g.Au); ctu.to_csv(OUT / f"confusion_users_{tag}.csv")
    per = {s: float((lab[lab.silver == s].Aside == s).mean()) for s in ("democratic", "republican")}
    prec = {s: float((lab[lab.Aside == s].silver == s).mean()) for s in ("democratic", "republican")}
    row = dict(A=tag, n_comments=len(c), coverage_comments=float((c.Aside != "dont_know").mean()), acc_comments=acc, majority_baseline_comments=float(maj),
               recall_dem=per["democratic"], recall_rep=per["republican"], precision_dem=prec["democratic"], precision_rep=prec["republican"],
               n_users_with_A_side=len(g), acc_users=uacc, acc_users_ci_lo=float(np.quantile(boot, .025)), acc_users_ci_hi=float(np.quantile(boot, .975)), majority_baseline_users=float(umaj))
    out_rows.append(row)
    md.append(f"\n## A = {tag}\nComments (n={len(c)}): coverage {row['coverage_comments']:.3f}; accuracy {acc:.3f} vs always-majority {maj:.3f}; recall dem {per['democratic']:.3f} rep {per['republican']:.3f}; precision dem {prec['democratic']:.3f} rep {prec['republican']:.3f}.\nUsers with an A side (n={len(g)}): accuracy {uacc:.3f} (95% CI {row['acc_users_ci_lo']:.3f} to {row['acc_users_ci_hi']:.3f}) vs always-majority {umaj:.3f}.\n")
pd.DataFrame(out_rows).to_csv(OUT / "silver_vs_A.csv", index=False)
md.append("\nCaveat: subreddit membership is not stance; the silver sides share the GT1 side definition (posting in partisan subs), so this validates A against GT1's own definition, not against true stance.\n")
(OUT / "REPORT.md").write_text("".join(md), encoding="utf-8")
print("".join(md))
