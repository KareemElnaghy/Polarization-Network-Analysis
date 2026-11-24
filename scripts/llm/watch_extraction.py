"""Keep an extraction run alive until it finishes, is stopped on purpose, or the stop time passes (generalised watch_5pct.py, D-M9).
Runs inside WSL next to the vLLM server. Each attempt: make sure the vLLM server answers /health (start scripts/llm/wsl/serve_vllm.sh if
not, wait up to 15 min), then run run_extraction.py with the given arguments. Finished pairs are cached, so a relaunch only redoes
in-flight work. Stops relaunching when: exit code 0 (done / STOP file / Ctrl-C / --stop-at), a STOP file exists in the newest
runs/llm/*_<name> folder, or the --stop-at time has passed. Logs to logs_llm/watch_<name>.log.
usage: python scripts/llm/watch_extraction.py --name tier5pct_vllm -- --backend vllm --rate 0.05 --budget 1000000000 --stop-at 2026-11-25T08:00+02:00"""
import argparse
import glob
import os
import subprocess
import sys
import time
from datetime import datetime

import requests

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True)
ap.add_argument("--health", default="http://localhost:8000/health")
ap.add_argument("--serve", default="scripts/llm/wsl/serve_vllm.sh")
ap.add_argument("--max-attempts", type=int, default=60)
ap.add_argument("rest", nargs=argparse.REMAINDER, help="arguments after -- go to run_extraction.py")
a = ap.parse_args()
rest = [x for x in a.rest if x != "--"]
stop_at = rest[rest.index("--stop-at") + 1] if "--stop-at" in rest else None
stop_ts = datetime.fromisoformat(stop_at).timestamp() if stop_at else None
os.makedirs("logs_llm", exist_ok=True)
log = open(f"logs_llm/watch_{a.name}.log", "a", buffering=1)


def say(msg):
    log.write(f"{time.strftime('%F %T')} {msg}\n")


def healthy() -> bool:
    try:
        return requests.get(a.health, timeout=5).status_code == 200
    except Exception:
        return False


def ensure_server() -> bool:
    if healthy():
        return True
    say("vLLM server not answering; starting it")
    subprocess.Popen(["setsid", "sh", a.serve], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(90):  # up to 15 min (load + compile + CUDA graphs take ~1.5 min when warm)
        time.sleep(10)
        if healthy():
            say("vLLM server healthy")
            return True
    say("vLLM server did not come up in 15 min")
    return False


def past_stop() -> bool:
    return stop_ts is not None and time.time() >= stop_ts


cmd = [sys.executable, "scripts/llm/run_extraction.py", "--name", a.name] + rest
say(f"watcher start: {' '.join(cmd)}")
for attempt in range(1, a.max_attempts + 1):
    if past_stop():
        say("stop time reached; not relaunching")
        break
    if not ensure_server():
        time.sleep(60)
        continue
    say(f"start attempt {attempt}")
    with open(f"logs_llm/{a.name}.out", "a") as out, open(f"logs_llm/{a.name}.err", "a") as err:
        rc = subprocess.Popen(cmd, stdout=out, stderr=err).wait()
    runs = sorted(glob.glob(f"runs/llm/*_{a.name}"))
    stopped = bool(runs) and os.path.exists(os.path.join(runs[-1], "STOP"))
    say(f"process exited rc={rc} stop_file={stopped}")
    if rc == 0 or stopped or past_stop():
        break
    time.sleep(30)
say("watcher finished")
