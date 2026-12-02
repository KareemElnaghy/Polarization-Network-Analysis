"""W4 layer 1: structure descriptors + error tests (post-freeze, exploratory). Rules: D:/SNA_final/rq2_structure/RULES.md"""
import time
from pathlib import Path
import numpy as np, pandas as pd, psutil, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.stats import spearmanr
try: psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
except Exception: pass
OUT = Path("D:/SNA_final/rq2_structure"); SCR = Path("C:/Users/admin/sna_final_scratch")
BF = Path("D:/analysis_v3/rq124_5pct/bfull")
DEADLINE = pd.Timestamp("2026-12-02 12:02")
gt = pd.read_csv("D:/analysis_v3/rq124_5pct/gt_cache/e298552ea126/gt_table.csv")
gt = gt[~gt.partial.astype(str).str.lower().eq("true")].set_index("week")
weeks = sorted(gt.index)
# user sides per week from the 5% A edge table
r5 = pd.read_parquet("D:/analysis_v3/rq3_5pct/edges/replies.parquet", columns=["comment_id", "week", "source", "target"])
e = pd.read_parquet(SCR / "A_edges_final_5pct.parquet", columns=["comment_id", "parent_comment_id", "stance_r", "stance_p"]).merge(r5, on="comment_id")
c = pd.concat([e[["comment_id", "week", "source", "stance_r"]].set_axis(["cid", "week", "u", "s"], axis=1),
               e[["parent_comment_id", "week", "target", "stance_p"]].set_axis(["cid", "week", "u", "s"], axis=1)]).drop_duplicates(["cid"])
c = c[c.s.isin(["democratic", "republican"])]
g = c.assign(v=np.where(c.s == "democratic", 1, -1), week=c.week.astype(str)).groupby(["week", "u"]).v.sum()
SIDE = {w: np.sign(d.droplevel(0)[d.droplevel(0) != 0]) for w, d in g.groupby(level=0)}
del e, c, r5


def describe(r, week, size, modularity=True):
    r = r[r.source != r.target]
    val = ((r.p_agree - r.p_disagree) * (1 - r.p_neutral)).to_numpy()
    src = r.source.to_numpy().astype(object); tgt = r.target.to_numpy().astype(object)
    a = np.where(src < tgt, src, tgt); b = np.where(src < tgt, tgt, src)
    p = pd.DataFrame({"a": a, "b": b, "v": val}).groupby(["a", "b"], sort=False).v.mean().reset_index()
    codes, nodes = pd.factorize(np.r_[p.a.to_numpy(), p.b.to_numpy()])
    m, n = len(p), len(nodes); u, v = codes[:m], codes[m:]

    def sym(w):
        M = sp.coo_matrix((w, (u, v)), shape=(n, n)).tocsr(); return M + M.T
    A = sym(np.ones(m)); deg = np.asarray(A.sum(1)).ravel()
    t = np.asarray((A @ A).multiply(A).sum(1)).ravel() / 2
    tri = t.sum() / 3; wedges = (deg * (deg - 1) / 2).sum()
    cl = np.where(deg > 1, 2 * t / np.maximum(deg * (deg - 1), 1), 0)
    s = np.sign(p.v.to_numpy()); nz = s != 0
    S = sym(s); S.eliminate_zeros(); N = abs(S)
    sig = (S @ S).multiply(S).sum() / 6; tot = (N @ N).multiply(N).sum() / 6
    bal = (tot + sig) / 2 / tot if tot else np.nan
    dp = pd.DataFrame({"s": src, "t": tgt}).drop_duplicates()
    recip = len(dp.merge(dp.rename(columns={"s": "t", "t": "s"}), on=["s", "t"])) / len(dp)
    x = np.r_[deg[u], deg[v]]; y = np.r_[deg[v], deg[u]]
    _, lab = connected_components(A, directed=False)
    side = SIDE.get(week, pd.Series(dtype=float)).reindex(nodes).to_numpy(float)
    both = ~np.isnan(side[u]) & ~np.isnan(side[v]); same = both & (side[u] == side[v]); cross = both & (side[u] != side[v])
    d = dict(size=size, week=week, n_replies=len(r), nodes=n, edges=m, density=2 * m / (n * (n - 1)), mean_degree=2 * m / n,
             clustering_global=3 * tri / wedges if wedges else np.nan, clustering_avg=cl.mean(), triangles=tri, balanced_triangle_share=bal,
             signed_triangles=tot, reciprocity=recip, degree_assortativity=np.corrcoef(x, y)[0, 1], giant_share=np.bincount(lab).max() / n,
             labelled_node_share=float((~np.isnan(side)).mean()), labelled_pairs=int(both.sum()),
             side_homophily=same.sum() / both.sum() if both.sum() else np.nan,
             neg_share_within_side=(s[same & nz] < 0).mean() if (same & nz).sum() else np.nan,
             neg_share_across_sides=(s[cross & nz] < 0).mean() if (cross & nz).sum() else np.nan,
             neg_share_all=(s[nz] < 0).mean(), modularity=np.nan)
    if modularity:
        import networkx as nx
        G = nx.Graph(); G.add_edges_from(zip(u.tolist(), v.tolist()))
        d["modularity"] = nx.community.modularity(G, nx.community.louvain_communities(G, seed=0))
    return d


f = OUT / "descriptors.csv"


def have():
    if not f.exists(): return set()
    x = pd.read_csv(f); return set(zip(x["size"].astype(str), x.week))


def save(d): pd.DataFrame([d]).to_csv(f, mode="a", header=not f.exists(), index=False)


