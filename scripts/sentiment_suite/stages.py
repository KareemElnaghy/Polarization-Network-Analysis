"""Weekly levels and cross-side gaps for VADER, Detoxify toxicity and RoBERTa sentiment (main .venv)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import OUT, TMP, log, write_json, MAX_WORKERS  # noqa: E402

import json
import time
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

import gapwork  # noqa: E402

PARTIAL = {"2015-12-28", "2016-12-26"}
VADER_CUT = 0.05   # same cut-offs as the RQ III arm vader3 (config.yaml vader_threshold 0.05)
# model -> (primary measure, sign for the polarization column), secondary measures (sign)
MODELS = {
    "vader": {"primary": ("vader_mean", -1, "vader_polarization"), "secondary": [("vader_neg", +1, "vader_neg_polarization")]},
    "toxicity": {"primary": ("tox_mean", +1, "toxicity_polarization"), "secondary": [("tox_high", +1, "tox_high_polarization")]},
    "roberta": {"primary": ("rob_signed", -1, "roberta_polarization"), "secondary": [("rob_neg", +1, "rob_neg_polarization")]},
}
SCORE_DIR = OUT / "scores"


def base():
    return pd.read_parquet(TMP / "base.parquet")


def model_values(model: str, b: pd.DataFrame) -> pd.DataFrame:
    """Per-reply measures for one model, aligned to base rows (NaN where not scored)."""
    if model == "vader":
        v = b["vader"].to_numpy()
        return pd.DataFrame({"vader_mean": v, "vader_neg": (v <= -VADER_CUT).astype(float),
                             "vader_pos": (v >= VADER_CUT).astype(float),
                             "vader_neu": ((v > -VADER_CUT) & (v < VADER_CUT)).astype(float)}, index=b.index)
    sc = load_scores(model)
    sc = b[["comment_id"]].merge(sc, on="comment_id", how="left")
    if model == "toxicity":
        out = pd.DataFrame(index=b.index)
        for c in [c for c in sc.columns if c != "comment_id"]:
            out[f"tox_{c}" if c != "toxicity" else "tox_mean"] = sc[c].to_numpy()
        t = sc["toxicity"].to_numpy()
        out["tox_high"] = np.where(np.isfinite(t), (t > 0.5).astype(float), np.nan)
        return out
    pn, pu, pp = (sc[c].to_numpy() for c in ("negative", "neutral", "positive"))
    ok = np.isfinite(pn)
    am = np.argmax(np.nan_to_num(np.vstack([pn, pu, pp])), 0)
    return pd.DataFrame({"rob_signed": pp - pn, "rob_p_neg": pn, "rob_p_neu": pu, "rob_p_pos": pp,
                         "rob_neg": np.where(ok, (am == 0).astype(float), np.nan),
                         "rob_neu": np.where(ok, (am == 1).astype(float), np.nan),
                         "rob_pos": np.where(ok, (am == 2).astype(float), np.nan)}, index=b.index)


def load_scores(model: str) -> pd.DataFrame:
    files = sorted((SCORE_DIR / model).glob("chunk_*.csv"))
    if not files:
        raise FileNotFoundError(f"no score chunks for {model}")
    d = pd.concat([pd.read_csv(f, dtype={"comment_id": str}) for f in files], ignore_index=True)
    return d.drop_duplicates("comment_id")


# ------------------------------------------------------------------ levels
def levels(models: list[str], fname: str):
    b = base()
    parts = [b[["week", "subreddit", "par"]]]
    for m in models:
        parts.append(model_values(m, b))
    d = pd.concat(parts, axis=1)
    vals = [c for c in d.columns if c not in ("week", "subreddit", "par")]
    rows = []
    for split in ("full", "odd", "even"):
        ds = d if split == "full" else d[d["par"] == (1 if split == "odd" else 0)]
        for sub in ("all", "politics", "PoliticalDiscussion"):
            dd = ds if sub == "all" else ds[ds["subreddit"] == sub]
            g = dd.groupby("week")
            agg = g[vals].mean()
            agg["n_replies"] = g.size()
            for v in vals:
                agg[f"n_{v}"] = g[v].count()
            agg = agg.reset_index().rename(columns={"week": "week_start"})
            agg.insert(1, "subreddit", sub)
            agg.insert(2, "split", split)
            rows.append(agg)
    out = pd.concat(rows, ignore_index=True)
    # keep only one count column per model when they are identical
    out["partial"] = out["week_start"].isin(PARTIAL)
    out.to_csv(OUT / fname, index=False)
    log(f"levels written: {fname} ({len(out)} rows)")
    return out


# ------------------------------------------------------------------ gaps
def gap_input(model: str) -> Path:
    p = TMP / f"gapin_{model}.parquet"
    if p.exists():
        return p
    b = base()
    v = model_values(model, b)
    d = pd.concat([b[["comment_id", "week", "source", "target", "s_side", "t_side", "par"]], v], axis=1)
    d = d[d["s_side"].notna() & d["t_side"].notna()].copy()
    d["s_side"] = d["s_side"].astype(np.int8)
    d["t_side"] = d["t_side"].astype(np.int8)
    pq.write_table(pa.Table.from_pandas(d.reset_index(drop=True), preserve_index=False), p.with_suffix(".tmp"))
    p.with_suffix(".tmp").replace(p)
    log(f"gap input {model}: {len(d)} labelled replies")
    return p


def run_gaps(model: str, safety, tags=("full", "odd", "even"), workers_cap=None):
    inp = gap_input(model)
    spec = MODELS[model]
    measures = [spec["primary"][0]] + [s[0] for s in spec["secondary"]]
    wdir = TMP / "gaps" / model
    wdir.mkdir(parents=True, exist_ok=True)
    weeks = sorted(pd.read_parquet(inp, columns=["week"])["week"].unique())
    jobs = [{"model": model, "week": w, "tag": t, "inp": str(inp), "measures": measures,
             "out": str(wdir / f"{w}_{t}.json")} for t in tags for w in weeks]
    todo = [j for j in jobs if not Path(j["out"]).exists()]
    log(f"gaps {model}: {len(jobs)} tasks, {len(todo)} to do")
    t0, done = time.time(), len(jobs) - len(todo)
    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as ex:
        running = set()
        while todo or running:
            _, mw = safety.brakes()
            cut, _ = safety.vllm.poll()
            allowed = 1 if cut else mw
            if workers_cap:
                allowed = min(allowed, workers_cap)
            if todo and len(running) < allowed and safety.wait_ok(f"gaps {model}"):
                running.add(ex.submit(gapwork.gap_task, todo.pop(0)))
                continue
            if running:
                fin, running = wait(running, timeout=30, return_when=FIRST_COMPLETED)
                for f in fin:
                    f.result()
                    done += 1
                heartbeat(f"gaps {model}", done, len(jobs), t0)
            elif todo:
                time.sleep(30)
    return assemble_gaps(model)


def heartbeat(stage, done, total, t0):
    from guard import STATUS_C
    el = time.time() - t0
    try:
        st = json.loads(STATUS_C.read_text()) if STATUS_C.exists() else {}
    except Exception:
        st = {}
    st.update({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": stage, "done": done, "total": total,
               "elapsed_min": round(el / 60, 1)})
    write_json(st, STATUS_C)


def assemble_gaps(model: str):
    spec = MODELS[model]
    wdir = TMP / "gaps" / model
    long = []
    for f in sorted(wdir.glob("*.json")):
        r = json.loads(f.read_text())
        for m, d in r.get("measures", {}).items():
            row = {"week_start": r["week"], "split": r["tag"], "measure": m, "n_labelled": r["n_labelled"],
                   "n_labelled_users": r.get("n_labelled_users"), "n_users_L": r.get("n_users_L"),
                   "n_repliers": r.get("n_repliers")}
            row.update({k: v for k, v in d.items() if not k.endswith("_perms")})
            long.append(row)
    L = pd.DataFrame(long)
    L["partial"] = L["week_start"].isin(PARTIAL)
    L.to_csv(TMP / f"gaps_long_{model}.csv", index=False)

    def block(m, sign, polname, prefix=""):
        d = L[(L["split"] == "full") & (L["measure"] == m)].set_index("week_start").sort_index()
        o = pd.DataFrame(index=d.index)
        o[f"{prefix}real"] = d["gap"]
        o[f"{prefix}null_mean"] = d["gap_null_mean"]
        o[f"{prefix}null_sd"] = d["gap_null_sd"]
        o[f"{prefix}excess"] = d["gap_excess"]
        o[f"{prefix}z"] = d["gap_z"]
        o[f"{prefix}band_lo"] = d["gap_boot_lo"]
        o[f"{prefix}band_hi"] = d["gap_boot_hi"]
        o[f"{prefix}outside_null"] = (d["gap_excess"].abs() > 2 * d["gap_null_sd"])
        o[polname] = sign * d["gap_excess"]
        for q in ("half_L", "half_R", "abs_gap"):
            o[f"{prefix}{q}"] = d[q]
            o[f"{prefix}{q}_excess"] = d[f"{q}_excess"]
            o[f"{prefix}{q}_z"] = d[f"{q}_z"]
            o[f"{prefix}{q}_null_mean"] = d[f"{q}_null_mean"]
        for t in ("LL", "LR", "RL", "RR"):
            o[f"{prefix}mean_{t}"] = d[t]
            o[f"{prefix}n_{t}"] = d[f"n_{t}"]
        o[f"{prefix}n_valid"] = d["n_valid"]
        return o, d

    m, sign, pol = spec["primary"]
    o, d = block(m, sign, pol)
    o.insert(0, "measure", m)
    for (m2, s2, p2) in spec["secondary"]:
        o2, _ = block(m2, s2, p2, prefix=f"{m2}__")
        o = o.join(o2)
    o["n_replies"] = d["n_labelled"]
    o["n_labelled_users"] = d["n_labelled_users"]
    o["left_share_users"] = d["n_users_L"] / d["n_labelled_users"]
    o["partial"] = o.index.isin(PARTIAL)
    o = o.reset_index()
    o.to_csv(OUT / f"weekly_gap_{model}.csv", index=False)
    log(f"weekly_gap_{model}.csv written ({len(o)} weeks)")
    return o
