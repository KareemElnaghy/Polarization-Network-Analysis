"""Workers for the modularity check (importable by spawn workers).

M1 (label-free): replies in r/politics + r/PoliticalDiscussion from data/processed/edges_clean (already cleaned by Job C:
removed/deleted texts dropped, heavy posters and their incoming replies dropped, min-activity k applied; self-replies
dropped here). Samples: data/processed/edges_sampled/rate=0.2 / rate=0.05 (whole threads). Halves: crc32(comment_id) parity.
M2 (labelled-only): the GT2 v4 compact labelled unit (D:\\SNA_gt\\tmp\\gt2_v4\\compact; s05 filtered as scripts/crossside_v2).
Graph: undirected, weight = replies between the pair (both directions), largest connected component (LCC).
Q: networkx louvain_communities (resolution 1, weight) + modularity. Real: seeds 1, 2, 3 (Q_best); excess uses the seed-1 run.
Null: the LCC's reply-level multigraph rewired by stub swaps (every user keeps their reply count; self-loops rejected;
repeated pairs allowed), 20 rounds pairing all edges (~10 x E proposals), Q from one seed-1 Louvain run per null graph.
"""
import guard  # noqa: F401

import time
import zlib
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = guard.ROOT
EDGES = ROOT / "data/processed/edges_clean"
SAMPLED = {"s20": ROOT / "data/processed/edges_sampled/rate=0.2", "s05": ROOT / "data/processed/edges_sampled/rate=0.05"}
COMPACT = Path(r"D:\SNA_gt\tmp\gt2_v4\compact")
V2DAYS = Path(r"D:\SNA_gt\tmp\crossside_v2\days")      # read-only: M2 day tables from the crossside_v2 job
M1DAYS = guard.TMP / "m1days"
LABELS = ROOT / "data/processed/labels/venue=shared/set=main.parquet"
VENUE = ["politics", "PoliticalDiscussion"]
_S = {}


def init_worker():
    guard.set_below_normal()


def side_map():
    if "side" not in _S:
        lab = pd.read_parquet(LABELS, columns=["author", "side"])
        _S["side"] = dict(zip(lab["author"].astype(str), (lab["side"] == "rep").astype(int)))
    return _S["side"]


# ------------------------------------------------------------------ inputs
def m1_edges(week, tag):
    """(source, target, comment_id) label-free replies of the week; returns frame and drop counts."""
    if tag in SAMPLED:
        f = SAMPLED[tag] / f"week={week}" / "part.parquet"
    else:
        f = EDGES / f"week={week}" / "part.parquet"
    df = pq.read_table(f, columns=["comment_id", "source", "target"], filters=[("subreddit", "in", VENUE)]).to_pandas()
    drops = {"rows_read": int(len(df))}
    bad = df["source"].isin(["[deleted]", "[removed]", "AutoModerator"]) | df["target"].isin(["[deleted]", "[removed]", "AutoModerator"]) \
        | df["source"].isna() | df["target"].isna()
    drops["deleted_or_automoderator"] = int(bad.sum())
    selfr = df["source"] == df["target"]
    drops["self_replies"] = int((selfr & ~bad).sum())
    df = df[~bad & ~selfr]
    if tag in ("odd", "even"):
        par = np.fromiter((zlib.crc32(x.encode()) & 1 for x in df["comment_id"].astype(str)), np.int8, len(df))
        df = df[par == (1 if tag == "odd" else 0)]
    return df.reset_index(drop=True), drops


def m2_edges(week, tag):
    cols = ["comment_id", "source", "target", "s_side", "t_side"]
    base = "s20" if tag == "s20" else "full"
    df = pd.read_parquet(COMPACT / base / f"{week}.parquet", columns=cols)
    if tag == "s05":
        ids = pq.read_table(SAMPLED["s05"] / f"week={week}" / "part.parquet", columns=["comment_id"],
                            filters=[("subreddit", "in", VENUE)]).column("comment_id").to_pylist()
        df = df[df["comment_id"].isin(set(ids))]
    elif tag in ("odd", "even"):
        par = np.fromiter((zlib.crc32(x.encode()) & 1 for x in df["comment_id"].astype(str)), np.int8, len(df))
        df = df[par == (1 if tag == "odd" else 0)]
    df = df[df["source"] != df["target"]]
    return df.reset_index(drop=True), {"rows_read": int(len(df))}


# ------------------------------------------------------------------ graph pieces
def lcc_replies(src, tgt):
    """Integer reply ends restricted to the LCC; names of the nodes."""
    names, inv = np.unique(np.concatenate([src, tgt]), return_inverse=True)
    n = len(src)
    u, v = inv[:n], inv[n:]
    A = coo_matrix((np.ones(n), (u, v)), shape=(len(names), len(names)))
    ncomp, lab = connected_components(A, directed=False)
    big = np.argmax(np.bincount(lab))
    keep = (lab[u] == big)
    return u[keep], v[keep], names


