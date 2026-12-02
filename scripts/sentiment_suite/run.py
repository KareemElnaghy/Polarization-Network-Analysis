"""Orchestrator (main .venv). Modes:
  partA   A0 prep -> A1 levels -> A2 gaps (full/odd/even) -> A3 analysis -> A4 plots
  partB   B3 levels -> B4 gaps -> B5 analysis (all models) -> B6 plots   (after scoring.py has finished)
Optional --workers-cap N (Step 0 limit reached while the final package still ran).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard  # noqa: E402
from guard import TMP, STATUS_C, log, write_json, MAX_WORKERS, BUDGET, N_CORES, PRIORITY  # noqa: E402

import json
import os
import threading
import time
import traceback


def heartbeat_loop(safety, mode, stop):
    while not stop.wait(60):
        try:
            st = json.loads(STATUS_C.read_text()) if STATUS_C.exists() else {}
        except Exception:
            st = {}
        s = safety.status()
        st.update({"mode": mode, "heartbeat": time.strftime("%Y-%m-%d %H:%M:%S"), "pid": os.getpid(),
                   "checks": s, "load_state": safety.load_state, "vllm_cut": safety.vllm.cut,
                   "vllm_paused": safety.vllm.paused})
        write_json(st, STATUS_C)


def stage_done(name):
    return (TMP / "ck" / f"{name}.done").exists()


def mark(name):
    (TMP / "ck").mkdir(parents=True, exist_ok=True)
    (TMP / "ck" / f"{name}.done").write_text(time.strftime("%Y-%m-%d %H:%M:%S"))


def main():
    mode = sys.argv[1]
    cap = int(sys.argv[sys.argv.index("--workers-cap") + 1]) if "--workers-cap" in sys.argv else None
    safety = guard.Safety()
    log(f"run.py {mode}: pid {os.getpid()}, {PRIORITY}, cores {N_CORES}, budget {BUDGET} threads, max workers {MAX_WORKERS}"
        f"{f', capped at {cap}' if cap else ''}; {safety.vllm.note}")
    st = json.loads(STATUS_C.read_text()) if STATUS_C.exists() else {}
    st.update({"mode": mode, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "state": "running"})
    write_json(st, STATUS_C)
    stop = threading.Event()
    threading.Thread(target=heartbeat_loop, args=(safety, mode, stop), daemon=True).start()
    import stages
    import analysis
    import plots
    try:
        if mode == "partA":
            if not stage_done("A0"):
                safety.wait_ok("A0")
                import prep
                prep.main()
                mark("A0")
            if not stage_done("A1"):
                safety.wait_ok("A1")
                stages.levels(["vader"], "weekly_levels_vader.csv")
                mark("A1")
            if not stage_done("A2"):
                stages.run_gaps("vader", safety, workers_cap=cap)
                mark("A2")
            safety.wait_ok("A3")
            A = analysis.run(["vader"], safety, tag=" (Part A)")
            plots.all_plots(["vader"], A)
            mark("A3A4")
        elif mode == "partB":
            models = ["vader"] + [m for m in ("toxicity", "roberta") if (guard.OUT / "scores" / m / "COMPLETE").exists()]
            log(f"Part B analysis with models {models}")
            if not stage_done("B3"):
                safety.wait_ok("B3")
                stages.levels([m for m in models if m != "vader"], "weekly_levels_tox_roberta.csv")
                mark("B3")
            for m in models[1:]:
                if not stage_done(f"B4_{m}"):
                    stages.run_gaps(m, safety, workers_cap=cap)
                    mark(f"B4_{m}")
            safety.wait_ok("B5")
            A = analysis.run(models, safety, tag=" (Part B)")
            plots.all_plots(models, A)
            mark("B5B6")
        st = json.loads(STATUS_C.read_text())
        st.update({"state": f"{mode} finished", "finished": time.strftime("%Y-%m-%d %H:%M:%S")})
        write_json(st, STATUS_C)
        log(f"run.py {mode}: finished")
    except SystemExit as e:
        log(f"run.py {mode}: stopped: {e}")
        raise
    except Exception:
        log(f"run.py {mode}: ERROR\n{traceback.format_exc()}")
        st = json.loads(STATUS_C.read_text()) if STATUS_C.exists() else {}
        st.update({"state": f"{mode} error", "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        write_json(st, STATUS_C)
        raise
    finally:
        stop.set()


if __name__ == "__main__":
    main()
