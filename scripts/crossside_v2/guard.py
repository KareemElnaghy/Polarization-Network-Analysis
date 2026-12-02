"""Safety boilerplate for scripts/crossside_v2/*. Import FIRST (before numpy/pandas). Copied from scripts/crossside/guard.py (paths changed; start/end vLLM readings added).

Checks (before every task and every 2 minutes): free RAM > 8 GiB, free disk on D > 25 GB, runs/PAUSE_ALL absent, 1-minute CPU
< 85% (wait up to 10 min, then pause the task). Hard stops (stop and report at once): free disk on C < 2.5%, or the Governor
(src/prep_jobs/governor.py, load_guard from config/prep_jobs.yaml, unchanged) refusing. The Governor measures the folder in
CROSSSIDE_V2_GOVERNOR_DIR (set to D:\\SNA_gt by the launcher: the user approved applying the disk rule to D for this job only).
vLLM watch: every 10 minutes the newest serve_*.log (read-only); throughput > 10% below the first 10 minutes -> 1 worker.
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
D_ROOT = Path(r"D:\SNA_gt")
OUT = D_ROOT / "crossside_v2"
TMP = D_ROOT / "tmp" / "crossside_v2"
LOGF = D_ROOT / "logs" / "crossside_v2.log"
STATUS_C = ROOT / "runs" / "crossside_v2" / "status.json"
VLLM_DIR = Path(r"\\wsl.localhost\Ubuntu-24.04\home\ubuntu\vllm_logs")
GOVERNOR_DIR = Path(os.environ.get("CROSSSIDE_V2_GOVERNOR_DIR", str(ROOT / "runs")))
C_STOP_PCT = 2.5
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


class Safety:
    def __init__(self):
        import psutil
        from src.prep_jobs.governor import Governor
        self.psutil = psutil
        self.guard = _guard_cfg()
        self.gov = Governor(self.guard, GOVERNOR_DIR, ROOT / "runs", TMP)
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
        self.gov.sample()
        g = self.gov.snapshot()
        ram = self.psutil.virtual_memory().available / 2**30
        dd, dc = shutil.disk_usage(D_ROOT), shutil.disk_usage(ROOT)
        d_gb, d_pct = dd.free / 1e9, 100 * dd.free / dd.total
        c_pct = 100 * dc.free / dc.total
        cpu = self.cpu1()
        fails, hard = [], []
        if (ROOT / "runs" / "PAUSE_ALL").exists():
            fails.append("runs/PAUSE_ALL exists")
        if ram <= 8:
            fails.append(f"free RAM {ram:.1f} GiB <= 8")
        if d_gb <= 25:
            fails.append(f"free disk on D {d_gb:.1f} GB <= 25")
        if cpu >= 85:
            fails.append(f"1-min CPU {cpu:.0f}% >= 85")
        if c_pct < C_STOP_PCT:
            hard.append(f"free disk on C {c_pct:.2f}% < {C_STOP_PCT}%")
        if g["state"] == "paused":
            hard.append(f"Governor refuses ({GOVERNOR_DIR}): {g['reason']}")
        return {"ok": not (fails or hard), "fails": fails + hard, "hard": hard, "ram_gib": ram, "d_free_gb": d_gb,
                "d_free_pct": d_pct, "c_free_pct": c_pct, "cpu1": cpu, "governor": g["state"]}

    def wait_ok(self, step, max_wait=600):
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
                log(f"PAUSED {step}: checks still failing after {max_wait} s: {'; '.join(s['fails'])}")
                return False
            time.sleep(15)

    def mem_gib(self):
        p = self.psutil.Process()
        tot = p.memory_info().rss
        for c in p.children(recursive=True):
            try:
                tot += c.memory_info().rss
            except Exception:
                pass
        return tot / 2**30


class VllmWatch:
    PAT = re.compile(r"Avg generation throughput: ([0-9.]+) tokens/s")

    def __init__(self):
        self.file, self.pos, self.baseline, self.cut = None, 0, None, False
        self.last = time.time()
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

    def poll(self):
        """Acts every 10 minutes; returns True once workers must be cut to 1."""
        if time.time() - self.last < 600 or self.file is None:
            return self.cut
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
            return self.cut
        if not vals:
            return self.cut
        avg = sum(vals) / len(vals)
        if self.baseline is None:
            self.baseline = avg
            log(f"vLLM: baseline (first 10 min) {avg:.1f} tok/s")
        else:
            drop = avg < 0.9 * self.baseline
            log(f"vLLM: last 10 min {avg:.1f} tok/s vs baseline {self.baseline:.1f}" + (" -> 1 worker" if drop and not self.cut else ""))
            self.cut = self.cut or drop
        return self.cut


def vllm_reading(tail_bytes=400_000, since_pos=None):
    """One throughput reading: mean 'Avg generation throughput' over the newest serve_*.log, either the lines appended
    since byte ``since_pos`` or (if None / nothing new) the last ``tail_bytes``. Returns (mean, n_lines, file, end_pos)."""
    try:
        f = sorted(VLLM_DIR.glob("serve_*.log"), key=lambda p: p.stat().st_mtime)[-1]
        size = f.stat().st_size
        with open(f, "rb") as fh:
            start = since_pos if since_pos is not None and since_pos < size else max(0, size - tail_bytes)
            fh.seek(start)
            data = fh.read().decode("utf-8", "replace")
        vals = [float(x) for x in VllmWatch.PAT.findall(data)]
        if not vals and since_pos is not None:
            return vllm_reading(tail_bytes, None)
        return (sum(vals) / len(vals) if vals else float("nan"), len(vals), f.name, size)
    except Exception as e:
        return (float("nan"), 0, f"unreadable: {e!r}", None)


def write_json(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, default=float), encoding="utf-8")
    os.replace(tmp, path)


PRIORITY = set_below_normal()
