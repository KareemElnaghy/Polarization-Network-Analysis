"""Start scripts/gt2_v3_thread/run.py detached at BELOW_NORMAL priority (not idle) and exit.

    .venv/Scripts/python.exe -I scripts/gt2_v3_thread/launch.py

Log: logs/gt2_v3_thread.log (heartbeat every minute). Status: runs/gt2_v3_thread/status.json.
Resumable: re-launching skips weeks that already have checkpoints.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def main() -> int:
    py = ROOT / ".venv" / "Scripts" / "python.exe"
    lock = ROOT / "runs" / "gt2_v3_thread" / "lock"
    if lock.exists():
        try:
            import psutil
            pid = int(lock.read_text().strip() or 0)
            if pid and psutil.pid_exists(pid) and "python" in psutil.Process(pid).name().lower():
                print(f"run.py already running (pid {pid}); not starting another")
                return 3
        except Exception:
            pass
    (ROOT / "logs").mkdir(exist_ok=True)
    logf = open(ROOT / "logs" / "gt2_v3_thread.log", "ab")
    cmd = [str(py), "-I", str(ROOT / "scripts" / "gt2_v3_thread" / "run.py")]
    base = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
    kw = dict(cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, close_fds=True)
    try:
        p = subprocess.Popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kw)
    except OSError:
        p = subprocess.Popen(cmd, creationflags=base, **kw)
    print(f"launched run.py pid {p.pid}; log: logs/gt2_v3_thread.log")
    return 0


if __name__ == "__main__":
    sys.exit(main())
