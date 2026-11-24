"""Chain (D-M10): wait for the tier5pct_vllm watcher to exit, then
  (a) run Pipeline A and Pipeline B (continuous_llm only) on the 5% vLLM run, at normal CPU priority, and
  (b) launch the 20% tier under the watcher at nice +10 (and renice the vLLM server +10), so Pipeline B wins any CPU contention;
      the extraction is GPU-bound.
If the 5% run was stopped on purpose (STOP file / signal), the chain does nothing. Logs to logs_llm/chain_5pct.log.
usage (WSL, repo root): python scripts/llm/chain_after_5pct.py"""
import glob
import json
import os
import subprocess
import sys
import time

PY = sys.executable
R20 = ["--backend", "vllm", "--rate", "0.2", "--budget", "1000000000", "--stop-at", "2026-11-26T08:00+02:00"]
log = open("logs_llm/chain_5pct.log", "a", buffering=1)


def say(m):
    log.write(f"{time.strftime('%F %T')} {m}\n")


def running(pattern: str) -> bool:
    return subprocess.run(["pgrep", "-f", pattern], capture_output=True).returncode == 0


def renice_all(pattern: str, n: int = 10):
    """renice every thread of every matching process (Linux nice is per thread). Unprivileged: can only raise nice."""
    pids = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True).stdout.split()
    for pid in pids:
        for tid in os.listdir(f"/proc/{pid}/task") if os.path.isdir(f"/proc/{pid}/task") else []:
            subprocess.run(["renice", "-n", str(n), "-p", tid], capture_output=True)
    return pids


say("chain armed; waiting for the tier5pct_vllm watcher to exit")
misses = 0
while misses < 2:  # two consecutive checks without the watcher, to ride over its relaunch gaps
    misses = 0 if running("watch_extraction.py --name tier5pct_vllm") else misses + 1
    time.sleep(60)

run5 = sorted(glob.glob("runs/llm/*_tier5pct_vllm"))[-1]
st = json.load(open(f"{run5}/status.json"))
say(f"5% watcher exited; newest run {run5}: state={st.get('state')} stop_reason={st.get('stop_reason')} done={st.get('done')} to_run={st.get('to_run')}")
if st.get("stop_reason") in ("stop_file", "signal"):
    say("5% run was stopped on purpose; chain does nothing")
    sys.exit(0)
tag = "" if st.get("state") == "done" else "_partial"

# (b) 20% extraction first (it needs a few minutes to load and hash 2.7M edges), deprioritised
p20 = subprocess.Popen(["nice", "-n", "10", PY, "scripts/llm/watch_extraction.py", "--name", "tier20pct_vllm", "--"] + R20,
                       stdout=open("logs_llm/watch_tier20pct_vllm.stdout", "a"), stderr=subprocess.STDOUT, start_new_session=True)
say(f"launched tier20pct_vllm watcher pid {p20.pid} at nice +10: {' '.join(R20)}")
say(f"reniced vLLM server pids {renice_all('vllm serve|EngineCore')} to +10")

# (a) pipelines on the 5% run, normal priority
pb = subprocess.Popen([PY, "scripts/llm/run_pipeline_b.py", run5, "--name", f"pipeB_tier5pct_vllm{tag}", "--sources", "continuous_llm", "--workers", "12"],
                      stdout=open("logs_llm/pipeB_tier5pct_vllm.out", "a"), stderr=subprocess.STDOUT)
pa = subprocess.Popen([PY, "scripts/llm/run_pipeline_a.py", run5, "--name", f"pipeA_tier5pct_vllm{tag}"],
                      stdout=open("logs_llm/pipeA_tier5pct_vllm.out", "a"), stderr=subprocess.STDOUT)
say(f"launched Pipeline A pid {pa.pid} and Pipeline B (continuous_llm, 12 workers) pid {pb.pid} on {run5}")
say(f"Pipeline A exited rc={pa.wait()}")
say(f"Pipeline B exited rc={pb.wait()}")
say("chain finished (20% run continues under its watcher)")
