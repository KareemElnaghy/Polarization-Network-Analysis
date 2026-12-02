"""Shared safety boilerplate for scripts/event_check/*. Import FIRST (before numpy/pandas)."""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "event_check"
OUT.mkdir(parents=True, exist_ok=True)
LOG = []


def log(msg):
    print(msg, flush=True)
    LOG.append(str(msg))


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


def resources_ok(step, wait_s=300):
    """Free RAM > 8 GB, free disk > 25 GB, no runs/PAUSE_ALL. Waits up to wait_s; returns False to skip."""
    import psutil
    t0 = time.time()
    while True:
        pause = (ROOT / "runs" / "PAUSE_ALL").exists()
        ram = psutil.virtual_memory().available / 2**30
        disk = shutil.disk_usage(ROOT).free / 2**30
        if not pause and ram > 8 and disk > 25:
            return True
        if pause:  # wait indefinitely while paused
            time.sleep(10)
            continue
        if time.time() - t0 > wait_s:
            log(f"SKIPPED step {step}: free RAM {ram:.1f} GB, free disk {disk:.1f} GB")
            return False
        time.sleep(10)


PRIORITY = set_below_normal()
