"""Safety boilerplate for scripts/gt1_review/*. Import FIRST (before numpy/pandas).

Checks (before every task and every 2 minutes): free RAM > 8 GiB, free disk on D > 25 GB, runs/PAUSE_ALL absent, 1-minute
CPU load < 85% (wait up to 10 min, then pause the step). Hard stops (stop and report at once): free disk on C < 2.5%, or the
Governor (src/prep_jobs/governor.py, load_guard from config/prep_jobs.yaml, measuring C unless GT1_GOVERNOR_DIR is set after
the user approves) refusing. All outputs go to D:\\SNA_gt; on C only runs/gt1_review/status.json.
vLLM monitor: every 10 minutes reads the newest serve_*.log (read-only) and cuts workers to 3 if generation throughput falls
more than 10% below the average of the first 10 minutes of this run.
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import json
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
D_ROOT = Path(r"D:\SNA_gt")                     # all outputs, scratch, checkpoints and logs
OUT = D_ROOT / "gt1_review"
TMP = D_ROOT / "tmp"
RUNS = TMP / "gt1_review"                       # checkpoints (work/) and heartbeat.json
STATUS_C = ROOT / "runs" / "gt1_review" / "status.json"   # the only run file on C
LOGF = D_ROOT / "logs" / "gt1_review.log"
VLLM_DIR = Path(r"\\wsl.localhost\Ubuntu-24.04\home\ubuntu\vllm_logs")
# The Governor keeps measuring C (the repo), as configured; pointing it at D needs the user's approval.
GOVERNOR_DIR = Path(os.environ.get("GT1_GOVERNOR_DIR", str(ROOT / "runs")))
C_STOP_PCT = 2.5
if not D_ROOT.exists():
    raise SystemExit("D:\\SNA_gt does not exist; not falling back to C")
for d in (OUT, RUNS, LOGF.parent):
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


class Safety:
    """Resource checks plus a rolling 1-minute CPU average and the vLLM throughput watch."""

    def __init__(self):
        import psutil
        from src.prep_jobs.governor import Governor
        self.psutil = psutil
        self.guard = _guard_cfg()
        self.gov = Governor(self.guard, GOVERNOR_DIR, ROOT / "runs", RUNS)
        self.cpu = deque(maxlen=12)
        self._stop = threading.Event()
        psutil.cpu_percent(interval=None)
        threading.Thread(target=self._cpu_loop, daemon=True).start()
        self.vllm = VllmWatch()

    def _cpu_loop(self):
        while not self._stop.wait(5):
            self.cpu.append(self.psutil.cpu_percent(interval=None))

    def cpu1(self):
        return sum(self.cpu) / len(self.cpu) if self.cpu else self.psutil.cpu_percent(interval=1)

    def status(self):
        ps = self.psutil
        self.gov.sample()
        g = self.gov.snapshot()
        ram = ps.virtual_memory().available / 2**30
        dd, dc = shutil.disk_usage(D_ROOT), shutil.disk_usage(ROOT)
        disk_gb, disk_pct = dd.free / 1e9, 100 * dd.free / dd.total
        c_gb, c_pct = dc.free / 1e9, 100 * dc.free / dc.total
        cpu = self.cpu1()
        fails, hard = [], []
        if (ROOT / "runs" / "PAUSE_ALL").exists():
            fails.append("runs/PAUSE_ALL exists")
        if ram <= 8:
            fails.append(f"free RAM {ram:.1f} GiB <= 8")
        if disk_gb <= 25:
            fails.append(f"free disk on D {disk_gb:.1f} GB <= 25")
        if c_pct < C_STOP_PCT:
            hard.append(f"free disk on C {c_pct:.2f}% < {C_STOP_PCT}%: stop")
        if g["state"] == "paused":
            hard.append(f"Governor refuses ({GOVERNOR_DIR.drive}): {g['reason']}")
        if cpu >= 85:
            fails.append(f"1-min CPU {cpu:.0f}% >= 85")
        return {"ok": not (fails or hard), "fails": fails + hard, "hard": hard, "ram_gib": ram, "disk_gb": disk_gb,
                "disk_pct": disk_pct, "c_free_gb": c_gb, "c_free_pct": c_pct, "cpu1": cpu, "governor": g["state"],
                "governor_reason": g["reason"]}

    def wait_ok(self, step, max_wait=600):
        """True when all checks pass; waits up to max_wait seconds (re-checking every 15 s), else logs and returns False.
        A hard failure (C under 2.5%, or the Governor refusing) stops at once: the user asked to stop and report."""
        t0, last = time.time(), None
        while True:
            s = self.status()
            if s["hard"]:
                log(f"STOP at {step}: {'; '.join(s['hard'])}")
                raise SystemExit(f"stopped: {'; '.join(s['hard'])}")
            if s["ok"]:
                if last:
                    log(f"{step}: checks pass again after {time.time() - t0:.0f} s")
                return True
            if last != s["fails"]:
                log(f"{step}: waiting, checks fail: {'; '.join(s['fails'])}")
                last = s["fails"]
            if time.time() - t0 > max_wait:
                log(f"PAUSED step {step}: checks still failing after {max_wait} s: {'; '.join(s['fails'])}")
                return False
            time.sleep(15)

    def mem_gib(self):
        """RSS of this process and all its children, GiB."""
        p = self.psutil.Process()
        tot = p.memory_info().rss
        for c in p.children(recursive=True):
            try:
                tot += c.memory_info().rss
            except Exception:
                pass
        return tot / 2**30


class VllmWatch:
    """Baseline = mean generation throughput logged in the first 10 minutes of this run; later 10-minute windows compared."""

    PAT = re.compile(r"Avg generation throughput: ([0-9.]+) tokens/s")

    def __init__(self):
        self.t0 = time.time()
        self.file, self.pos = None, 0
        self.baseline, self.cut, self.last = None, False, 0.0
        self.note = ""
        try:
            logs = sorted(VLLM_DIR.glob("serve_*.log"), key=lambda p: p.stat().st_mtime)
            if logs:
                self.file = logs[-1]
                self.pos = self.file.stat().st_size
                self.note = f"watching {self.file.name} from byte {self.pos}"
            else:
                self.note = "no serve_*.log found"
        except Exception as e:
            self.note = f"vLLM log unreadable: {e!r}"
        self.last = time.time()

    def _read_new(self):
        try:
            logs = sorted(VLLM_DIR.glob("serve_*.log"), key=lambda p: p.stat().st_mtime)
            if logs and self.file is not None and logs[-1] != self.file:
                log(f"vLLM: newer log {logs[-1].name}; switching (baseline kept)")
                self.file, self.pos = logs[-1], 0
            if self.file is None:
                return []
            with open(self.file, "rb") as fh:
                fh.seek(self.pos)
                data = fh.read()
                self.pos = fh.tell()
            return [float(x) for x in self.PAT.findall(data.decode("utf-8", "replace"))]
        except Exception as e:
            log(f"vLLM: read failed {e!r}")
            return []

    def poll(self):
        """Call often; acts every 10 minutes. Returns True if workers must be cut to 3."""
        if time.time() - self.last < 600 or self.file is None:
            return self.cut
        self.last = time.time()
        vals = self._read_new()
        avg = sum(vals) / len(vals) if vals else float("nan")
        if self.baseline is None:
            self.baseline = avg if vals else None
            log(f"vLLM: baseline over first 10 min = {avg:.1f} tok/s ({len(vals)} lines)")
        elif vals:
            drop = avg < 0.9 * self.baseline
            log(f"vLLM: last 10 min = {avg:.1f} tok/s vs baseline {self.baseline:.1f}" + (" -> cutting workers to 3" if drop and not self.cut else ""))
            self.cut = self.cut or drop
        return self.cut


def write_json(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")
    os.replace(tmp, path)


PRIORITY = set_below_normal()
