"""Label mix per week of the NEW labels (read-only): shares, dont_know/neutral rate, mean confidence, unparsed. A week far from the rest is flagged.
usage: python3 qc_dist.py A|B <label sqlite> <worklist_A_*.jsonl.gz>   (stdlib only; A runs on the 4080, B in WSL)"""
import collections, gzip, json, sqlite3, sys
pipe, db, wl = sys.argv[1:4]
week = {}
with gzip.open(wl, "rt", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line); week[r["h"]] = r["week"]
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
if pipe == "A":
    rows = c.execute("SELECT call, h, fields, conf, ok FROM labels WHERE call IN ('A1','A3')")
else:
    rows = (("B", h, f, p, 1) for h, f, p in c.execute("SELECT pair_hash, fields, MAX(IFNULL(p_agree,0),IFNULL(p_neutral,0),IFNULL(p_disagree,0)) FROM extractions"))
S = collections.defaultdict(lambda: collections.defaultdict(float)); unmatched = 0
for call, h, fields, cf, ok in rows:
    w = week.get(h)
    if w is None:
        unmatched += 1; continue
    d = json.loads(fields); k = "stance" if call == "A1" else "agreement"
    s = S[(call, w)]; s["n"] += 1; s["bad"] += not ok; s[str(d.get(k))] += 1
    if call == "A1": s["affect_yes"] += d.get("affect") == "yes"
    if pipe == "B": s["conf"] += cf
    elif cf: s["conf"] += (json.loads(cf).get(k) or {}).get("p_chosen", 0)
if unmatched: print("unmatched rows", unmatched)
for call in sorted({k[0] for k in S}):
    keys = sorted({x for (cl, _), s in S.items() if cl == call for x in s if x != "n"})
    tot = {x: sum(s.get(x, 0) for (cl, _), s in S.items() if cl == call) for x in keys + ["n"]}
    print(f"{call} ALL n={int(tot['n'])} " + " ".join(f"{x}={100 * tot[x] / tot['n']:.1f}%" for x in keys))
    for (cl, w), s in sorted(S.items()):
        if cl != call or s["n"] < 300: continue
        far = [f"{x} {100 * s.get(x, 0) / s['n']:.1f}%" for x in keys if abs(s.get(x, 0) / s["n"] - tot[x] / tot["n"]) > 0.08]
        if far: print(f"  FLAG {call} week {w} n={int(s['n'])}: " + ", ".join(far))
