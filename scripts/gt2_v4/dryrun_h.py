"""Read-only check of the S7c / S2 additions on one week (nothing written)."""
import os
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import time  # noqa: E402

import pandas as pd  # noqa: E402

import hlib as H  # noqa: E402
import v4lib as L  # noqa: E402

ROOT = L.ROOT


def main():
    L.belownormal()
    week = "2016-03-07"
    words = pd.read_csv(ROOT / "data/external/simchon_osf/final_dict.csv", dtype=str)["word"].dropna().str.strip().tolist()
    job = {"week": week, "cdir": "unused", "dict_words": words, "top_words": [], "unm": L.G.unmatchable(words),
           "labels_path": str(ROOT / "data/processed/labels/venue=shared/set=main.parquet"),
           "heavy_path": str(ROOT / "data/processed/labels/heavy_posters.parquet"),
           "edge_path": str(ROOT / f"data/processed/edges_clean/week={week}/part.parquet"),
           "s20_edge_path": str(ROOT / f"data/processed/edges_sampled/rate=0.2/week={week}/part.parquet"),
           "shard_root": str(ROOT / "runs/gt2_v3/shards"), "dry": True}
    df = L.build_week(job)["df"]
    cuts = [float(x) for x in df["thread_n_all"].quantile([1 / 3, 2 / 3])]
    t = time.time()
    r = H.h_week({"week": week, "dry": True, "df": df, "out": "x", "cuts": cuts})
    print(f"h_week {time.time() - t:.1f}s")
    for k in ("gap_dict", "gap_thread_dict", "H1_between_dict", "H1_share_within_dict", "H1_share_within_dict_sub0",
              "H2_LmR_dict_main", "H2_LmR_dict_parent", "H3_tercile_diff", "H3_gap_vote_t1", "H3_gap_vote_t3"):
        print(" ", k, r["derived"].get(k))
    t = time.time()
    rp = H.h_pooled({"measure": "vote", "weeks": [week], "dry": True, "df": df, "out": "x", "cuts": cuts,
                     "labels_path": job["labels_path"], "n_perm": 20, "n_boot": 20})
    print(f"h_pooled vote (20/20) {time.time() - t:.1f}s r2 {rp['r2']}")
    print("  pooled gap_vote", rp["derived"]["gap_vote"], "week gap", r["derived"]["gap_vote"]["value"])
    t = time.time()
    r2 = L.s2_measure({"measure": "dict", "dry": True, "df": df, "out": "x", "n_perm": 20, "n_boot": 20})
    print(f"S2 dict {time.time() - t:.1f}s", {k: r2["rows"][0][k] for k in ("left_minus_right", "left_minus_right_z", "avg")})
    r1 = L.s1_week({"week": week, "tag": "odd", "dry": True, "df": df.iloc[::2].reset_index(drop=True), "out": "x"})
    print("S1 half ok", r1["measures"]["dict"]["gap_excess"])


if __name__ == "__main__":
    main()
