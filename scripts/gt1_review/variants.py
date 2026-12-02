"""Thread-weighted within-thread variants of GT1 for one (week, sample) cell.

GT1 (src/ground_truth/dissimilarity.py) = 0.5 * sum_t |d_t/D - r_t/R|, which equals
    sum_t (n_t/N) * s_t,   s_t = |p_t - P| / (2 P (1 - P)),
with n_t = labelled users in thread t, p_t = Republican share in thread t, P = overall Republican share (over thread-user
pairs; recomputed for each shuffle because users differ in how many threads they enter). s_t is computed inside each thread; GT1 combines threads with weights proportional to n_t. The variants keep s_t and
change only the thread weights:
    a_equal      w_t = 1
    b_size       w_t = n_t                (identical to GT1)
    c_sqrt       w_t = sqrt(n_t)
    d_cap95      w_t = min(n_t, 95th percentile of n_t that week)
    a2_equal_min2  w_t = 1 for threads with >= 2 labelled users, else 0 (extra sensitivity, not requested)
value = sum_t w_t s_t / sum_t w_t. Null: GT1's exact shuffle (same user order, rng = default_rng(seed), rng.permutation(side)
per draw; group sizes kept, each user keeps all their threads). n_t and P do not change under the shuffle, so the weights are
fixed. excess = value - null_mean.

Inputs and filters are GT1's (src/gt_runs/cells.py::gt1_cell): thread_user rows in r/politics + r/PoliticalDiscussion,
main labels (venue=shared, leave-the-venue-out), heavy posters removed, optional sampled threads, >= 50 users per side.
"""
import guard  # noqa: F401  (env + priority first)

import math

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import sparse

ROOT = guard.ROOT
SUBS = ["politics", "PoliticalDiscussion"]
VARIANTS = ["a_equal", "b_size", "c_sqrt", "d_cap95", "a2_equal_min2"]
MIN_USERS = 50
_STATE = {}


def init_worker():
    guard.set_below_normal()
    lab = pd.read_parquet(ROOT / "data/processed/labels/venue=shared/set=main.parquet", columns=["author", "side"])
    _STATE["side_map"] = dict(zip(lab["author"], lab["side"]))
    hv = pd.read_parquet(ROOT / "data/processed/labels/heavy_posters.parquet", columns=["week_start", "author"])
    _STATE["heavy"] = hv.groupby("week_start")["author"].apply(set).to_dict()
    st = pd.read_parquet(ROOT / "data/processed/edges_sampled/sampled_threads.parquet", columns=["week_start", "link_id", "rate"])
    _STATE["sampled"] = st


def weights(n_t):
    cap = np.percentile(n_t, 95)
    return {"a_equal": np.ones_like(n_t), "b_size": n_t.copy(), "c_sqrt": np.sqrt(n_t), "d_cap95": np.minimum(n_t, cap),
            "a2_equal_min2": (n_t >= 2).astype(float)}, float(cap)


def per_thread(incT, side, n_t):
    """s_t; P (Republican share of thread-user pairs) is recomputed for each labelling, as GT1's R and D are."""
    r_t = incT @ side
    P = r_t.sum() / n_t.sum()
    return np.abs(r_t / n_t - P) / (2 * P * (1 - P))


def top_share(contrib, order_key, frac):
    m = contrib > 0
    c, k = contrib[m], order_key[m]
    if c.sum() == 0:
        return np.nan
    n = max(1, math.ceil(frac * len(c)))
    idx = np.argsort(-k, kind="stable")[:n]
    return float(c[idx].sum() / c.sum())


