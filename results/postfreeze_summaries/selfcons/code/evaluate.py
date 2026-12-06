"""Evaluation per RULES.md. usage: D:/analysis_v3/.venv/Scripts/python.exe -I evaluate.py  (reads raw/rows_A.sqlite, raw/rows_B.sqlite, raw/sample.jsonl; writes ../summary.*)"""
import itertools, json, sqlite3
from collections import Counter
from pathlib import Path
import numpy as np

R = Path("D:/SNA_final/selfcons"); RAW = R / "raw"
S = [json.loads(l) for l in open(RAW / "sample.jsonl", encoding="utf-8")]
N = len(S)


def load(name):
    d = sqlite3.connect(f"file:{(RAW / name).as_posix()}?mode=ro", uri=True)
    out = {}
    for pid, arm, rep, call, f, ok, raw in d.execute("SELECT pid, arm, rep, call, fields, ok, raw FROM rows"):
        out[(pid, arm, rep, call)] = (json.loads(f), ok, raw)
    return out


RA, RB = load("rows_A.sqlite"), load("rows_B.sqlite")
SIDES = ("democratic", "republican")
ST = {  # stored labels per field
    "A_stance_final": lambda s: s["stored"]["A2"] if s["stored"]["A2"] else s["stored"]["A1"]["stance"],
    "A1_stance": lambda s: s["stored"]["A1"]["stance"],
    "A2_stance": lambda s: s["stored"]["A2"],
    "A_affect": lambda s: s["stored"]["A1"]["affect"],
    "A3_agreement": lambda s: s["stored"]["A3"],
    "B_agreement": lambda s: s["stored_B"]["agreement"],
    "B_emotional_charge": lambda s: s["stored_B"]["emotional_charge"],
    "B_hostility": lambda s: s["stored_B"]["hostility"],
    "B_personal_attack": lambda s: str(s["stored_B"]["personal_attack"]),
}


def g(R_, pid, arm, rep, call, key):
    r = R_.get((pid, arm, rep, call))
    if not r or not r[1]:
        return None
    v = r[0].get(key)
    return str(v) if v is not None else None


def rep_label(field, pid, arm, rep):
    if field == "A_stance_final":
        a1 = g(RA, pid, arm, rep, "A1", "stance")
        if a1 in SIDES:
            return g(RA, pid, arm, rep, "A2", "stance") or None
        return a1
    if field == "A1_stance": return g(RA, pid, arm, rep, "A1", "stance")
    if field == "A2_stance": return g(RA, pid, arm, rep, "A2", "stance")
    if field == "A_affect": return g(RA, pid, arm, rep, "A1", "affect")
    if field == "A3_agreement": return g(RA, pid, arm, rep, "A3", "agreement")
    k = field[2:]
    return g(RB, pid, arm, rep, "B", k)


def fleiss(M):
    M = np.asarray(M); n, r = M.shape
    cats = sorted(set(M.ravel()))
    if len(cats) < 2: return float("nan")
    cnt = np.stack([(M == c).sum(1) for c in cats], 1)
    Pi = ((cnt ** 2).sum(1) - r) / (r * (r - 1)); Pbar = Pi.mean()
    pj = cnt.sum(0) / (n * r); Pe = (pj ** 2).sum()
    return float("nan") if Pe == 1 else (Pbar - Pe) / (1 - Pe)


def cohen(x, y):
    x, y = np.asarray(x), np.asarray(y)
    if len(x) == 0: return float("nan")
    po = (x == y).mean(); cats = set(x) | set(y)
    pe = sum((x == c).mean() * (y == c).mean() for c in cats)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def boot(fn, n, B=1000, seed=1):
    rng = np.random.default_rng(seed); v = []
    for _ in range(B):
        v.append(fn(rng.integers(0, n, n)))
    v = np.array(v, float)
    return (float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))) if np.isfinite(v).any() else (float("nan"), float("nan"))


def fmt(x, d=3):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


