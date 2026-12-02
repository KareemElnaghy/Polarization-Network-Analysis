"""Quality canary during labelling: resend a FIXED subset of results/quant_check/eval_set.jsonl to a live server and compare with
(a) the hand labels (accuracy) and (b) the quant-check output of the same machine and precision (drift: a faulty or throttled card shows up here).
Request code is taken verbatim from scripts/quant_check/run_calls.py. Writes only to results/labelling_v3/qc/.
usage: .venv/Scripts/python.exe -I scripts/labelling_v3/qc_canary.py A|B --url http://127.0.0.1:PORT"""
import argparse, csv, json, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys, requests

ap = argparse.ArgumentParser(); ap.add_argument("pipe", choices=["A", "B"]); ap.add_argument("--url", required=True); a = ap.parse_args()
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.algorithms.llm.schema import PROMPTS, SCHEMA, user_message  # noqa: E402
src = (ROOT / "scripts/quant_check/run_calls.py").read_text(encoding="utf-8")
ns = {"ROOT": ROOT, "a": argparse.Namespace(url=a.url, model="qwen3.5-9b"), "json": json, "requests": requests, "PROMPTS": PROMPTS,
      "SCHEMA": SCHEMA, "user_message": user_message, "threading": __import__("threading")}
exec(src[src.index("md = (ROOT"):src.index("peak = {")], ns)
E_ = [json.loads(l) for l in open(ROOT / "results/quant_check/eval_set.jsonl", encoding="utf-8")]
ref_file = "fp8_4080.jsonl" if a.pipe == "A" else "ref_fp16_3090.jsonl"
ref = {r["id"]: r for r in map(json.loads, open(ROOT / "results/quant_check" / ref_file, encoding="utf-8")) if r.get("run") == "main"}
items = []
for call in (("A1", "A3") if a.pipe == "A" else ("B",)):
    rnd = [e for e in E_ if e["call"] == call and e["set"] == "random"][:150 if a.pipe == "A" else 200]
    items += rnd + [e for e in E_ if e["call"] == call and e["set"] == "handtest"]
if a.pipe == "B":  # hand-labelled agreement pairs sent through the B call (no quant-check reference: compared with the first canary run)
    items += [e | {"call": "B", "id": "gold-B-" + e["gid"]} for e in E_ if e["call"] == "A3" and e["set"] == "handtest"]
OUT = ROOT / "results/labelling_v3/qc"; OUT.mkdir(parents=True, exist_ok=True)


def one(it):
    try:
        return it, ns["CALLS"][it["call"]](it)
    except Exception as ex:
        return it, {"error": repr(ex)[:200]}


t0 = time.time()
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(one, items))
stamp = time.strftime("%Y%m%d_%H%M%S")
with open(OUT / f"canary_{a.pipe}_{stamp}.jsonl", "w", encoding="utf-8") as f:
    for it, r in res:
        f.write(json.dumps({"id": it["id"], "call": it["call"], **r}) + "\n")
base_files = sorted(OUT.glob(f"canary_{a.pipe}_*.jsonl"))
base = {r["id"]: r for r in map(json.loads, open(base_files[0], encoding="utf-8"))}
FIELDS = {"A1": ("stance", "affect"), "A3": ("agreement",), "B": ("agreement", "emotional_charge", "hostility", "personal_attack")}
rows = []
for call in sorted({it["call"] for it, _ in res}):
    for f in FIELDS[call]:
        sub = [(it, r) for it, r in res if it["call"] == call]
        def rate(pairs):
            pairs = list(pairs)
            return (round(100 * sum(x == y for x, y in pairs) / len(pairs), 1), len(pairs)) if pairs else ("", 0)
        gm = {"yes": "agree", "no": "disagree", "dont_know": "neutral"} if call == "B" else {}  # B uses agree/neutral/disagree
        acc, n_gold = rate((r.get(f), gm.get(it[f"gold_{f}"], it[f"gold_{f}"])) for it, r in sub if it.get(f"gold_{f}"))
        vref, n_ref = rate((r.get(f), ref[it["id"]].get(f)) for it, r in sub if it["id"] in ref)
        vbase, _ = rate((r.get(f), base[it["id"]].get(f)) for it, r in sub if it["id"] in base)
        err = sum("error" in r or r.get(f) is None for _, r in sub)
        rows.append({"time": time.strftime("%F %T"), "pipeline": a.pipe, "call": call, "field": f, "n": len(sub), "errors_or_unparsed": err,
                     "hand_acc_pct": acc, "n_hand": n_gold, "same_as_quantcheck_pct": vref, "n_ref": n_ref, "same_as_first_canary_pct": vbase})
H = OUT / "canary_history.csv"; new = not H.exists()
with open(H, "a", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); new and w.writeheader(); w.writerows(rows)
for r in rows:
    print(f"{r['pipeline']} {r['call']:3} {r['field']:17} hand {r['hand_acc_pct']}% (n={r['n_hand']})  vs quant-check {r['same_as_quantcheck_pct']}% (n={r['n_ref']})  vs first {r['same_as_first_canary_pct']}%  bad {r['errors_or_unparsed']}")
print(f"{len(items)} calls in {time.time() - t0:.0f}s")
