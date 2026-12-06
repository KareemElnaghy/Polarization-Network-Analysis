"""One-off: per-week B reply files (raw rows as rq3.run reads them) with hashed ids, plus T2 reply counts per panel level. usage: prep_weeks.py 5pct|20pct"""
import sys; sys.path.insert(0, "/home/group01/sna_final/speccurve/code")
from sc_lib import *
size = sys.argv[1]
R = pd.read_parquet(os.path.expanduser(RP[size])); R["week"] = R.week.astype(str)
print(size, "rows", len(R), "dup comment_id", int(R.comment_id.duplicated().sum()))
names = pd.unique(np.r_[R.source.to_numpy(), R.target.to_numpy()]); m = pd.Series([uid_of(x) for x in names], index=names)
R["uid_s"] = R.source.map(m).to_numpy(); R["uid_t"] = R.target.map(m).to_numpy()
out = ROOT / f"weeks_{size}"; out.mkdir(exist_ok=True)
p26, p13 = panel(26), panel(13); rows = []
for w in weeks():
    r = R[R.week == w].reset_index(drop=True)
    r[["source", "target", "link_id", "p_agree", "p_neutral", "p_disagree", "uid_s", "uid_t"]].to_parquet(out / f"{w}.parquet", index=False)
    rows.append({"week": w, "replies": len(r), "panel26": int((np.isin(r.uid_s, p26) & np.isin(r.uid_t, p26)).sum()), "panel13": int((np.isin(r.uid_s, p13) & np.isin(r.uid_t, p13)).sum())})
P = pd.DataFrame(rows); P.to_csv(ROOT / f"panel_replies_{size}.csv", index=False)
print(P[["replies", "panel26", "panel13"]].describe().loc[["min", "50%", "max"]].to_string(), "weeks <200 at 26:", int((P.panel26 < 200).sum()), "at 13:", int((P.panel13 < 200).sum()))
