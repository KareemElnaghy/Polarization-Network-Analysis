"""C spec curve scoring. usage: run_C.py 5pct|20pct [workers]. Resume-safe: one csv per spec in res/C_<size>/, skipped if present."""
import sys; sys.path.insert(0, "/home/group01/sna_final/speccurve/code")
from sc_lib import *
from multiprocessing import Pool
size = sys.argv[1]; NW = int(sys.argv[2]) if len(sys.argv) > 2 else 8
G = Path(os.path.expanduser("~/sna_final/gcn_c_v2")); OUT = RES / f"C_{size}"; OUT.mkdir(parents=True, exist_ok=True)
ch = json.load(open(G / f"out/{size}/chosen.json")); c = ch["config"]
cell = f"C_signed__h{c['hidden']}_l{c['layers']}_d{c['dropout']}_{c['weight']}" + ("_lt" if c["label_trick"] == "on" else "")
WK = weeks(); D = {}


def load(w):
    if w in D: return D[w]
    E = pd.read_parquet(G / f"cache/{size}/edges_{w}.parquet"); nd = pd.read_parquet(G / f"cache/{size}/nodes_{w}.parquet", columns=["uid"])
    R = pd.read_parquet(ROOT / f"weeks_{size}/{w}.parquet")   # raw B reply rows of the week, same order as the (deduplicated) edge cache
    assert len(R) == len(E) and np.abs((R.p_agree - R.p_disagree).to_numpy() - E.w.to_numpy()).max() == 0, ("pn join", w)
    uid = nd.uid.to_numpy(); assert (uid[E.ns.to_numpy()] == R.uid_s.to_numpy()).all() and (uid[E.nt.to_numpy()] == R.uid_t.to_numpy()).all(), ("uid join", w)
    mp = np.load(G / f"out/{size}/{ch['train_id']}/{cell}/{w}.npz")["full"].astype(float)
    D[w] = dict(ns=E.ns.to_numpy(), nt=E.nt.to_numpy(), link=E.link_id.to_numpy(), w=E.w.to_numpy(float), wn=(E.w * (1 - R.p_neutral)).to_numpy(float),
                us=R.uid_s.to_numpy(), ut=R.uid_t.to_numpy(), mp=mp, sm=sidemap(w), tk=None)
    return D[w]


def one(spec):
    f = OUT / f"{spec['id']}.csv"
    if f.exists(): return spec["id"], "skip"
    pan, pi = panel(26), pis(); rows = []
    for w in WK:
        d = load(w)
        if spec["f5"] and d["tk"] is None: d["tk"] = trim_keep(d["link"], d["ns"], d["nt"])
        for inp in ("base", "T2", "T3"):
            keep, s = select(spec, inp, d["us"], d["ut"], d["link"], d["w"], d["wn"], d["tk"], pan, d["sm"], pi)
            r = s1_score(d["ns"][keep], d["nt"][keep], s[keep], d["mp"], spec) if keep.any() else {"S1": np.nan}
            rows.append({"spec": spec["id"], "week": w, "input": inp, **r})
    pd.DataFrame(rows).to_csv(f.with_suffix(".tmp"), index=False); os.replace(f.with_suffix(".tmp"), f)
    return spec["id"], "done"


if __name__ == "__main__":
    S = specs(); print(size, cell, flush=True)
    print(one(S[0]), flush=True)   # baseline first (identity gate reads it)
    with Pool(NW) as p:
        for r in p.imap_unordered(one, S[1:]): print(r, flush=True)