res, lines = {}, []
mf = lambda ci: f"[{fmt(ci[0])},{fmt(ci[1])}]"
for arm, reps in (("P", [1, 2, 3]), ("S", [1, 2, 3]), ("Q", [1])):
    for field, stf in ST.items():
        stored = [stf(s) for s in S]
        rows = {pid: [rep_label(field, pid, arm, r) for r in reps] for pid in range(N)}
        # pairs with stored label and all repeat labels present (A2: also requires all reps to have a side A1; others always present)
        ok = [p for p in range(N) if stored[p] is not None and all(x is not None for x in rows[p])]
        d = {"n_pairs_total": N, "n_used": len(ok), "n_missing": N - len(ok)}
        if field == "A2_stance":
            d["note"] = "pairs with an A2 label in stored and in every repeat"
        if not ok:
            res[(arm, field)] = d; continue
        M = np.array([rows[p] for p in ok]); st = np.array([stored[p] for p in ok]); n = len(ok)
        d["stored_dist"] = dict(Counter(st))
        d["rep_vs_stored_agree"] = [float((M[:, i] == st).mean()) for i in range(len(reps))]
        d["rep_vs_stored_kappa"] = [cohen(M[:, i], st) for i in range(len(reps))]
        if len(reps) > 1:
            d["all_identical"] = float((M == M[:, :1]).all(1).mean())
            d["all_identical_ci"] = boot(lambda ix: (M[ix] == M[ix][:, :1]).all(1).mean(), n)
            d["pairwise_agree"] = float(np.mean([(M[:, i] == M[:, j]).mean() for i, j in itertools.combinations(range(len(reps)), 2)]))
            d["pairwise_cohen"] = float(np.nanmean([cohen(M[:, i], M[:, j]) for i, j in itertools.combinations(range(len(reps)), 2)]))
            d["fleiss"] = fleiss(M); d["fleiss_ci"] = boot(lambda ix: fleiss(M[ix]), n)
            d["fleiss_4raters_incl_stored"] = fleiss(np.column_stack([M, st]))
            maj, nomaj = [], 0
            for row in M:
                c, k = Counter(row).most_common(1)[0]
                maj.append(c if k >= 2 else None); nomaj += k < 2
            maj = np.array([m if m is not None else "<none>" for m in maj])
            d["majority_none"] = int(nomaj); d["majority_vs_stored_agree"] = float((maj == st).mean())
            hm = maj != "<none>"; d["majority_vs_stored_kappa"] = cohen(maj[hm], st[hm])
        pc = {}
        for c in sorted(set(st)):
            ix = st == c
            pc[c] = {"n": int(ix.sum()), "rep_equals_stored": float((M[ix] == c).mean()),
                     **({"all_reps_identical": float((M[ix] == M[ix][:, :1]).all(1).mean())} if len(reps) > 1 else {})}
        d["per_class"] = pc
        res[(arm, field)] = d

# invalid counts
inv = {}
for name, RR in (("A", RA), ("B", RB)):
    for (pid, arm, rep, call), (f, okf, raw) in RR.items():
        if not okf:
            k = (name, arm, call, "too_long" if raw == "too_long" else "invalid"); inv[k] = inv.get(k, 0) + 1
calls_n = Counter()
for name, RR in (("A", RA), ("B", RB)):
    for (pid, arm, rep, call) in RR: calls_n[(name, arm, call)] += 1

# A3 vs B
MAP = {"yes": "agree", "no": "disagree", "dont_know": "neutral"}
ab = {}
for arm, reps in (("P", [1, 2, 3]), ("S", [1, 2, 3]), ("Q", [1])):
    sa = [MAP[s["stored"]["A3"]] for s in S]; sb = [s["stored_B"]["agreement"] for s in S]
    o = {"stored_match": float(np.mean([x == y for x, y in zip(sa, sb)])), "stored_kappa": cohen(sa, sb)}
    status = [[x == y for x, y in zip(sa, sb)]]
    flips_to_match, lose_match, rr = [], [], []
    for r in reps:
        ra = [g(RA, p, arm, r, "A3", "agreement") for p in range(N)]; rb = [g(RB, p, arm, r, "B", "agreement") for p in range(N)]
        okp = [p for p in range(N) if ra[p] and rb[p]]
        ma = np.array([MAP[ra[p]] for p in okp]); mb = np.array([rb[p] for p in okp])
        sm = np.array([status[0][p] for p in okp]); rm = ma == mb
        rr.append({"rep": r, "n": len(okp), "match": float(rm.mean()), "kappa": cohen(ma, mb)})
        flips_to_match.append(float(rm[~sm].mean())); lose_match.append(float((~rm[sm]).mean()))
        status.append([None if not (ra[p] and rb[p]) else MAP[ra[p]] == rb[p] for p in range(N)])
    o["reps"] = rr; o["mismatch_to_match_share"] = flips_to_match; o["match_to_mismatch_share"] = lose_match
    full = [p for p in range(N) if all(st_[p] is not None for st_ in status)]
    o["status_not_constant_share"] = float(np.mean([len({st_[p] for st_ in status}) > 1 for p in full])); o["n_status"] = len(full)
    ab[arm] = o