def to_graph(u, v):
    a, b = np.minimum(u, v), np.maximum(u, v)
    key = a.astype(np.int64) * (int(max(u.max(), v.max())) + 1) + b
    uk, w = np.unique(key, return_counts=True)
    m = int(max(u.max(), v.max())) + 1
    G = nx.Graph()
    G.add_weighted_edges_from(zip((uk // m).tolist(), (uk % m).tolist(), w.tolist()))
    return G


def louvain(G, seed):
    c = nx.community.louvain_communities(G, weight="weight", resolution=1, seed=seed)
    return nx.community.modularity(G, c, weight="weight"), c


def rewire(u, v, rng, rounds=20):
    u, v = u.copy(), v.copy()
    E = len(u)
    for _ in range(rounds):
        p = rng.permutation(E)
        i, j = p[0:E - 1:2], p[1:E:2]
        flip = rng.random(len(j)) < 0.5
        uj, vj = np.where(flip, v[j], u[j]), np.where(flip, u[j], v[j])
        u[j], v[j] = uj, vj
        ok = (u[i] != v[j]) & (u[j] != v[i])
        vi = v[i].copy()
        v[i[ok]] = v[j[ok]]
        v[j[ok]] = vi[ok]
    return u, v


def label_agreement(comms, names, sides):
    """ARI and NMI between communities and left/right labels on labelled nodes; per-community left shares."""
    from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
    node_c, node_s = [], []
    rows = []
    for k, c in enumerate(sorted(comms, key=len, reverse=True)):
        ss = [sides.get(names[i]) for i in c]
        ss = [s for s in ss if s is not None]
        node_c += [k] * len(ss)
        node_s += ss
        if k < 10:
            rows.append({"rank": k + 1, "size": len(c), "n_labelled": len(ss), "left_share": float(1 - np.mean(ss)) if ss else np.nan})
    if len(set(node_s)) < 2:
        return np.nan, np.nan, len(node_s), rows
    return (float(adjusted_rand_score(node_s, node_c)), float(normalized_mutual_info_score(node_s, node_c)), len(node_s), rows)


def compute(src, tgt, sides, seed_key, n_null, restarts=(1, 2, 3)):
    u, v, names = lcc_replies(src, tgt)
    G = to_graph(u, v)
    qs = {}
    comms = None
    for s in restarts:
        q, c = louvain(G, s)
        qs[s] = q
        if comms is None or q >= max(qs.values()):
            comms, best = c, q
    q1 = qs[restarts[0]]
    rng = np.random.default_rng([zlib.crc32(seed_key.encode()), 7])
    nulls = []
    for _ in range(n_null):
        ru, rv = rewire(u, v, rng)
        nulls.append(louvain(to_graph(ru, rv), 1)[0])
    nulls = np.array(nulls)
    nm, ns = float(nulls.mean()), float(nulls.std(ddof=1)) if len(nulls) > 1 else np.nan
    res = {"Q": float(max(qs.values())), "Q_seed1": float(q1), "null_mean": nm, "null_sd": ns, "excess": float(q1 - nm),
           "z": float((q1 - nm) / ns) if ns and ns > 0 else np.nan, "null_lo": float(np.percentile(nulls, 2.5)),
           "null_hi": float(np.percentile(nulls, 97.5)), "nulls": nulls.tolist(), "n_null": int(len(nulls)),
           "n_nodes": G.number_of_nodes(), "n_edges": G.number_of_edges(), "n_replies": int(len(u)),
           "n_communities": len(comms), "largest_community": max(len(c) for c in comms),
           "largest_share": max(len(c) for c in comms) / G.number_of_nodes()}
    if sides is not None:
        ari, nmi, nl, rows = label_agreement(comms, names, sides)
        res.update({"ari": ari, "nmi": nmi, "n_labelled_nodes": nl, "top_communities": rows})
    return res


def week_cell(series, week, tag, n_null):
    t0 = time.time()
    if series == "M1":
        df, drops = m1_edges(week, tag)
        sides = side_map()
    else:
        df, drops = m2_edges(week, tag)
        sides = dict(zip(pd.concat([df["source"], df["target"]]).astype(str),
                         pd.concat([df["s_side"], df["t_side"]]).astype(int)))
    res = {"series": series, "week_start": week, "tag": tag, "drops": drops}
    if len(df):
        res.update(compute(df["source"].to_numpy().astype(str), df["target"].to_numpy().astype(str), sides,
                           f"mod:{series}:{week}:{tag}", n_null, restarts=(1, 2, 3) if tag == "full" else (1,)))
    res["seconds"] = round(time.time() - t0, 1)
    return res


# ------------------------------------------------------------------ daily
def m1_day_table(week):
    out = M1DAYS / f"{week}.parquet"
    if out.exists():
        return {"week": week, "rows": int(pq.ParquetFile(out).metadata.num_rows)}
    t = pq.read_table(EDGES / f"week={week}" / "part.parquet", columns=["source", "target", "created_utc"],
                      filters=[("subreddit", "in", VENUE)]).to_pandas()
    t = t[(t["source"] != t["target"]) & t["source"].notna() & t["target"].notna()]
    t = pd.DataFrame({"source": t["source"].astype(str), "target": t["target"].astype(str),
                      "day": t["created_utc"].dt.strftime("%Y-%m-%d")})
    M1DAYS.mkdir(parents=True, exist_ok=True)
    t.to_parquet(out, index=False)
    return {"week": week, "rows": int(len(t))}


def window_cell(series, center, weeks_needed, n_null):
    t0 = time.time()
    c = pd.Timestamp(center)
    days = [(c + pd.Timedelta(days=k)).strftime("%Y-%m-%d") for k in (-1, 0, 1)]
    root = M1DAYS if series == "M1" else V2DAYS
    cols = ["source", "target", "day"]
    df = pd.concat([pd.read_parquet(root / f"{w}.parquet", columns=cols) for w in weeks_needed], ignore_index=True)
    df = df[df["day"].isin(days) & (df["source"] != df["target"])]
    res = {"series": series, "center": center}
    if len(df):
        r = compute(df["source"].to_numpy().astype(str), df["target"].to_numpy().astype(str), None,
                    f"modwin:{series}:{center}", n_null, restarts=(1,))
        r.pop("nulls", None)
        res.update(r)
    res["seconds"] = round(time.time() - t0, 1)
    return res
