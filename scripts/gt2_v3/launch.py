"""Start scripts/gt2_v3/run.py fully detached at idle priority and exit (survives closing Claude Code / VS Code).

    .venv/Scripts/python.exe scripts/gt2_v3/launch.py [extra run.py args, e.g. --only dict]

Log: logs/gt2_v3.log. Status: runs/gt2_v3/status.json (scripts/jobs_status.py). Live worker limit: runs/gt2_v3/workers.txt.
scripts/launch_job.py is not reused: it only starts jobs registered in config/prep_jobs.yaml (src.prep_jobs.runner).
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
IDLE_PRIORITY_CLASS = 0x00000040
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def main() -> int:
    py = ROOT / ".venv" / "Scripts" / "python.exe"
    lock = ROOT / "runs" / "gt2_v3" / "lock"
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
    logf = open(ROOT / "logs" / "gt2_v3.log", "ab")
    cmd = [str(py), "-I", str(ROOT / "scripts" / "gt2_v3" / "run.py")] + sys.argv[1:]
    base = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | IDLE_PRIORITY_CLASS
    kw = dict(cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, close_fds=True)
    try:
        p = subprocess.Popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kw)
        how = "with job breakaway"
    except OSError:
        p = subprocess.Popen(cmd, creationflags=base, **kw)
        how = "without job breakaway (not allowed here)"
    print(f"launched run.py pid {p.pid} {how}; log: logs/gt2_v3.log")
    return 0


if __name__ == "__main__":
    sys.exit(main())
