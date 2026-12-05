"""Spec curve step 1: targets T0-T3 (RULES.md). GT recomputed from D:\SNA_gt\tmp\gt2_v4\compact\full\<week>.parquet.
gap = sum_s pi_s * (mean vote of replies by author side s to the other side - mean vote of replies by side s to its own side); null = mean gap over 100 label shuffles among the week's labelled users (seed 0);
polarization = -(gap - null). usage: targets.py check|build"""
import sys, json, glob
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis\results\sentiment_B_e298552ea126\code")
import eval_sb as E
OUT = Path(r"D:\SNA_final\speccurve"); CP = Path(r"D:\SNA_gt\tmp\gt2_v4\compact\full")
F = list(E.sb.weeks_full())


def load(w):
    d = pd.read_parquet(CP / f"{w}.parquet", columns=["source", "target", "s_side", "t_side", "vote"])
    return d[(d.s_side >= 0) & (d.t_side >= 0) & np.isfinite(d.vote)].reset_index(drop=True) if False else d


def gap_of(s, t, v, pi):
    ok = np.isfinite(s) & np.isfinite(t) & np.isfinite(v); s, t, v = s[ok], t[ok], v[ok]
    g = 0.0
    for side in (0, 1):
        m = s == side
        if m.sum() == 0: return np.nan
        cr = v[m & (t != side)]; wi = v[m & (t == side)]
        if len(cr) == 0 or len(wi) == 0: return np.nan
        g += pi[side] * (cr.mean() - wi.mean())
    return g


def weekly_gt(d, pi=(0.5, 0.5), nshuf=100, seed=0, weights=None):
    s = d.s_side.to_numpy(float); t = d.t_side.to_numpy(float); v = d.vote.to_numpy(float)
    users = pd.unique(np.r_[d.source.to_numpy(), d.target.to_numpy()]); idx = pd.Series(np.arange(len(users)), index=users)
    side = np.full(len(users), np.nan); si, ti = idx[d.source].to_numpy(), idx[d.target].to_numpy()
    side[si] = np.where(np.isfinite(s), s, side[si]); side[ti] = np.where(np.isfinite(t), t, side[ti])
    lab = np.where(np.isfinite(side))[0]
    g0 = gap_of(s, t, v, pi); rng = np.random.default_rng(seed); null = []
    for _ in range(nshuf):
        sh = side.copy(); sh[lab] = side[rng.permutation(lab)]
        null.append(gap_of(sh[si], sh[ti], v, pi))
    return -(g0 - np.nanmean(null)), g0


if __name__ == "__main__":
    mode = sys.argv[1]
    G = E.gt().reindex(F); pk = G.gt2_vote_polarization.to_numpy(float)
    if mode == "check":
        d = load(F[0]); print("side counts week", F[0], d.s_side.value_counts().to_dict())
        tot = pd.concat([load(w)[["s_side"]] for w in F[:10]]).s_side.value_counts(); print(tot.to_dict())
        r = [weekly_gt(load(w))[0] for w in F[:6]]
        print("recomputed", np.round(r, 5)); print("package   ", np.round(pk[:6], 5))

    if mode == "build":
        from scipy.stats import spearmanr
        W = {w: load(w) for w in F}
        act = pd.Series(0, dtype=int)
        for w, d in W.items():
            u = pd.unique(np.r_[d.source.to_numpy(), d.target.to_numpy()]); act = act.add(pd.Series(1, index=u), fill_value=0)
        act = act.astype(int)
        tot = pd.concat([d.s_side for d in W.values()]).value_counts(); pi = (tot[0] / tot.sum(), tot[1] / tot.sum())
        rows = []
        for lvl in (26, 13):
            panel = set(act.index[act >= lvl]); n = {w: int((d.source.isin(panel) & d.target.isin(panel)).sum()) for w, d in W.items()}
            rows.append({"level_weeks": lvl, "panel_users": len(panel), "min_replies_week": min(n.values()), "weeks_under_200": sum(v < 200 for v in n.values())})
        pd.DataFrame(rows).to_csv(OUT / "panel_counts.csv", index=False); print(pd.DataFrame(rows).to_string(index=False), "pi", pi, flush=True)
        lvl = 26 if rows[0]["weeks_under_200"] == 0 else 13 if rows[1]["weeks_under_200"] == 0 else None
        res = []
        for w, d in W.items():
            t0, _ = weekly_gt(d)
            t3, _ = weekly_gt(d, pi=pi)
            t2 = np.nan
            if lvl:
                panel = set(act.index[act >= lvl]); dd = d[d.source.isin(panel) & d.target.isin(panel)]; t2, _ = weekly_gt(dd)
            res.append({"week": w, "T0_recomputed": t0, "T0_package": pk[F.index(w)], "T2_panel": t2, "T3_poststrat": t3}); print(w, flush=True)
        R = pd.DataFrame(res); R.to_csv(OUT / "targets_weekly.csv", index=False)
        print("panel level used", lvl, "pi", pi, "rho recomputed vs package", spearmanr(R.T0_recomputed, R.T0_package)[0], "pearson", np.corrcoef(R.T0_recomputed, R.T0_package)[0, 1])
