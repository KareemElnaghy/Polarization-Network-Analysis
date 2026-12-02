# Josh 2026-12-02: independent health check, run every 10 min by Task Scheduler (SNA_health_monitor). Read-only on all jobs.
# Checks real outputs (new rows, files, log errors), not "running" flags or completion messages.
# New problems are appended to results/ops/ALERTS.log and shown as a Windows popup. State: results/ops/health_state.json
import json, os, re, shutil, subprocess, time, datetime as dt
from pathlib import Path

R = Path(r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis")
OPS = R / "results/ops"
ST = OPS / "health_state.json"
NW = 0x08000000
old = json.loads(ST.read_text()) if ST.exists() else {}
new = {"time": time.time(), "seen": old.get("seen", {})}
problems = {}


def run(cmd, t=120, inp=None):
    try:
        return subprocess.run(cmd, input=inp, capture_output=True, text=True, timeout=t, creationflags=NW, errors="replace").stdout.strip()
    except Exception as e:
        return f"ERROR {e}"


def read(p):
    try:
        return Path(p).read_text(errors="replace")
    except Exception:
        return ""


def age_min(p):
    return (time.time() - os.path.getmtime(p)) / 60 if os.path.exists(p) else 1e9


def bad(k, msg):
    problems[k] = msg


def count_new(k, text, pat, msg):
    n = len(re.findall(pat, text, re.M))
    prev = old.get(k)
    new[k] = n
    if prev is not None and n > prev:
        bad(k + str(n), f"{msg} ({n - prev} new)")


before_cutoff = dt.datetime.now() < dt.datetime(2026, 12, 4, 4, 57)
restarting = (OPS / "RESTART_PENDING").exists()

c, d = shutil.disk_usage("C:/").free / 2**30, shutil.disk_usage("D:/").free / 2**30
if c < 22:
    bad("diskC", f"C: only {c:.0f} GB free")
if d < 30:
    bad("diskD", f"D: only {d:.0f} GB free")

# B labelling: the store must actually grow
count_new("b_traceback", read(R / "logs/labelling_v3_B_full.log"), r"^Traceback", "B labeller traceback in logs/labelling_v3_B_full.log")
stop = R / "results/labelling_v3/STOP_B_full"
if stop.exists() and "writer failed" in read(stop):
    bad("b_writer", "B halted itself: the store writer failed")
if before_cutoff and not stop.exists() and not restarting:
    out = run(["wsl", "-d", "Ubuntu-24.04", "--", "python3", "/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/ops/store_check.py", "rows"], 180)
    m = re.search(r"rows=(\d+)", out)
    if not m:
        bad("b_store", f"B store cannot be read: {out[:150]}")
    else:
        new["b_rows"] = int(m[1])
        new["b_stall"] = old.get("b_stall", 0) + 1 if old.get("b_rows") == int(m[1]) else 0
        if new["b_stall"] >= 2:
            bad("b_nogrow", "B has saved no new rows for 20+ min")
    try:
        v = json.loads(read(R / "results/labelling_v3/status_B_full.json")).get("calls_per_s_10min") or 0
        new["b_slow"] = old.get("b_slow", 0) + 1 if v < 14.2 else 0  # 95% of the 15 calls/s baseline
        if new["b_slow"] >= 2:
            bad("b_speed", f"B slow: {v} calls/s, under 14.2 (95% of baseline) on two checks")
    except Exception:
        bad("b_status", "B status file unreadable")

count_new("inc_error", read(r"D:\analysis_v3\rq124_5pct\watch\incwatch.log"), r"^\S+ \S+ error:|rc=[1-9]", "incwatch error in watch/incwatch.log")
procs = run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | % {$_.CommandLine}"])
if not restarting and "incwatch.py" not in procs and not os.path.exists(r"D:\analysis_v3\rq124_5pct\watch\STOP_INC"):
    bad("inc_dead", "incwatch is not running")

sb = r"D:\sentiment_B_e298552ea126"
if before_cutoff and not restarting and not os.path.exists(sb + r"\STOP"):
    if age_min(sb + r"\heartbeat.json") > 20:
        bad("sb_hb", "sentiment-B heartbeat older than 20 min")
    count_new("sb_err", read(sb + r"\logs\chain.log"), r"Traceback|rc=[1-9]|FAILED", "sentiment-B error in its chain.log")

# 4080: A labelling, analysis queue, overnight job logs, GPU, reboot
REMOTE = """
import json, os, time, glob, re
H = os.path.expanduser('~'); os.chdir(H + '/labelling_v3'); o = {}
def r(p):
    try: return open(p, errors='replace').read()
    except Exception: return ''
a = json.loads(r('status_A_full_20pct.json') or '{}'); o['a_speed'] = a.get('speed_vs_measured')
w = 'data/pipelineA_fp8.sqlite-wal'; o['a_wal_min'] = (time.time() - os.path.getmtime(w)) / 60 if os.path.exists(w) else 999
o['a_halted'] = os.path.exists('HALTED'); o['a_stop'] = os.path.exists('STOP_A')
o['a_tb'] = len(re.findall('(?m)^Traceback', ''.join(r(f) for f in glob.glob('run_a_full*.log'))))
q = json.loads(r(H + '/analysis_v3/rq124_5pct/weekqueue/status.json') or '{}'); o['q'] = [q.get('state'), q.get('failed'), q.get('updated')]
o['job_fail'] = sum(len(re.findall('rc=[1-9]', r(f))) for f in glob.glob(H + '/sna_final/*/logs/chain.log') + glob.glob(H + '/sna_final/*/logs/rescore.log'))
o['xid'] = len([l for l in os.popen('dmesg 2>/dev/null').read().splitlines() if 'xid' in l.lower() and 'r8169' not in l])
o['up'] = float(r('/proc/uptime').split()[0])
print(json.dumps(o))
"""
try:
    out = run(["ssh", "-o", "ConnectTimeout=20", "-o", "BatchMode=yes", "sna-ubuntu", "python3 -"], 90, REMOTE)
    o = json.loads(out.splitlines()[-1])
    new["remote"] = o
    new["ssh_fail"] = 0
    prevr = old.get("remote", {})
    if before_cutoff and not o["a_stop"]:
        if o["a_halted"]:
            bad("a_halt", "A labelling HALTED file on the 4080")
        if o["a_wal_min"] > 30:
            bad("a_stall", f"A store not written for {o['a_wal_min']:.0f} min")
        new["a_slow"] = old.get("a_slow", 0) + 1 if (o["a_speed"] or 1) < 0.8 else 0
        if new["a_slow"] >= 3:
            bad("a_speed", f"A speed {o['a_speed']} of measured for 30+ min")
    for k, msg in (("a_tb", "new traceback in an A labeller log"), ("job_fail", "an overnight job step on the 4080 returned rc!=0"), ("xid", "GPU Xid fault on the 4080")):
        if prevr.get(k) is not None and o[k] > prevr[k]:
            bad(k + str(o[k]), msg)
    if o["q"][0] not in ("running", "done", "finished", None) or (o["q"][1] or 0) > 0:
        bad("weekq", f"4080 analysis queue: {o['q']}")
    if o["up"] < prevr.get("up", 0):
        bad("reboot4080", "the 4080 rebooted: nothing there restarts by itself")
except Exception as e:
    new["remote"] = old.get("remote", {})
    new["ssh_fail"] = old.get("ssh_fail", 0) + 1
    if new["ssh_fail"] >= 2:
        bad("ssh", f"4080 unreachable for 20+ min: {e}")

# promised outputs: results/ops/expected.json = [{"path":..., "by":"YYYY-MM-DD HH:MM", "what":...}]
for e in json.loads(read(OPS / "expected.json") or "[]"):
    if dt.datetime.now() > dt.datetime.fromisoformat(e["by"]) and not os.path.exists(e["path"]):
        bad("exp_" + e["path"], f"missing output, due {e['by']}: {e['what']}")

# report each problem once, again after 2 h if it persists
fresh = []
for k, msg in problems.items():
    if time.time() - new["seen"].get(k, 0) > 7200:
        fresh.append(msg)
        new["seen"][k] = time.time()
new["problems"] = list(problems.values())
ST.write_text(json.dumps(new, indent=1))
if fresh:
    with open(OPS / "ALERTS.log", "a") as f:
        for m in fresh:
            f.write(f"{dt.datetime.now():%F %T} ALERT {m}\n")
    run(["msg", "*", "/time:3600", "SNA monitor: " + " | ".join(fresh)[:230]], 30)
