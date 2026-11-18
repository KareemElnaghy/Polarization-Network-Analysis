"""P2 stability check (SPEC_ANALYSES A8.6): spread of the frustration heuristic at full density (D-E6a deviation-labelled; EXPLORATORY diagnostic).
For every week, rebuild Pipeline B's giant-component graph exactly as density_ladder.py does (continuous B, encoder signs), then rerun the
best-of-10 frustration heuristic for F_obs with different seeds. Seed 0 must reproduce the logged F_obs (parity check). No GT is read here.
Output: <out>/spread_by_week.csv (week, seed, F_obs) and <out>/graph_meta.csv. Resumable per batch; statistics are in heuristic_spread_stats.py.
usage: python scripts/final/heuristic_spread.py [--seeds 0-10] [--weeks all|w1,w2] [--workers 14] [--batch 6]"""
import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, ".")
from scripts.final.density_ladder import BACKBONE, load_edges
from src.algorithms.encoder import outputs as eo
from src.algorithms.llm.store import Store
from src.algorithms.pipeline_b import sign_inference as si
from src.algorithms.pipeline_b import structural as st


def _run(a):
    wk, seed, g, restarts = a
    return wk, seed, st._F(g, restarts, seed)[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0-10")
    ap.add_argument("--weeks", default="all")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--batch", type=int, default=6)
    ap.add_argument("--out", default="results/llm/final/ladder/heuristic_spread")
    ap.add_argument("--store", default="data/llm/encoder_outputs.sqlite")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.seeds.split("-"))
    seeds = list(range(lo, hi + 1))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    bc = yaml.safe_load(open("configs/llm/pipeline_b.yaml"))
    mc = yaml.safe_load(open("configs/llm/llm.yaml"))["max_chars"]
    all_weeks = sorted(p.name.split("=", 1)[1] for p in Path("data/processed/edges_clean").glob("week=*"))
    weeks = all_weeks if a.weeks == "all" else a.weeks.split(",")
    f_csv = out / "spread_by_week.csv"
    done = pd.read_csv(f_csv) if f_csv.exists() else pd.DataFrame(columns=["week", "seed", "F_obs"])
    have = {(w, s) for w, s in zip(done.week, done.seed)}
    todo = [w for w in weeks if any((w, s) not in have for s in seeds)]
    print(f"{len(todo)} weeks to do, seeds {seeds}", flush=True)
    ctx = eo.ctx_for(BACKBONE)
    enc = Store(a.store).table(ctx).drop(columns=["model", "quant", "prompt_version", "temperature", "seed"], errors="ignore")
    ex = ProcessPoolExecutor(a.workers)
    t0 = time.time()
    meta = []
    for i in range(0, len(todo), a.batch):
        ws = todo[i: i + a.batch]
        E, _, n_week = load_edges(1.0, ws, enc, mc)
        tasks = []
        for wk in ws:
            g0 = E[E.week == wk]
            d = g0.assign(w=si.continuous_llm(g0)).dropna(subset=["w"])
            full = st.build_graph(d, bc["pair_aggregation"])
            gi = st.giant(full)
            meta.append({"week": wk, "n_nodes_giant": len(gi["nodes"]), "n_pairs_giant": len(gi["w"])})
            tasks += [(wk, s, gi, bc["restarts"]) for s in seeds if (wk, s) not in have]
        res = list(ex.map(_run, tasks))
        done = pd.concat([done, pd.DataFrame(res, columns=["week", "seed", "F_obs"])], ignore_index=True)
        done.to_csv(f_csv, index=False)
        pd.DataFrame(meta).drop_duplicates("week").to_csv(out / "graph_meta.csv", mode="a", index=False, header=not (out / "graph_meta.csv").exists())
        print(f"batch {i // a.batch + 1}: {len(ws)} weeks, {len(tasks)} runs, total {(time.time() - t0) / 60:.1f} min", flush=True)
        meta = []
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
