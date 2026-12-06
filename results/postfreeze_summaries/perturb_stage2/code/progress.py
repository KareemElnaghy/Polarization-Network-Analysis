import glob, os, time, pandas as pd, json
R = os.path.expanduser("~/sna_final/perturb_stage2")
def stat(d, tot):
    fs = glob.glob(f"{R}/{d}/*.csv"); n = len(fs)
    if n == 0: return n, tot, None, None
    t = sorted(os.path.getmtime(f) for f in fs)
    sec = sum(pd.read_csv(f).seconds.iloc[0] for f in fs[:400]) / min(n, 400)
    return n, tot, sec, t
procs = os.popen("ps aux | grep -E '[r]un[BC].py --run' | wc -l").read().strip()
load = os.popen("uptime").read().strip().split("load average:")[1]
out = [f"# Perturbation stage 2 progress (auto, {time.strftime('%a %d %b %H:%M')} 4080 clock)", f"workers running: {procs}; 4080 load average:{load}; no new task after 21:30; STOP file stops everything.", ""]
out.append("| job | done / total | mean s per task | state |"); out.append("|---|---|---|---|")
for nm, d, tot in (("B 20% (R=5, 5 reps, 14 settings)", "scores_B20", 700 * 5), ("C 5% (retrained, 13 settings, rep 0 + rep 1 of random)", "scores_C5", 1122), ("C 20% (retrained, 13 settings, rep 0)", "scores_C20", 663), ("C stored-map arm 5% (5 reps)", "scores_Cs5", 2499), ("C stored-map arm 20% (5 reps)", "scores_Cs20", 2499)):
    n, tot, sec, t = stat(d, tot)
    state = "done" if n >= tot else "running" if procs != "0" else "stopped"
    out.append(f"| {nm} | {n} / {tot} | {sec and round(sec,1)} | {state} |")
    if t and len(t) > 20 and n < tot:
        k = min(50, len(t)); rate = (k - 1) / max(t[-1] - t[-k], 1)
        out.append(f"| ... ETA at current rate ({rate*3600:.0f} tasks/h) | {(tot-n)/rate/3600:.1f} h | | |")
rep = {}
for f in glob.glob(f"{R}/scores_B20/*.csv"):
    r = os.path.basename(f).split("__")[1]; rep[r] = rep.get(r, 0) + 1
out.append(""); out.append("B 20% tasks per repeat: " + ", ".join(f"{k}: {v}/700" for k, v in sorted(rep.items())))
print("\n".join(out))
