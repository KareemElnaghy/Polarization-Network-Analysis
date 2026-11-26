"""D-M9 step 6: vLLM throughput at several client concurrencies + agreement with the existing Ollama qwen3.5 v2 rows on the same pairs.
Takes N real 5% shared-venue pairs (not pilot pairs) that already have Ollama rows, runs them into a fresh scratch store per setting,
and records edges/s, p50/p95 request latency, failures and peak GPU memory (nvidia-smi polled every second).
usage (WSL): python scripts/llm/bench_vllm.py --n 2000 --concurrency 32,64,128"""
import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, ".")
from src.algorithms.llm import extract, provenance
from src.algorithms.llm.backends import load_config, make_backend
from src.algorithms.llm.data import load_shared
from src.algorithms.llm.schema import pair_hash
from src.algorithms.llm.store import Store

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=2000)
ap.add_argument("--concurrency", default="32,64,128")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--name", default="bench_vllm")
ap.add_argument("--ref", choices=["ollama", "vllm"], default="ollama",
                help="reference rows for agreement: Ollama q4_K_M, or the existing vLLM bf16 rows (to test a server change, e.g. MTP speculative decoding)")
a = ap.parse_args()

cfg = load_config(backend="vllm")
if a.ref == "vllm":
    octx = {"model": cfg["model"], "quant": "bf16", "prompt_version": cfg["prompt_version"], "temperature": cfg["temperature"], "seed": cfg["seed"]}
else:
    ocfg = load_config(backend="ollama")
    octx = {"model": ocfg["model"], "quant": "Q4_K_M", "prompt_version": ocfg["prompt_version"], "temperature": ocfg["temperature"], "seed": ocfg["seed"]}
main = Store(cfg["store"])
old = main.table(octx).set_index("pair_hash")
e = load_shared(0.05)
pilot = set(pd.read_csv("data/llm/pilot/pilot_key_PRIVATE.csv").comment_id)  # ids only, to exclude pilot pairs
e = e[~e.comment_id.isin(pilot)].assign(h=lambda d: [pair_hash(p, b, cfg["max_chars"]) for p, b in zip(d.parent, d.body)])
e = e[e.h.isin(old.index)].drop_duplicates("h")
sample = e.sample(a.n, random_state=a.seed).reset_index(drop=True)
print(f"{len(e)} candidate pairs with Ollama rows; sampled {len(sample)}", flush=True)

run = provenance.new_run(a.name, cfg, ["configs/llm/llm.yaml"], sample_rate=0.05, n_pairs=a.n,
                         engine=provenance.engine_manifest(cfg, make_backend(cfg).info()))
sample[["comment_id", "week", "h"]].to_parquet(run / "pairs.parquet")


def prefix_counts() -> tuple:
    import requests
    try:
        txt = requests.get(cfg["base_url"] + "/metrics", timeout=10).text
    except Exception:
        return (0.0, 0.0)
    get = lambda k: sum(float(l.split()[-1]) for l in txt.splitlines() if l.startswith(f"vllm:{k}{{"))
    return (get("prefix_cache_hits_total"), get("prefix_cache_queries_total"))


def gpu_mem() -> int:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
        return int(out.stdout.split()[0])
    except Exception:
        return -1


rows, tables = [], {}
for conc in map(int, a.concurrency.split(",")):
    c = cfg | {"concurrency": conc}
    store_path = run / f"scratch_c{conc}.sqlite"
    s, b = Store(str(store_path)), make_backend(c)
    peak, done_flag = [gpu_mem()], threading.Event()

    def poll():
        while not done_flag.wait(1.0):
            peak.append(gpu_mem())
    th = threading.Thread(target=poll, daemon=True)
    th.start()
    t0, pc0 = time.time(), prefix_counts()
    cnt = extract.run(sample, b, s, c)
    pc1 = prefix_counts()
    wall = time.time() - t0
    done_flag.set()
    th.join()
    t = s.table(extract.context(c, b))
    tables[conc] = t
    r = {"concurrency": conc, "pairs": len(sample), "done": cnt["done"], "failed": cnt["failed"], "no_probs": cnt["no_probs"],
         "wall_s": round(wall, 1), "edges_per_s": round(cnt["done"] / wall, 2), "latency_p50_s": round(float(t.latency.quantile(0.5)), 2),
         "latency_p95_s": round(float(t.latency.quantile(0.95)), 2), "first_try_valid": float((t.retries == 0).mean()),
         "logprob_coverage": float(t.p_agree.notna().mean()), "prefix_cache_hit_rate": round((pc1[0] - pc0[0]) / max(pc1[1] - pc0[1], 1), 3), "gpu_mem_peak_mib": max(peak), "gpu_mem_median_mib": int(np.median(peak))}
    rows.append(r)
    print(json.dumps(r), flush=True)

bench = pd.DataFrame(rows)
bench.to_csv(run / "throughput.csv", index=False)

# agreement with the Ollama rows (same pairs); reported for every setting, headline = the configured concurrency (or the first)
attrs = ["agreement", "emotional_charge", "hostility", "personal_attack"]
agree_rows = []
for conc, t in tables.items():
    j = t.set_index("pair_hash").join(old[attrs + ["p_agree"]], how="inner", rsuffix="_old")
    r = {"concurrency": conc, "n": len(j)} | {f"match_{k}": float((j[k] == j[k + "_old"]).mean()) for k in attrs}
    ok = j.p_agree.notna() & j.p_agree_old.notna()
    r["spearman_p_agree"] = float(spearmanr(j.p_agree[ok], j.p_agree_old[ok]).statistic)
    r["confusion_agreement"] = pd.crosstab(j.agreement_old, j.agreement).to_dict()
    agree_rows.append(r)
    print(json.dumps(r), flush=True)
# run-to-run stability of vLLM itself across concurrency settings (batch non-determinism)
cs, lab = list(tables), {k: t.set_index("pair_hash").agreement for k, t in tables.items()}
stab = {f"{x}_vs_{y}": float((lab[x] == lab[y].reindex(lab[x].index)).mean()) for i, x in enumerate(cs) for y in cs[i + 1:]}
print("vLLM self-agreement across settings:", json.dumps(stab), flush=True)
(run / "agreement_vs_ollama.json").write_text(json.dumps({"vs_ollama": agree_rows, "self_agreement": stab}, indent=1))
head = agree_rows[0]
provenance.finish_run(run, "done", {"throughput": rows, "match_agreement": head["match_agreement"], "spearman_p_agree": head["spearman_p_agree"]},
                      "vLLM benchmark (concurrency sweep) + agreement with Ollama rows")
print("run folder", run)
