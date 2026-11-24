"""Compare prompt / output-format / truncation variants on a running OpenAI-compatible server (llama-server or vLLM) on two axes, never on ground truth:
 quality  = agreement label vs the single-rater human pilot labels (150 items; accuracy, Cohen's kappa) plus label flips vs the first variant on long edges;
 speed    = edges/s at a given client concurrency, mean output tokens, invalid rate (random 5%-tier edges).
Variants are 'name:prompt:constrain:clip', e.g. v2json:v2:json_schema:1200  v3c600:v3:gbnf:600 (constrain: none | gbnf | vllm_regex | json_schema; clip = max chars per text).
usage: python scripts/llm/eval_prompt.py --url http://127.0.0.1:8081 --backend llama-server --model qwen3.5-9b --variants v2json:v2:json_schema:1200,v3c600:v3:gbnf:600
Reads only; no ground truth, never the extraction database."""
import argparse
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import yaml
from sklearn.metrics import cohen_kappa_score

sys.path.insert(0, ".")
from src.algorithms.llm.backends import InvalidOutput, make_backend
from src.algorithms.llm.data import load_shared

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8081")
ap.add_argument("--backend", default="llama-server")
ap.add_argument("--model", default="qwen3.5-9b")
ap.add_argument("--variants", required=True)
ap.add_argument("--conc", type=int, default=16)
ap.add_argument("--n-speed", type=int, default=400)
ap.add_argument("--n-long", type=int, default=300)
ap.add_argument("--long-over", type=int, default=600, help="edges whose longer text exceeds this many chars are used for the truncation flip test")
ap.add_argument("--tag", default="eval_prompt")
a = ap.parse_args()
base = yaml.safe_load(open("configs/llm/llm.yaml"))
edges = load_shared(0.05)
key = pd.read_csv("data/llm/pilot/pilot_key_PRIVATE.csv")
lab = pd.read_csv("data/llm/pilot/labels_kareem.csv").set_index("pilot_id").label.str.lower().str.strip()
split = pd.read_csv("data/llm/pilot/pilot_split.csv").set_index("pilot_id").split
E = edges.set_index("comment_id")
pilot = pd.DataFrame({"pid": key.pilot_id, "parent": [E.loc[c, "parent"] for c in key.comment_id], "body": [E.loc[c, "body"] for c in key.comment_id]})
pilot["label"] = pilot.pid.map(lab)
pilot["split"] = pilot.pid.map(split)
pilot = pilot.dropna(subset=["label"])
rest = edges[~edges.comment_id.isin(key.comment_id)]
speed = rest.sample(a.n_speed, random_state=7)
mx = rest[(rest.parent.str.len().clip(upper=1200) > a.long_over) | (rest.body.str.len().clip(upper=1200) > a.long_over)]
long_ = mx.sample(min(a.n_long, len(mx)), random_state=11)


def mk(prompt, constrain, clip):
    cfg = base | {"backend": a.backend, "base_url": a.url, "model": a.model, "prompt_version": prompt, "constrain": constrain,
                  "max_chars": {"parent": clip, "body": clip}, "quant_label": "Q4_K_M", "server_label": a.backend}
    return make_backend(cfg)


def run(b, df, conc):
    def one(t):
        try:
            return b.extract(*t)
        except InvalidOutput:
            return None
        except Exception as e:
            return None
    t0 = time.time()
    with ThreadPoolExecutor(conc) as ex:
        res = list(ex.map(one, zip(df.parent, df.body)))
    return res, time.time() - t0


Path("results/llm/bench").mkdir(parents=True, exist_ok=True)
out, ref_long = {}, None
for v in a.variants.split(","):
    name, prompt, constrain, clip = v.split(":")
    b = mk(prompt, constrain, int(clip))
    b.extract("warm", "up")
    r = {"variant": v}
    res, _ = run(b, pilot, 8)
    ok = [(x, l, s) for x, l, s in zip(res, pilot.label, pilot.split) if x is not None]
    pred = [x.fields["agreement"] for x, _, _ in ok]
    gold = [l for _, l, _ in ok]
    pd.DataFrame([{"pilot_id": pid, "human": g, "split": sp, **x.fields, "p_agree": (x.probs or {}).get("agree"), "p_disagree": (x.probs or {}).get("disagree")}
                  for x, g, sp, pid in zip(res, pilot.label, pilot.split, pilot.pid) if x is not None]).to_csv(f"results/llm/bench/{a.tag}_{name}_pilot.csv", index=False)
    r["pilot"] = {"n": len(ok), "invalid": len(res) - len(ok), "accuracy": round(sum(p == g for p, g in zip(pred, gold)) / len(ok), 3),
                  "kappa": round(cohen_kappa_score(gold, pred), 3), "pred_counts": dict(Counter(pred)),
                  "emotional_charge_counts": dict(Counter(x.fields["emotional_charge"] for x, _, _ in ok)),
                  "hostility_counts": dict(Counter(x.fields["hostility"] for x, _, _ in ok)),
                  "personal_attack_share": round(sum(x.fields["personal_attack"] for x, _, _ in ok) / len(ok), 3)}
    for sp in ("dev", "heldout"):
        m = [(p, g) for (x, g, s), p in zip(ok, pred) if s == sp]
        if m:
            r["pilot"][f"acc_{sp}"] = round(sum(p == g for p, g in m) / len(m), 3)
    res, wall = run(b, long_, a.conc)
    lab_now = [x.fields["agreement"] if x else None for x in res]
    if ref_long is None:
        ref_long = lab_now
    both = [(p, q) for p, q in zip(lab_now, ref_long) if p is not None and q is not None]
    r["long_edges"] = {"n": len(both), "agreement_label_same_as_first_variant": round(sum(p == q for p, q in both) / len(both), 3)}
    res, wall = run(b, speed, a.conc)
    good = [x for x in res if x is not None]
    r["speed"] = {"conc": a.conc, "edges": len(res), "edges_per_s": round(len(res) / wall, 2), "invalid": len(res) - len(good),
                  "mean_out_tokens": round(sum(x.n_tokens for x in good) / max(len(good), 1), 1),
                  "probs_present": round(sum(x.probs is not None for x in good) / max(len(good), 1), 3)}
    L = pd.DataFrame([{"comment_id": cid, **(x.fields if x else {}), **{("p_" + k): v for k, v in ((x.probs or {}).items() if x else [])}}
                      for cid, x in zip(speed.comment_id, res)])
    L.to_csv(f"results/llm/bench/{a.tag}_{name}_labels.csv", index=False)
    out[name] = r
    print(json.dumps(r), flush=True)
Path(f"results/llm/bench/{a.tag}.json").write_text(json.dumps(out, indent=1))
