"""Pre-specified sensitivity row (RULES.md, 4 Dec): 5%-chosen config (C_signed h16 l2 d0.3 soft lt) on 20%, 5 folds x 5 seeds. Run 7 Dec."""
import os, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
sys.path.insert(0, os.path.expanduser("~/sna_final/gcn_c_v2/code"))
import gcn_train as G
if __name__ == "__main__":
    cfg = G.config("20pct"); tr = cfg["train"]; c = ("C_signed", 16, 2, 0.3, "soft", "on")
    d = G.ROOT / f"out/20pct_sens5cfg/{G.train_id(tr)}/{G.cell_name(*c)}"; d.mkdir(parents=True, exist_ok=True)
    weeks = sorted(p.stem for p in (G.ROOT / "cache/20pct").glob("*.done"))
    T = [("20pct", *c, w, tr, str(d / f"{w}.npz")) for w in weeks]; T = [t for t in T if not os.path.exists(t[-1])]
    with ProcessPoolExecutor(28, mp_context=get_context("spawn")) as ex:
        for p in ex.map(G.run_task, T): print(p, flush=True)
    print("done", len(list(d.glob("*.npz"))), "of", len(weeks))
