"""Identity gates. usage: gate.py C_5pct|C_20pct|B_5pct|B_20pct"""
import sys; sys.path.insert(0, "/home/group01/sna_final/speccurve/code")
from sc_lib import *
import glob
from rq3 import stats as S
name = sys.argv[1]; kind, size = name.split("_"); T = targets().set_index("week"); WK = list(T.index); b0 = specs()[0]["id"]
if kind == "C":
    a = pd.read_csv(RES / f"C_{size}/{b0}.csv", dtype={"week": str}); a = {i: a[a.input == i].set_index("week").S1.reindex(WK) for i in ("base",)}["base"]
    b = pd.read_csv(os.path.expanduser(f"~/sna_final/gcn_c_v2/out/{size}/weekly_scores_{size}.csv"), dtype={"week": str}); b = b[b.variant == "signed"].set_index("week").S1.reindex(WK)
else:
    a = pd.Series({w: json.load(open(RES / f"B_{size}/{b0}/base/{w}.json"))["P_B"] for w in WK if (RES / f"B_{size}/{b0}/base/{w}.json").exists()}).reindex(WK)
    rq = "5" if size == "5pct" else "20"
    b = pd.Series({w: pd.read_parquet(os.path.expanduser(f"~/analysis_v3/rq3_{rq}pct/weekly/week={w}/point__llm_cont.parquet")).P_B.iloc[0] for w in WK})
print(name, "weeks", int(a.notna().sum()), "max abs diff", float((a - b).abs().max()))
for t in ("T0", "T1"):
    print(t, "rho spec", round(S.rho(a.to_numpy(), T[t].to_numpy()), 4), "rho existing", round(S.rho(b.to_numpy(), T[t].to_numpy()), 4))