def md(df, index=True):
    d = df.reset_index() if index else df
    c = [str(x) if str(x) != "index" else "" for x in d.columns]
    return chr(10).join(["| " + " | ".join(c) + " |", "|" + "---|" * len(c)] + ["| " + " | ".join("" if v != v else str(v) for v in r) + " |" for r in d.itertuples(index=False)])


def tests(note=""):
    D = pd.read_csv(f); D["size"] = D["size"].astype(str)
    pb = {s: pd.read_csv(f"D:/analysis_v3/rq3_{s}pct/results/E3_weekly_scores_wide.csv").set_index("week")["P_B[llm_cont]"] for s in ("5", "20")}
    G = gt.loc[weeks, "gt2_vote_polarization"].rank()
    err = lambda s: (s.reindex(weeks).rank() - G).abs() / len(weeks)
    targets = [("err_P_B", s, err(pb[s])) for s in ("5", "20") if (D["size"] == s).sum() >= 40]
    cw = SCR / "c_weekly.csv"
    if cw.exists():
        C = pd.read_csv(cw, index_col=0)
        targets += [("err_C_signed", "5", err(C.C_signed)), ("gain_Csigned_over_Cmlp", "5", err(C.C_mlp) - err(C.C_signed))]
    rows = []
    desc = [k for k in D.columns if k not in ("size", "week", "labelled_pairs", "signed_triangles")]
    for name, s, y in targets:
        d = D[D["size"] == s].set_index("week").reindex(weeks)
        for k in desc:
            x = d[k].astype(float); ok = x.notna() & y.notna()
            if ok.sum() < 40 or x[ok].nunique() < 3: continue
            rr = spearmanr(x[ok], y[ok]); q = pd.qcut(x[ok].rank(method="first"), 3, labels=["lo", "mid", "hi"])
            mm = y[ok].groupby(q, observed=True).mean()
            rows.append(dict(target=name, size=s, descriptor=k, n=int(ok.sum()), rho=rr.correlation, p=rr.pvalue, mean_low_tertile=mm["lo"], mean_high_tertile=mm["hi"]))
    T = pd.DataFrame(rows).sort_values("p").reset_index(drop=True)
    q = T.p * len(T) / (np.arange(len(T)) + 1); T["q_BH"] = np.minimum.accumulate(q.to_numpy()[::-1])[::-1].clip(max=1)
    T.to_csv(OUT / "error_tests.csv", index=False)
    med = D.groupby("size")[desc].median().T
    cnt = D["size"].value_counts().to_dict()
    rep = ["# W4 REPORT, layer 1 (post-freeze, exploratory; sha e298552ea126; descriptive, 51 weeks, low power)\n",
           f"\nWeeks with descriptors: {cnt}. {note}\n\n## Median descriptors per size\n\n", md(med.round(4)),
           f"\n\n## Error vs descriptor: {len(T)} tests, {int((T.q_BH < 0.05).sum())} pass BH-FDR 0.05, {int((T.p < 0.05).sum())} have raw p<0.05\n\nTen smallest p:\n\n", md(T.head(10).round(4), False),
           "\n\nCaveats: user sides are A sides from the 5% sample (low coverage, lower still on 20% and full graphs); error is a rank distance to the vote ground truth; "
           "modularity skipped for full-size weeks. Layer 3 (synthetic signed block model) not started: no time. Layer 2 is W5 (separate job).\n"]
    (OUT / "REPORT.md").write_text("".join(rep), encoding="utf-8")
    print("tests written", len(T), int((T.q_BH < 0.05).sum()), flush=True)


COLS = ["week", "source", "target", "p_agree", "p_neutral", "p_disagree"]
for size, path in (("5", "D:/analysis_v3/rq3_5pct/edges/replies.parquet"), ("20", "D:/analysis_v3/rq3_20pct/edges/replies.parquet")):
    done = have()
    R = pd.read_parquet(path, columns=COLS); R["week"] = R.week.astype(str)
    for w, d in R.groupby("week"):
        if w in weeks and (size, w) not in done and pd.Timestamp.now() < DEADLINE: save(describe(d, w, size))
    del R; print(size, "done", time.strftime("%T"), flush=True)
    tests()
C4 = ["pair_hash", "p_agree", "p_neutral", "p_disagree"]
# full-week labelling skips pairs already labelled for the 20% tier: union of the full export and the 20% labels
lab = pd.concat([pd.read_parquet(sorted(BF.glob("b_full_labels_*.parquet"))[-1], columns=C4),
                 pd.read_parquet("D:/analysis_v3/rq124_5pct/b20/b20_labels_union.parquet", columns=C4)]).drop_duplicates("pair_hash").set_index("pair_hash")
mk = Path("C:/Users/admin/Desktop/SNA/Polarization-Network-Analysis/results/labelling_v3/markers")
done = have()
for m in sorted(mk.glob("*__B__full.json")):
    w = m.name.split("__")[0]; p = BF / f"full_replies_{w}.parquet"
    if ("full", w) in done or w not in weeks or not p.exists() or pd.Timestamp.now() > DEADLINE: continue
    d = pd.read_parquet(p).join(lab, on="h"); cov = d.p_agree.notna().mean()
    if cov < 0.999: print(w, "coverage", round(cov, 4), "excluded", flush=True); continue
    d["week"] = d.week.astype(str)
    save(describe(d.dropna(subset=["p_agree"]), w, "full", modularity=False)); print("full", w, time.strftime("%T"), flush=True)
    tests()
print("W4 finished", flush=True)
