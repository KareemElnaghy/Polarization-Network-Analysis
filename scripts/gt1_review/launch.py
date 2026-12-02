"""Start scripts/gt1_review/run.py detached at BELOW_NORMAL priority (not idle) and exit.

    .venv/Scripts/python.exe -I scripts/gt1_review/launch.py [run.py args]

Everything goes to D:\\SNA_gt (log D:\\SNA_gt\\logs\\gt1_review.log, checkpoints D:\\SNA_gt\\tmp\\gt1_review\\work); the child
gets TEMP, TMP and MPLCONFIGDIR on D. On C only runs/gt1_review/status.json. Resumable: re-launching skips checkpointed weeks.
scripts/gt2_v3/launch.py was not reused because it starts at IDLE priority.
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
        print("D:\\SNA_gt missing; not starting (no fallback to C)")
        return 2
    lock = D / "tmp" / "gt1_review" / "lock"
    if lock.exists():
        try:
            import psutil
            pid = int(lock.read_text().strip() or 0)
            if pid and psutil.pid_exists(pid) and "python" in psutil.Process(pid).name().lower():
                print(f"run.py already running (pid {pid})")
                return 3
        except Exception:
            pass
    for sub in ("logs", "tmp/gt1_review", "tmp/temp", "tmp/mpl"):
        (D / sub).mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TEMP=str(D / "tmp" / "temp"), TMP=str(D / "tmp" / "temp"), MPLCONFIGDIR=str(D / "tmp" / "mpl"),
               CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", NUMEXPR_NUM_THREADS="2")
    logf = open(D / "logs" / "gt1_review.stdout.log", "ab")
    cmd = [str(ROOT / ".venv" / "Scripts" / "python.exe"), "-I", str(ROOT / "scripts" / "gt1_review" / "run.py")] + sys.argv[1:]
    base = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
    kw = dict(cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, close_fds=True)
    try:
        p = subprocess.Popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kw)
    except OSError:
        p = subprocess.Popen(cmd, creationflags=base, **kw)
    lock.write_text(str(p.pid))
    print(f"launched run.py pid {p.pid}; log D:\\SNA_gt\\logs\\gt1_review.log")
    return 0


if __name__ == "__main__":
    sys.exit(main())
