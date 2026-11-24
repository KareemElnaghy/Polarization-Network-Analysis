"""Chain (D-M10, LLM labelling only): wait for the tier5pct_vllm watcher to exit, then launch the 20% tier under the watcher
(stops 2026-11-26 08:00). No pipelines are run. If the 5% run was stopped on purpose (STOP file / signal), the chain does nothing.
Logs to logs_llm/chain_5pct.log.  usage (WSL, repo root): python scripts/llm/chain_after_5pct.py"""
import glob
import json
import subprocess
import sys
import time

PY = sys.executable
R20 = ["--backend", "vllm", "--rate", "0.2", "--budget", "1000000000", "--stop-at", "2026-11-26T08:00+02:00"]
log = open("logs_llm/chain_5pct.log", "a", buffering=1)


def say(m):
    log.write(f"{time.strftime('%F %T')} {m}\n")


def watcher_running() -> bool:
    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    return any("watch_extraction.py --name tier5pct_vllm" in l and "python" in l for l in out.splitlines())


say("chain armed (labelling only); waiting for the tier5pct_vllm watcher to exit")
misses = 0
while misses < 2:  # two consecutive checks without the watcher, to ride over its relaunch gaps
    misses = 0 if watcher_running() else misses + 1
    time.sleep(60)

run5 = sorted(glob.glob("runs/llm/*_tier5pct_vllm"))[-1]
st = json.load(open(f"{run5}/status.json"))
say(f"5% watcher exited; newest run {run5}: state={st.get('state')} stop_reason={st.get('stop_reason')} done={st.get('done')} to_run={st.get('to_run')}")
if st.get("stop_reason") in ("stop_file", "signal"):
    say("5% run was stopped on purpose; chain does nothing")
    sys.exit(0)
p20 = subprocess.Popen([PY, "scripts/llm/watch_extraction.py", "--name", "tier20pct_vllm", "--"] + R20,
                       stdout=open("logs_llm/watch_tier20pct_vllm.stdout", "a"), stderr=subprocess.STDOUT, start_new_session=True)
say(f"launched tier20pct_vllm watcher pid {p20.pid}: {' '.join(R20)}; chain finished")
