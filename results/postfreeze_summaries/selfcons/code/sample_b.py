"""Step 2 (WSL, repo root): attach B pair and stored B label to the A candidates (same comment_id), keep the first 2000 with an ok stored B label.
usage: cd repo && ~/pna-env/bin/python /mnt/d/SNA_final/selfcons/code/sample_b.py"""
import json, os, sqlite3, sys, shutil
from pathlib import Path
ROOT = Path("/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis"); sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from src.algorithms.llm.backends import load_config
from src.algorithms.llm.data import load_shared
from src.algorithms.llm.schema import pair_hash
D = Path("/mnt/d/SNA_final/selfcons/raw")
cfg = load_config("configs/llm/llm.yaml", "vllm")
cand = [json.loads(l) for l in open(D / "cand_a.jsonl", encoding="utf-8")]
ids = {c["comment_id"] for c in cand}
e = load_shared(0.2); print("shared rows", len(e), flush=True)
e = e[e.comment_id.isin(ids)].drop_duplicates("comment_id")
e["h"] = [pair_hash(p, b, cfg["max_chars"]) for p, b in zip(e.parent, e.body)]
byid = {r.comment_id: r for r in e.itertuples()}
print("candidates with a B pair", len(byid), flush=True)
key = ("qwen3.5-9b@vllm", "bf16", "v2", 0.0, 0)
q = "SELECT pair_hash, fields, p_agree, p_neutral, p_disagree FROM extractions WHERE pair_hash IN ({}) AND model=? AND quant=? AND prompt_version=? AND temperature=? AND seed=?"
lab = {}
tmp = Path("/tmp/selfcons_b"); tmp.mkdir(exist_ok=True)
new = tmp / "new20.sqlite"
for ext in ("", "-wal", "-shm"):
    s = ROOT / f"data/llm_v3/pipelineB_v2_20pct.sqlite{ext}"
    if s.exists(): shutil.copy(s, str(new) + ext)
for path, uri in ((str(new), False), (os.path.expanduser("~/pna/data/llm/extractions.sqlite"), True)):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True) if uri else sqlite3.connect(path)
    hs = [r.h for r in byid.values()]
    for i in range(0, len(hs), 500):
        ch = hs[i:i + 500]
        for h, f, pa, pn, pd_ in db.execute(q.format(",".join("?" * len(ch))), ch + list(key)):
            lab.setdefault(h, {"fields": json.loads(f), "p": [pa, pn, pd_], "src": Path(path).name})
print("stored B labels found", len(lab), flush=True)
out, nolab, long_ = [], 0, 0
for c in cand:
    r = byid.get(c["comment_id"])
    if r is None: continue
    if r.h not in lab: nolab += 1; continue
    out.append({**c, "b_parent": r.parent, "b_body": r.body, "b_h": r.h, "stored_B": lab[r.h]["fields"], "stored_B_p": lab[r.h]["p"], "stored_B_src": lab[r.h]["src"]})
    if len(out) >= 2000: break
print("sample", len(out), "no B label", nolab)
with open(D / "sample.jsonl", "w", encoding="utf-8", newline="\n") as f:
    for i, o in enumerate(out): f.write(json.dumps({"pid": i, **o}) + "\n")
