"""Start scripts/crossside_v2/run.py detached at BELOW_NORMAL priority (not idle) and exit. Same approach as
scripts/gt1_review/launch.py; the child gets CROSSSIDE_V2_GOVERNOR_DIR=D:\\SNA_gt (user-approved: disk rule on D for this job
only; config/prep_jobs.yaml unchanged) and TEMP, TMP, MPLCONFIGDIR on D.

    .venv/Scripts/python.exe -I scripts/crossside_v2/launch.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = Path(r"D:\SNA_gt")
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def main() -> int:
    if not D.exists():
        print("D:\\SNA_gt missing; not starting")
        return 2
    tmp = D / "tmp" / "crossside_v2"
    lock = tmp / "lock"
    if lock.exists():
        try:
            import psutil
            pid = int(lock.read_text().strip() or 0)
            if pid and psutil.pid_exists(pid) and "python" in psutil.Process(pid).name().lower():
                print(f"run.py already running (pid {pid})")
                return 3
        except Exception:
            pass
    for sub in (tmp / "temp", tmp / "mpl", D / "logs"):
        sub.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, CROSSSIDE_V2_GOVERNOR_DIR=str(D), TEMP=str(tmp / "temp"), TMP=str(tmp / "temp"),
               MPLCONFIGDIR=str(tmp / "mpl"), CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2",
               OPENBLAS_NUM_THREADS="2", NUMEXPR_NUM_THREADS="2")
    logf = open(D / "logs" / "crossside_v2.stdout.log", "ab")
    cmd = [str(ROOT / ".venv" / "Scripts" / "python.exe"), "-I", str(ROOT / "scripts" / "crossside_v2" / "run.py")] + sys.argv[1:]
    base = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
    kw = dict(cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, close_fds=True)
    try:
        p = subprocess.Popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kw)
    except OSError:
        p = subprocess.Popen(cmd, creationflags=base, **kw)
    lock.write_text(str(p.pid))
    print(f"launched run.py pid {p.pid}; log D:\\SNA_gt\\logs\\crossside_v2.log")
    return 0


if __name__ == "__main__":
    sys.exit(main())
