"""Safety boilerplate for scripts/sentiment_suite/* (main .venv only). Import FIRST (before numpy/pandas).

Adapted from scripts/crossside_v2/guard.py (same Governor mechanism; the Governor measures D:\\SNA_gt, the user approved
applying the disk rule to D for this job only; config/prep_jobs.yaml is unchanged). Added for this job:
  * load guard: 1-minute system CPU, sampled every 5 s; > 60% -> hand out no new chunks until < 50%;
    > 75% -> pause (suspend) everything until < 50%
  * hand brakes: D:\\SNA_gt\\PAUSE_SUITE (pause), D:\\SNA_gt\\THROTTLE_SUITE (max workers 1/2/3), runs/PAUSE_ALL
  * vLLM watch: drop > 10% vs first reading -> 1 worker; still low 10 min later -> pause the job
  * job memory (this process + children): stop handing out tasks above 6 GB
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import json
import math
import re
import shutil
import sys
import threading
import time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
D_ROOT = Path(r"D:\SNA_gt")
OUT = D_ROOT / "sentiment_suite"
TMP = D_ROOT / "tmp" / "sentiment_suite"
LOGF = D_ROOT / "logs" / "sentiment_suite.log"
STATUS_C = ROOT / "runs" / "sentiment_suite" / "status.json"
VLLM_DIR = Path(r"\\wsl.localhost\Ubuntu-24.04\home\ubuntu\vllm_logs")
GOVERNOR_DIR = Path(os.environ.get("SENTIMENT_SUITE_GOVERNOR_DIR", str(D_ROOT)))
PAUSE_SUITE = D_ROOT / "PAUSE_SUITE"
THROTTLE_SUITE = D_ROOT / "THROTTLE_SUITE"
PAUSE_ALL = ROOT / "runs" / "PAUSE_ALL"
C_STOP_PCT = 2.5
N_CORES = os.cpu_count() or 2
BUDGET = min(6, max(2, math.floor(0.30 * N_CORES)))
MAX_WORKERS = max(1, BUDGET // 2)
JOB_MEM_STOP_GB = 6.0
if not D_ROOT.exists():
    raise SystemExit("D:\\SNA_gt does not exist; not falling back to C")
for d in (OUT, TMP, LOGF.parent):
    d.mkdir(parents=True, exist_ok=True)


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOGF, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def set_below_normal():
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        return "psutil BELOW_NORMAL"
    except Exception:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)
        return "ctypes BELOW_NORMAL"


def _guard_cfg():
    import yaml
    with open(ROOT / "config" / "prep_jobs.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)["load_guard"]


def write_json(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, default=float, indent=1), encoding="utf-8")
    os.replace(tmp, path)


class VllmWatch:
    PAT = re.compile(r"Avg generation throughput: ([0-9.]+) tokens/s")

    def __init__(self):
        self.file, self.pos, self.baseline = None, 0, None
        self.cut = False       # 1 worker
        self.paused = False    # whole job paused
        self.low_since = None
        self.last = time.time()
        self.readings = []
        try:
            logs = sorted(VLLM_DIR.glob("serve_*.log"), key=lambda p: p.stat().st_mtime)
            if logs:
                self.file = logs[-1]
                size = self.file.stat().st_size
                with open(self.file, "rb") as fh:   # baseline = recent lines at start
                    fh.seek(max(0, size - 400_000))
                    vals = [float(x) for x in self.PAT.findall(fh.read().decode("utf-8", "replace"))]
                self.pos = size
                if vals:
                    self.baseline = sum(vals) / len(vals)
                self.note = f"watching {self.file.name}; first reading {self.baseline} tok/s from {len(vals)} lines"
            else:
                self.note = "no serve_*.log found"
        except Exception as e:
            self.note = f"vLLM log unreadable: {e!r}"
        self.readings.append({"time": time.strftime("%H:%M:%S"), "tok_s": self.baseline, "kind": "first"})

    def poll(self):
        """Acts every 10 minutes. Returns (cut_to_1, pause_job)."""
        if time.time() - self.last < 600 or self.file is None:
            return self.cut, self.paused
        self.last = time.time()
        try:
            logs = sorted(VLLM_DIR.glob("serve_*.log"), key=lambda p: p.stat().st_mtime)
            if logs and logs[-1] != self.file:
                log(f"vLLM: newer log {logs[-1].name}; switching (baseline kept)")
                self.file, self.pos = logs[-1], 0
            with open(self.file, "rb") as fh:
                fh.seek(self.pos)
                data = fh.read()
                self.pos = fh.tell()
            vals = [float(x) for x in self.PAT.findall(data.decode("utf-8", "replace"))]
        except Exception as e:
            log(f"vLLM: read failed {e!r}")
            return self.cut, self.paused
        if not vals:
            log("vLLM: no throughput lines in the last 10 min (idle or finished); no action")
            return self.cut, self.paused
        avg = sum(vals) / len(vals)
        self.readings.append({"time": time.strftime("%H:%M:%S"), "tok_s": avg, "kind": "10min"})
        if self.baseline is None:
            self.baseline = avg
            log(f"vLLM: baseline {avg:.1f} tok/s")
            return self.cut, self.paused
        low = avg < 0.9 * self.baseline
        msg = f"vLLM: last 10 min {avg:.1f} tok/s vs first {self.baseline:.1f}"
        if low:
            if not self.cut:
                self.cut, self.low_since = True, time.time()
                msg += " -> cut to 1 worker"
            elif not self.paused:
                self.paused = True
                msg += " -> still low after 10 more min: PAUSING the job"
            else:
                msg += " (job stays paused)"
        else:
            if self.paused:
                self.paused = False
                msg += " -> recovered: resuming (kept at 1 worker)"
            else:
                msg += " ok"
        log(msg)
        return self.cut, self.paused


class Safety:
    def __init__(self):
        import psutil
        from src.prep_jobs.governor import Governor
        self.psutil = psutil
        self.guard = _guard_cfg()
        self.gov = Governor(self.guard, GOVERNOR_DIR, ROOT / "runs", TMP)
        self.cpu = deque(maxlen=12)   # 12 x 5 s = last minute
        self._stop = threading.Event()
        psutil.cpu_percent(interval=None)
        threading.Thread(target=self._cpu_loop, daemon=True).start()
        self.vllm = VllmWatch()
        self.load_state = "ok"   # ok | hold (no new chunks) | pause
        self.events = []

    def _cpu_loop(self):
        while not self._stop.wait(5):
            self.cpu.append(self.psutil.cpu_percent(interval=None))

    def cpu1(self):
        return sum(self.cpu) / len(self.cpu) if self.cpu else self.psutil.cpu_percent(interval=1)

    def load(self):
        """Hysteresis: >60 -> hold, >75 -> pause, back to ok only under 50."""
        c = self.cpu1()
        prev = self.load_state
        if c > 75:
            self.load_state = "pause"
        elif c > 60 and self.load_state == "ok":
            self.load_state = "hold"
        elif c < 50:
            self.load_state = "ok"
        if prev != self.load_state:
            log(f"load guard: 1-min CPU {c:.0f}% -> {self.load_state}")
            self.events.append((time.strftime("%H:%M:%S"), round(c), self.load_state))
        return self.load_state, c

    def brakes(self):
        """Returns (pause, max_workers)."""
        pause = PAUSE_SUITE.exists() or PAUSE_ALL.exists()
        mw = MAX_WORKERS
        if THROTTLE_SUITE.exists():
            try:
                n = int(THROTTLE_SUITE.read_text().strip())
                if n in (1, 2, 3):
                    mw = min(mw, n)
            except Exception:
                pass
        return pause, mw

    def mem_gib(self):
        p = self.psutil.Process()
        tot = p.memory_info().rss
        for c in p.children(recursive=True):
            try:
                tot += c.memory_info().rss
            except Exception:
                pass
        return tot / 2**30

    def status(self):
        self.gov.sample()
        g = self.gov.snapshot()
        ram = self.psutil.virtual_memory().available / 2**30
        dd, dc = shutil.disk_usage(D_ROOT), shutil.disk_usage(ROOT)
        d_gb = dd.free / 1e9
        c_pct = 100 * dc.free / dc.total
        fails, hard = [], []
        if PAUSE_ALL.exists():
            fails.append("runs/PAUSE_ALL exists")
        if ram <= 8:
            fails.append(f"free RAM {ram:.1f} GiB <= 8")
        if d_gb <= 25:
            fails.append(f"free disk on D {d_gb:.1f} GB <= 25")
        jm = self.mem_gib()
        if jm > JOB_MEM_STOP_GB:
            fails.append(f"job memory {jm:.1f} GiB > {JOB_MEM_STOP_GB}")
        if c_pct < C_STOP_PCT:
            hard.append(f"free disk on C {c_pct:.2f}% < {C_STOP_PCT}%")
        if g["state"] == "paused":
            hard.append(f"Governor refuses ({GOVERNOR_DIR}): {g['reason']}")
        return {"ok": not (fails or hard), "fails": fails + hard, "hard": hard, "ram_gib": round(ram, 1),
                "d_free_gb": round(d_gb, 1), "c_free_pct": round(c_pct, 2), "cpu1": round(self.cpu1(), 1),
                "job_mem_gib": round(jm, 2), "governor": g["state"]}

    def wait_ok(self, step, max_wait=600):
        """Safety checks + hand brakes + load guard before a step. Waits; returns False after max_wait of failing
        safety checks (brakes and load pauses wait indefinitely, they are deliberate)."""
        t0, last = time.time(), None
        while True:
            s = self.status()
            if s["hard"]:
                log(f"STOP at {step}: {'; '.join(s['hard'])}")
                raise SystemExit(f"stopped: {'; '.join(s['hard'])}")
            pause, _ = self.brakes()
            ls, c = self.load()
            _, vpause = self.vllm.poll()
            why = []
            if pause:
                why.append("hand brake (PAUSE_SUITE / PAUSE_ALL)")
            if ls != "ok":
                why.append(f"load guard {ls} (CPU {c:.0f}%)")
            if vpause:
                why.append("vLLM throughput guard")
            if s["ok"] and not why:
                if last:
                    log(f"{step}: going again after {time.time() - t0:.0f} s")
                return True
            reason = s["fails"] + why
            if last != reason:
                log(f"{step}: waiting: {'; '.join(reason)}")
                last = reason
            if s["fails"] and not why and time.time() - t0 > max_wait:
                log(f"PAUSED {step}: checks still failing after {max_wait} s: {'; '.join(s['fails'])}")
                return False
            time.sleep(15)


PRIORITY = set_below_normal()
