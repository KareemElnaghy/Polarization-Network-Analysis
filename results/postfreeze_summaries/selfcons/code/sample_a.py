"""Step 1 (4080, ~/selfcons): walk a seeded permutation of the 20% edge items; keep those with ok A1+A3 (and ok A2 when A1 stance is a side).
Writes cand_a.jsonl (first 4000 valid) with the stored A labels. Standard library only."""
import gzip, json, random, sqlite3
W = "/home/group01/labelling_v3/data/worklist_A_20pct.jsonl.gz"
items = [it for it in map(json.loads, gzip.open(W, "rt", encoding="utf-8")) if it["role"] == "edge"]
print("edge items", len(items), flush=True)
random.Random(20261206).shuffle(items)
db = sqlite3.connect("file:/home/group01/labelling_v3/data/pipelineA_fp8.sqlite?mode=ro", uri=True)
def get(c, h):
    r = db.execute("SELECT fields, raw, ok FROM labels WHERE call=? AND h=?", (c, h)).fetchone()
    return r
out, seen, bad = [], set(), 0
for it in items:
    if it["comment_id"] in seen: continue
    a1, a3 = get("A1", it["h"]), get("A3", it["h"])
    if not (a1 and a1[2] and a3 and a3[2]): bad += 1; continue
    f1 = json.loads(a1[0]); a2 = None
    if f1["stance"] in ("democratic", "republican"):
        a2 = get("A2", it["h"])
        if not (a2 and a2[2]): bad += 1; continue
        a2 = json.loads(a2[0])["stance"]
    seen.add(it["comment_id"])
    out.append({**it, "stored": {"A1": f1, "A2": a2, "A3": json.loads(a3[0])["agreement"]}})
    if len(out) >= 4000: break
print("valid", len(out), "skipped", bad)
with open("/home/group01/selfcons/cand_a.jsonl", "w", encoding="utf-8", newline="\n") as f:
    for o in out: f.write(json.dumps(o) + "\n")
