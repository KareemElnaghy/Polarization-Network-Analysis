"""GCN A3-arm split-half prep. POST-FREEZE, EXPLORATORY. usage (4080): ~/sna_final/venv/bin/python a3arm_halves_prep.py
For each existing half cache ~/sna_final/gcn_c_v2/cache/20pct_s<seed>h<half>/ (same replies as the plain 20% reliability run) the edge weight w is replaced by the A3 weight
w=(p_yes-p_no)(1-p_dk) (as a3arm_prep.py); nodes copied unchanged (side map is refit per half downstream). Half edge rows = replies.parquet rows of the week whose link_id is in the half's edge file,
in order; alignment ASSERTED (link_id row by row, w == p_agree-p_disagree). Writes ONLY ~/sna_final/gcn_c_v2/a3arm/cache/20pct_s<seed>h<half>/ ; resume-safe."""
import json, os, shutil, time
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(os.path.expanduser("~/sna_final/gcn_c_v2"))
R = pd.read_parquet(os.path.expanduser("~/analysis_v3/rq3_20pct/edges/replies.parquet")); R["week"] = R.week.astype(str); R = R.drop_duplicates("comment_id")
a = pd.read_csv(ROOT / "a3arm/inputs/a3_probs_v2.csv.gz").drop_duplicates("h")
for seed in range(5):
    for half in (0, 1):
        s = f"20pct_s{seed}h{half}"; SRC = ROOT / "cache" / s; DST = ROOT / "a3arm/cache" / s; DST.mkdir(parents=True, exist_ok=True)
        for dn in sorted(SRC.glob("*.done")):
            w = dn.stem
            if (DST / f"{w}.done").exists(): continue
            E = pd.read_parquet(SRC / f"edges_{w}.parquet"); rw = R[R.week == w]
            r = rw[rw.link_id.isin(set(E.link_id))].reset_index(drop=True)
            assert len(E) == len(r) and (E.link_id.to_numpy() == r.link_id.to_numpy()).all(), f"{s} {w}: row alignment failed"
            assert np.allclose(E.w.to_numpy(), (r.p_agree - r.p_disagree).to_numpy(), atol=1e-6), f"{s} {w}: B weights differ"
            m = r[["h"]].merge(a[["h", "p_yes", "p_no", "p_dk"]], on="h", how="left"); t = m.p_yes + m.p_no + m.p_dk; has = (m.p_yes.notna() & (t > 0)).to_numpy()
            E3 = E.assign(w=(((m.p_yes / t) - (m.p_no / t)) * (1 - m.p_dk / t)).to_numpy())[has].reset_index(drop=True)
            shutil.copy(SRC / f"nodes_{w}.parquet", DST / f"nodes_{w}.parquet"); E3.to_parquet(DST / f"edges_{w}.parquet")
            (DST / f"{w}.done").write_text(json.dumps({"week": w, "replies_B": int(len(E)), "replies_with_A3": int(has.sum()), "a3_coverage": float(has.mean()), "prepared": time.strftime("%F %T")}))
        print(s, len(list(DST.glob("*.done"))), flush=True)
