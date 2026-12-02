"""Start a sentiment-suite script detached at BELOW_NORMAL priority and exit (same approach as scripts/crossside_v2/launch.py).

    .venv/Scripts/python.exe -I scripts/sentiment_suite/launch.py run.py partA [--workers-cap 1]
    .venv/Scripts/python.exe -I scripts/sentiment_suite/launch.py scoring.py toxicity

The child gets SENTIMENT_SUITE_GOVERNOR_DIR=D:\\SNA_gt (user-approved: disk rule on D for this job only), and TEMP, TMP,
PIP_CACHE_DIR, HF_HOME, TORCH_HOME, MPLCONFIGDIR on D, CUDA_VISIBLE_DEVICES="" and 2-thread BLAS limits.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = Path(r"D:\SNA_gt")
TMP = D / "tmp" / "sentiment_suite"
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def child_env():
    for sub in (TMP / "temp", TMP / "mpl", TMP / "pip_cache", D / "hf_cache", D / "logs"):
        sub.mkdir(parents=True, exist_ok=True)
    return dict(os.environ, SENTIMENT_SUITE_GOVERNOR_DIR=str(D), TEMP=str(TMP / "temp"), TMP=str(TMP / "temp"),
                PIP_CACHE_DIR=str(TMP / "pip_cache"), HF_HOME=str(D / "hf_cache"), TORCH_HOME=str(D / "hf_cache" / "torch"),
                MPLCONFIGDIR=str(TMP / "mpl"), CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2",
                OPENBLAS_NUM_THREADS="2", NUMEXPR_NUM_THREADS="2")


def main() -> int:
    if not D.exists():
        print("D:\\SNA_gt missing; not starting")
        return 2
    script = sys.argv[1]
    lock = TMP / f"lock_{script.replace('.py', '')}"
    if lock.exists():
        try:
            import psutil
            pid = int(lock.read_text().strip() or 0)
            if pid and psutil.pid_exists(pid) and "python" in psutil.Process(pid).name().lower():
                print(f"{script} already running (pid {pid})")
                return 3
        except Exception:
            pass
    logf = open(D / "logs" / "sentiment_suite.stdout.log", "ab")
    cmd = [str(ROOT / ".venv" / "Scripts" / "python.exe"), "-I", str(ROOT / "scripts" / "sentiment_suite" / script)] + sys.argv[2:]
    base = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
    kw = dict(cwd=str(ROOT), env=child_env(), stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, close_fds=True)
    try:
        p = subprocess.Popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kw)
    except OSError:
        p = subprocess.Popen(cmd, creationflags=base, **kw)
    TMP.mkdir(parents=True, exist_ok=True)
    lock.write_text(str(p.pid))
    print(f"launched {script} {' '.join(sys.argv[2:])} pid {p.pid}; log D:\\SNA_gt\\logs\\sentiment_suite.log")
    return 0


if __name__ == "__main__":
    sys.exit(main())
