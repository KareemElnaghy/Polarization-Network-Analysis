"""GCN 'C A3 signs' arm, prep. POST-FREEZE, EXPLORATORY. usage (4080): ~/sna_final/venv/bin/python a3arm_prep.py 20pct|5pct [week ...]
Rebuilds each week's edge table of the existing cache (~/sna_final/gcn_c_v2/cache/<size>/) with the edge weight w taken from A3 instead of B:
  w = (p_yes - p_no)(1 - p_dk)   (stored A3 logprobs, D:/SNA_final/a3signs/RULES.md addendum), joined to the B reply by the pair hash h;
  replies with no A3 row are dropped (coverage printed). Everything else (nodes, labels, features, ns/nt, aff/agr/ps_a/pt_a) is copied unchanged.
Row alignment: the cache edge file is row-aligned with replies.parquet (drop_duplicates comment_id, filtered to the week); this is ASSERTED (link_id equal row by row and
w == p_agree - p_disagree of B within 1e-6) before anything is written. Writes ONLY to ~/sna_final/gcn_c_v2/a3arm/cache/<size>/ ; existing files untouched; resume-safe (.done)."""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np, pandas as pd
size = sys.argv[1]; only = sys.argv[2:]
SRC = Path(os.path.expanduser("~/sna_final/gcn_c_v2/cache")) / size
DST = Path(os.path.expanduser("~/sna_final/gcn_c_v2/a3arm/cache")) / size; DST.mkdir(parents=True, exist_ok=True)
REP = {"20pct": "~/analysis_v3/rq3_20pct/edges/replies.parquet", "5pct": "~/analysis_v3/rq3_5pct/edges/replies.parquet"}[size]
A3 = Path(os.path.expanduser("~/sna_final/gcn_c_v2/a3arm/inputs")) / ("a3_probs_v2.csv.gz" if size == "20pct" else "a3_probs.csv.gz")
R = pd.read_parquet(os.path.expanduser(REP)); R["week"] = R.week.astype(str); R = R.drop_duplicates("comment_id")
a = pd.read_csv(A3).drop_duplicates("h")
weeks = only or sorted(p.stem for p in SRC.glob("*.done"))
for w in weeks:
    if (DST / f"{w}.done").exists(): continue
    E = pd.read_parquet(SRC / f"edges_{w}.parquet"); r = R[R.week == w].reset_index(drop=True)
    assert len(E) == len(r) and (E.link_id.to_numpy() == r.link_id.to_numpy()).all(), f"{w}: row alignment failed"
    assert np.allclose(E.w.to_numpy(), (r.p_agree - r.p_disagree).to_numpy(), atol=1e-6), f"{w}: B weights differ"
    m = r[["h"]].merge(a[["h", "p_yes", "p_no", "p_dk"]], on="h", how="left"); s = (m.p_yes + m.p_no + m.p_dk); has = (m.p_yes.notna() & (s > 0)).to_numpy()
    # stored first-token probabilities renormalised to sum to 1 (a3signs RULES addendum)
    py, pn, pd_ = (m.p_yes / s), (m.p_no / s), (m.p_dk / s)
    E3 = E.assign(w=((py - pn) * (1 - pd_)).to_numpy())[has].reset_index(drop=True)
    shutil.copy(SRC / f"nodes_{w}.parquet", DST / f"nodes_{w}.parquet")
    E3.to_parquet(DST / f"edges_{w}.parquet")
    rec = {"week": w, "replies_B": int(len(E)), "replies_with_A3": int(has.sum()), "a3_coverage": float(has.mean()), "prepared": time.strftime("%F %T")}
    (DST / f"{w}.done").write_text(json.dumps(rec)); print(rec, flush=True)
