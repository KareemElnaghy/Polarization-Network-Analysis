"""Read-only check of the v4 workers on one week (no files written): builds the compact table in memory, runs
S1/S3/S4/S5/S2 on it and compares with results/gt2_v3 and results/gt2_v3_thread.

    .venv/Scripts/python.exe -I scripts/gt2_v4/dryrun.py [week]
"""
import os
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import time  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import v4lib as L  # noqa: E402

ROOT = L.ROOT


def main():
    L.belownormal()
    week = sys.argv[1] if len(sys.argv) > 1 else "2016-03-07"
    words = pd.read_csv(ROOT / "data/external/simchon_osf/final_dict.csv", dtype=str)["word"].dropna().str.strip().tolist()
    top = pd.read_csv(ROOT / "results/gt2_v3_thread/check_b_word_drivers.csv").sort_values("contribution", ascending=False)["word"].head(10).tolist()
    job = {"week": week, "cdir": "unused", "dict_words": words, "top_words": top, "unm": L.G.unmatchable(words),
           "labels_path": str(ROOT / "data/processed/labels/venue=shared/set=main.parquet"),
           "heavy_path": str(ROOT / "data/processed/labels/heavy_posters.parquet"),
           "edge_path": str(ROOT / f"data/processed/edges_clean/week={week}/part.parquet"),
           "s20_edge_path": str(ROOT / f"data/processed/edges_sampled/rate=0.2/week={week}/part.parquet"),
           "shard_root": str(ROOT / "runs/gt2_v3/shards"), "dry": True}
    t = time.time()
    b = L.build_week(job)
    df, meta = b["df"], b["meta"]
    print(f"build {time.time() - t:.1f}s rows={len(df)} s20={meta['s20_rows']} top={top} unm={job['unm']}")
    print("meta all:", meta["all"])
    v3 = pd.read_csv(ROOT / "results/gt2_v3/weekly.csv").set_index("week_start").loc[week]
    v3s = pd.read_csv(ROOT / "results/gt2_v3/s20/weekly.csv").set_index("week_start").loc[week]
    v3p = pd.read_csv(ROOT / "results/gt2_v3/permutations.csv")
    v3p = v3p[v3p.week_start == week].sort_values("perm")
    th = pd.read_csv(ROOT / "results/gt2_v3_thread/weekly.csv").set_index("week_start").loc[week]
    print("counts v4", [meta[f"n_{k}"] for k in L.TYPES], "v3", [v3[f"n_{k}"] for k in L.TYPES])
    for tag, frame, ref in (("full", df, v3), ("s20", df[b["in20"]].reset_index(drop=True), v3s)):
        t = time.time()
        r = L.s1_week({"week": week, "tag": tag, "dry": True, "df": frame, "out": "x"})
        print(f"S1 {tag} {time.time() - t:.1f}s")
        for m in L.MEASURES:
            x = r["measures"][m]
            line = f"  {m}: gap {x['gap']:.6g} v3 {ref[f'{m}_gap']:.6g} | excess {x['gap_excess']:.6g} v3 {ref[f'{m}_excess']:.6g}" \
                   f" | halves {x['half_L']:.4g} {x['half_R']:.4g} abs {x['abs_gap']:.4g} z_abs {x['abs_gap_z']}"
            if tag == "full":
                line += f" | max|perm diff| {np.nanmax(np.abs(np.array(x['gap_perms'], float) - v3p[f'gap_{m}'].to_numpy())):.3g}"
                line += f" | boot {x['gap_boot_lo']:.4g},{x['gap_boot_hi']:.4g} v3 {ref[f'{m}_boot_lo']:.4g},{ref[f'{m}_boot_hi']:.4g}"
            print(line)
    t = time.time()
    r3 = L.s3_week({"week": week, "dry": True, "df": df, "out": "x"})
    print(f"S3 {time.time() - t:.1f}s; v3_thread vote gap {th['vote_gap']:.6g} excess {th['vote_excess']:.6g}")
    for k, x in r3["variants"].items():
        print(f"  {k}: gap {x['gap']} excess {x['gap_excess']} z {x['gap_z']} n {x['n_valid']}")
    t = time.time()
    r4 = L.s4_week({"week": week, "dry": True, "df": df, "out": "x"})
    print(f"S4 {time.time() - t:.1f}s")
    for k, x in r4["weights"].items():
        m = k.split("_")[0]
        print(f"  {k}: gap {x['gap']:.6g} (v3_thread {th[f'{m}_gap']:.6g}) top1 {x['share_top1']} top10 {x['share_top10']}")
    t = time.time()
    r5 = L.s5_week({"week": week, "dry": True, "df": df, "out": "x"})
    print(f"S5 {time.time() - t:.1f}s unm replies {r5['n_replies_with_unmatchable_entry']}")
    for k, x in r5["variants"].items():
        print(f"  {k}: gap {x['gap']:.6g} excess {x['gap_excess']:.6g}")
    t = time.time()
    r2 = L.s2_measure({"measure": "vote", "dry": True, "df": df, "out": "x", "n_perm": 20, "n_boot": 20})
    print(f"S2 (vote, 20 perms) {time.time() - t:.1f}s")
    for row in r2["rows"][:2]:
        print("  ", {k: row[k] for k in ("period", "min_replies", "weighting", "left_users", "right_users", "avg", "avg_z",
                                        "n_users_L", "n_users_R", "main_gap_period")})


if __name__ == "__main__":
    main()
