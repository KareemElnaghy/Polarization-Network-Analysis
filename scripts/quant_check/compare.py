"""Compare fp8 labels with the 16-bit reference (and optionally a second fp8 machine). Writes compare.csv, speed.csv and prints the verdict.
usage: .venv/Scripts/python.exe -I scripts/quant_check/compare.py results/quant_check/ref_fp16_3090.jsonl results/quant_check/fp8_3090.jsonl [results/quant_check/fp8_4080.jsonl]
Decision rule: PASS if, on every field, fp8-vs-16-bit agreement is within 2 points of the 16-bit noise floor or >= 95%; accuracy against the hand labels
is not more than 3 points below 16-bit; parse failures are not more than 1 point above 16-bit. BORDERLINE if exactly one field misses one of these
by under 3 points. Otherwise FAIL. Cross-machine consistency (two fp8 runs) requires >= 97% agreement on every field."""
import json, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/quant_check"
ref_p, fp8_p = sys.argv[1], sys.argv[2]
other_p = sys.argv[3] if len(sys.argv) > 3 else None
FIELDS = {"A1": ["stance", "affect"], "A2": ["stance"], "A3": ["agreement"], "B": ["agreement", "emotional_charge", "hostility", "personal_attack"]}
SPEED_16 = {"A1": 8.8, "A2": 1.83, "A3": 15.3, "B": 14.4}
items = {json.loads(l)["id"]: json.loads(l) for l in open(OUT / "eval_set.jsonl", encoding="utf-8")}


def load(p):
    rows = [json.loads(l) for l in open(ROOT / p, encoding="utf-8")]
    main = {r["id"]: r for r in rows if r["run"] == "main"}
    rep = {r["id"]: r for r in rows if r["run"] == "repeat"}
    return main, rep


def kappa(x, y):
    from collections import Counter
    n = len(x)
    if n == 0:
        return float("nan")
    po = sum(a == b for a, b in zip(x, y)) / n
    cx, cy = Counter(x), Counter(y)
    pe = sum(cx[k] * cy[k] for k in set(cx) | set(cy)) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def agree(a, b, call, field, ids=None):
    ids = [i for i in (ids or a) if i in b and a[i]["call"] == call and a[i].get(field) is not None and b[i].get(field) is not None]
    x = [str(a[i][field]) for i in ids]; y = [str(b[i][field]) for i in ids]
    return (sum(p == q for p, q in zip(x, y)) / len(ids) if ids else float("nan")), kappa(x, y), len(ids)


def parse_fail(m, call, field):
    rs = [r for r in m.values() if r["call"] == call]
    return sum(r.get(field) is None for r in rs) / max(1, len(rs))


GOLD = {("A1", "stance"): "gold_stance", ("A2", "stance"): "gold_stance", ("A1", "affect"): "gold_affect", ("A3", "agreement"): "gold_agreement"}


def acc(m, call, field):
    g = GOLD.get((call, field))
    if not g:
        return float("nan"), 0, []
    ids = [i for i, r in m.items() if r["call"] == call and r["set"] == "handtest" and items[i].get(g)]
    ok = [str(m[i].get(field)) == str(items[i][g]) for i in ids]
    return (sum(ok) / len(ids) if ids else float("nan")), len(ids), ids


ref, ref_rep = load(ref_p)
fp8, _ = load(fp8_p)
other = load(other_p)[0] if other_p else None
rows, misses = [], []
for call, fields in FIELDS.items():
    for f in fields:
        a_fp, k_fp, n = agree(ref, fp8, call, f)
        a_nf, k_nf, n_nf = agree(ref, ref_rep, call, f, ids=list(ref_rep)) if ref_rep else (float("nan"), float("nan"), 0)
        acc16, nh, hid = acc(ref, call, f)
        acc8, _, _ = acc(fp8, call, f)
        diff_items = sum(str(ref[i].get(f)) != str(fp8[i].get(f)) for i in hid if i in fp8)
        pf16, pf8 = parse_fail(ref, call, f), parse_fail(fp8, call, f)
        row = {"call": call, "field": f, "n_compared": n, "agree_fp8_vs_16": round(a_fp, 4), "kappa_fp8_vs_16": round(k_fp, 3) if f in ("stance", "agreement") else "",
               "noise_floor_16_vs_16": round(a_nf, 4), "noise_n": n_nf, "hand_n": nh, "acc_16": round(acc16, 3) if nh else "", "acc_fp8": round(acc8, 3) if nh else "",
               "acc_diff_pts": round((acc8 - acc16) * 100, 1) if nh else "", "hand_items_label_differs": diff_items if nh else "",
               "parse_fail_16": round(pf16, 4), "parse_fail_fp8": round(pf8, 4)}
        if other:
            a_x, k_x, n_x = agree(fp8, other, call, f)
            row |= {"agree_fp8_3090_vs_4080": round(a_x, 4), "n_cross": n_x}
        # decision checks
        crit = []
        gap = (a_nf - a_fp) * 100 if a_nf == a_nf else float("nan")
        if not (a_fp >= 0.95 or (gap == gap and gap <= 2)):
            crit.append(("agreement", min(95 - a_fp * 100, gap if gap == gap else 99)))
        if nh and (acc8 - acc16) * 100 < -3:
            crit.append(("accuracy", -(acc8 - acc16) * 100 - 3))
        if (pf8 - pf16) * 100 > 1:
            crit.append(("parse", (pf8 - pf16) * 100 - 1))
        row["checks_failed"] = "; ".join(f"{c} by {m:.1f} pts" for c, m in crit)
        misses += [(call, f, c, m) for c, m in crit]
        rows.append(row)
df = pd.DataFrame(rows)
if len(misses) == 0:
    verdict = "PASS"
elif len(misses) == 1 and misses[0][3] < 3:
    verdict = "BORDERLINE"
else:
    verdict = "FAIL"
cross = None
if other:
    cross = "PASS" if (df["agree_fp8_3090_vs_4080"] >= 0.97).all() else "FAIL"
df.to_csv(OUT / "compare.csv", index=False)
sp = []
for p in [ref_p, fp8_p] + ([other_p] if other_p else []):
    s = json.load(open(ROOT / (p + ".speed.json")))
    for r in s["speed"]:
        sp.append(r | {"file": Path(p).name, "peak_gpu_mib": s["peak_gpu_mib"], "production_16bit_calls_per_s_at_conc64": SPEED_16[r["call"]]})
pd.DataFrame(sp).to_csv(OUT / "speed.csv", index=False)
pd.set_option("display.width", 250)
print("MACHINE = 3090")
print(df.to_string(index=False))
print(pd.DataFrame(sp)[["file", "run", "call", "n", "calls_per_s", "concurrency", "errors", "peak_gpu_mib"]].to_string(index=False))
print(f"VERDICT fp8 vs 16-bit: {verdict}" + (f" | cross-machine: {cross}" if cross else ""))
json.dump({"verdict": verdict, "cross": cross, "misses": misses}, open(OUT / "verdict.json", "w"), indent=1)