# write
out = {"fields": {f"{a}|{f}": d for (a, f), d in res.items()}, "A3_vs_B": ab, "invalid": {"|".join(k): v for k, v in inv.items()},
       "calls": {"|".join(k): v for k, v in calls_n.items()}}
(R / "summary.json").write_text(json.dumps(out, indent=1, default=lambda o: None if o != o else str(o)), encoding="utf-8")
L = ["# Self-consistency summary (post-freeze, exploratory; 2,000-pair sample, see RULES.md)", ""]
for arm, title in (("P", "Arm P: production settings (T=0, seed 0), 3 repeats, shuffled order/concurrency"), ("S", "Arm S: temperature 0.7, seeds 101-103"),
                   ("Q", "Arm Q: paraphrased prompts, T=0, 1 repeat")):
    L += [f"## {title}", ""]
    if arm != "Q":
        L += ["| field | n used | all 3 reps identical [CI] | mean pairwise agree | Fleiss kappa [CI] | majority=stored | no majority | reps vs stored agree (r1/r2/r3) | kappa vs stored (r1/r2/r3) |", "|---|---|---|---|---|---|---|---|---|"]
        for f in ST:
            d = res.get((arm, f), {})
            if "all_identical" not in d: L.append(f"| {f} | {d.get('n_used', 0)} | n/a |||||||"); continue
            L.append(f"| {f} | {d['n_used']} | {fmt(d['all_identical'])} {mf(d['all_identical_ci'])} | {fmt(d['pairwise_agree'])} | {fmt(d['fleiss'])} {mf(d['fleiss_ci'])} | {fmt(d['majority_vs_stored_agree'])} | {d['majority_none']} | "
                     + "/".join(fmt(x) for x in d["rep_vs_stored_agree"]) + " | " + "/".join(fmt(x) for x in d["rep_vs_stored_kappa"]) + " |")
    else:
        L += ["| field | n used | Q vs stored agree | kappa |", "|---|---|---|---|"]
        for f in ST:
            d = res.get((arm, f), {})
            if d.get("n_used"): L.append(f"| {f} | {d['n_used']} | {fmt(d['rep_vs_stored_agree'][0])} | {fmt(d['rep_vs_stored_kappa'][0])} |")
    L += ["", "Per class (stored label): share of repeat labels equal to the stored label, and share of pairs whose 3 repeats are all identical", ""]
    for f in ST:
        d = res.get((arm, f), {})
        if d.get("per_class"):
            L.append(f"- {f}: " + "; ".join(f"{c} (n={v['n']}) {fmt(v['rep_equals_stored'])}" + (f"/{fmt(v['all_reps_identical'])}" if 'all_reps_identical' in v else "") for c, v in d["per_class"].items()))
    L.append("")
L += ["## A3 vs B (A3 yes/no/dont_know mapped to agree/disagree/neutral)", ""]
for arm, o in ab.items():
    L.append(f"- Arm {arm}: stored match {fmt(o['stored_match'])}, kappa {fmt(o['stored_kappa'])}; repeats (match/kappa): " + ", ".join(f"r{x['rep']} {fmt(x['match'])}/{fmt(x['kappa'])} (n={x['n']})" for x in o["reps"])
             + f"; of stored mismatches, share that match in the repeat: " + "/".join(fmt(x) for x in o["mismatch_to_match_share"]) + "; of stored matches, share that no longer match: " + "/".join(fmt(x) for x in o["match_to_mismatch_share"])
             + f"; match status not constant across stored+repeats: {fmt(o['status_not_constant_share'])} (n={o['n_status']})")
L += ["", "## Invalid / too_long outputs and call counts", ""] + [f"- {k}: {v}" for k, v in sorted(out["invalid"].items())] + ["", "calls stored: " + "; ".join(f"{k} {v}" for k, v in sorted(out["calls"].items()))]
(R / "summary.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