def compute(rows, n_perm, seed=0):
    """rows: DataFrame thread, user, side (0/1), n_comments. Returns per-variant dict plus GT1 reproduction numbers."""
    df = rows.copy()
    df["user"], df["thread"] = df["user"].astype(str), df["thread"].astype(str)
    agg = df.groupby(["thread", "user"], sort=False).agg(side=("side", "first"), n_comments=("n_comments", "sum")).reset_index()
    users, u_idx = np.unique(agg["user"].to_numpy(), return_inverse=True)
    threads, t_idx = np.unique(agg["thread"].to_numpy(), return_inverse=True)
    side = pd.Series(agg["side"].to_numpy(), index=agg["user"]).groupby(level=0).first().reindex(users).to_numpy().astype(float)
    n_rep, n_dem = int(side.sum()), int((1 - side).sum())
    out = {"n_dem": n_dem, "n_rep": n_rep}
    if min(n_rep, n_dem) < MIN_USERS:
        out["low_n"] = True
        return out
    out["low_n"] = False
    inc = sparse.csr_matrix((np.ones(len(u_idx)), (u_idx, t_idx)), shape=(len(users), len(threads)))
    incT = inc.T.tocsr()
    n_t = np.asarray(incT.sum(axis=1)).ravel()
    com_t = np.bincount(t_idx, weights=agg["n_comments"].to_numpy(dtype=float), minlength=len(threads))
    N = n_t.sum()
    P = float((incT @ side).sum() / N)
    W, cap = weights(n_t)
    s_obs = per_thread(incT, side, n_t)
    # GT1 exactly as dissimilarity.py (for the reproduction check)
    r_t, d_t = incT @ side, incT @ (1 - side)
    gt1_obs = 0.5 * float(np.abs(d_t / d_t.sum() - r_t / r_t.sum()).sum())
    rng = np.random.default_rng(seed)
    nulls = {v: np.empty(n_perm) for v in VARIANTS}
    gt1_null = np.empty(n_perm)
    for b in range(n_perm):
        s = rng.permutation(side)
        st = per_thread(incT, s, n_t)
        for v in VARIANTS:
            nulls[v][b] = (W[v] * st).sum() / W[v].sum()
        rr, dd = incT @ s, incT @ (1 - s)
        gt1_null[b] = 0.5 * float(np.abs(dd / dd.sum() - rr / rr.sum()).sum())
    out.update({"P_rep": P, "cap95": cap, "n_threads_all": len(threads), "n_comments_all": float(com_t.sum()),
                "n_thread_user": int(N), "singleton_threads": int((n_t == 1).sum()),
                "gt1_observed": gt1_obs, "gt1_null_mean": float(gt1_null.mean()), "gt1_excess": gt1_obs - float(gt1_null.mean())})
    for v in VARIANTS:
        w = W[v]
        val = float((w * s_obs).sum() / w.sum())
        nm, nsd = float(nulls[v].mean()), float(nulls[v].std(ddof=1))
        contrib = w * s_obs
        used = w > 0
        out[v] = {"value": val, "null_mean": nm, "null_sd": nsd, "excess": val - nm,
                  "n_threads": int(used.sum()), "n_comments": float(com_t[used].sum()),
                  "top1pct_share": top_share(contrib, contrib, 0.01), "top10pct_share": top_share(contrib, contrib, 0.10),
                  "top1pct_size_share": top_share(contrib, n_t, 0.01), "top10pct_size_share": top_share(contrib, n_t, 0.10)}
    return out


def cell(week, sample, n_perm):
    """One (week, sample) cell; sample is 'full' or a rate string like '0.05'."""
    f = ROOT / "data/processed/thread_user" / f"week={week}" / "part.parquet"
    tu = pq.read_table(f, columns=["subreddit", "link_id", "author", "n_comments"]).to_pandas()
    tu = tu[tu["subreddit"].isin(SUBS)]
    if sample != "full":
        st = _STATE["sampled"]
        links = set(st.loc[(st["week_start"] == week) & np.isclose(st["rate"], float(sample)), "link_id"])
        tu = tu[tu["link_id"].isin(links)]
    lab = tu["author"].map(_STATE["side_map"])
    tu = tu[lab.notna()].assign(label=lab[lab.notna()])
    heavy = _STATE["heavy"].get(week, set())
    if heavy:
        tu = tu[~tu["author"].isin(heavy)]
    rows = pd.DataFrame({"thread": tu["link_id"].to_numpy(), "user": tu["author"].to_numpy(),
                         "side": (tu["label"] == "rep").astype(float).to_numpy(), "n_comments": tu["n_comments"].to_numpy()})
    r = compute(rows, n_perm)
    r.update({"week_start": week, "sample": sample, "n_perm": n_perm})
    return r


def selftest():
    """Synthetic check that b_size equals GT1 (src/ground_truth/dissimilarity.py) observed and null exactly."""
    from src.ground_truth.dissimilarity import dissimilarity_index
    rng = np.random.default_rng(1)
    nu, nt = 400, 120
    rows = []
    for u in range(nu):
        sd = 1.0 if u % 3 == 0 else 0.0
        for t in rng.choice(nt, size=rng.integers(1, 6), replace=False):
            if sd == 1.0 and rng.random() < 0.5:
                t = t % 30
            rows.append((f"t{t}", f"u{u}", sd, int(rng.integers(1, 4))))
    df = pd.DataFrame(rows, columns=["thread", "user", "side", "n_comments"])
    mine = compute(df, n_perm=50)
    ref = dissimilarity_index(df.assign(label=df["side"].map({1.0: "rep", 0.0: "dem"}))[["thread", "user", "label"]], n_perm=50, seed=0)
    return {"ref_observed": ref["observed"], "b_value": mine["b_size"]["value"], "gt1_observed": mine["gt1_observed"],
            "ref_null_mean": ref["null_mean"], "b_null_mean": mine["b_size"]["null_mean"],
            "max_abs_diff": max(abs(ref["observed"] - mine["b_size"]["value"]), abs(ref["null_mean"] - mine["b_size"]["null_mean"]),
                                abs(ref["null_mean"] - mine["gt1_null_mean"]))}
