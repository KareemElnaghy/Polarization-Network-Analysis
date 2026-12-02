"""Start scripts/gt2_v4/run.py fully detached at below-normal priority and exit.

    .venv/Scripts/python.exe -I scripts/gt2_v4/launch.py

Everything the job writes goes under D:\\SNA_gt\\ (gt2_v4\\, tmp\\gt2_v4\\, logs\\gt2_v4.log); on C only
runs/gt2_v4/status.json (read by scripts/jobs_status.py). TEMP, TMP and MPLCONFIGDIR point to D for the child only.
Live worker limit: D:\\SNA_gt\\tmp\\gt2_v4\\workers.txt (max 3).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DBASE = Path(r"D:\SNA_gt")
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def main() -> int:
    if not DBASE.exists():
        print("D:\\SNA_gt does not exist: not starting (never falling back to C)")
        return 2
    if shutil.disk_usage(DBASE).free < 50e9:
        print("D: has under 50 GB free: not starting")
        return 2
    py = ROOT / ".venv" / "Scripts" / "python.exe"
    tmp = DBASE / "tmp" / "gt2_v4"
    lock = tmp / "lock"
    if lock.exists():
        try:
            import psutil
            pid = int(lock.read_text().strip() or 0)
            if pid and psutil.pid_exists(pid) and "python" in psutil.Process(pid).name().lower():
                print(f"run.py already running (pid {pid}); not starting another")
                return 3
        except Exception:
            pass
    for d in (DBASE / "logs", tmp / "temp", tmp / "mpl"):
        d.mkdir(parents=True, exist_ok=True)
    logf = open(DBASE / "logs" / "gt2_v4.log", "ab")
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2",
               OPENBLAS_NUM_THREADS="2", NUMEXPR_NUM_THREADS="2",
               TEMP=str(tmp / "temp"), TMP=str(tmp / "temp"), MPLCONFIGDIR=str(tmp / "mpl"))
    cmd = [str(py), "-I", str(ROOT / "scripts" / "gt2_v4" / "run.py")] + sys.argv[1:]
    base = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
    kw = dict(cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, close_fds=True, env=env)
    try:
        p = subprocess.Popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kw)
        how = "with job breakaway"
    except OSError:
        p = subprocess.Popen(cmd, creationflags=base, **kw)
        how = "without job breakaway"
    print(f"launched run.py pid {p.pid} {how}; log: {DBASE / 'logs' / 'gt2_v4.log'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
