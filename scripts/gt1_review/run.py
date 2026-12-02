"""GT1 review runner: Step 2 (thread-weighted variants: full, then 20%, then 5%) and Step 3 (analysis).

    .venv/Scripts/python.exe -I scripts/gt1_review/run.py [--selftest] [--check] [--n-perm 200]

Checkpoints: runs/gt1_review/work/<sample>/<week>.json (re-running skips them). Heartbeat: runs/gt1_review/heartbeat.json
and logs/gt1_review.log every minute. Status: runs/gt1_review/status.json.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard  # noqa: E402
from guard import ROOT, RUNS, STATUS_C, log, write_json  # noqa: E402

import argparse  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait  # noqa: E402

MAX_WORKERS = 6
MEM_STOP_GIB = 10.0
BUDGET_S = {"step2_full": 15 * 60, "step2_0.2": 8 * 60, "step2_0.05": 8 * 60, "step3": 10 * 60}
STATUS = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": {}, "workers": MAX_WORKERS, "current": None}


def weeks():
    return sorted(p.name.split("=", 1)[1] for p in (ROOT / "data/processed/thread_user").glob("week=*"))


def heartbeat(safety, stop):
    while not stop.wait(60):
        try:
            s = safety.status()
            hb = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "status": STATUS, "checks": s, "mem_gib": safety.mem_gib()}
            write_json(hb, RUNS / "heartbeat.json")
            log(f"heartbeat: step {STATUS['current']}, workers {STATUS['workers']}, mem {hb['mem_gib']:.2f} GiB, "
                f"RAM free {s['ram_gib']:.1f} GiB, disk {s['disk_gb']:.1f} GB ({s['disk_pct']:.1f}%), cpu1 {s['cpu1']:.0f}%, "
                f"checks {'ok' if s['ok'] else 'FAIL: ' + '; '.join(s['fails'])}")
        except Exception as e:
            log(f"heartbeat error {e!r}")


def step2(safety, sample, n_perm):
    import variants
    name = f"step2_{sample}"
    STATUS["current"] = name
    out_dir = RUNS / "work" / sample
    out_dir.mkdir(parents=True, exist_ok=True)
    todo = [w for w in weeks() if not (out_dir / f"{w}.json").exists()]
    log(f"{name}: {len(todo)} weeks to do (n_perm {n_perm})")
    t0, last_check = time.time(), 0.0
    STATUS["steps"][name] = {"state": "running", "todo": len(todo)}
    if not todo:
        STATUS["steps"][name] = {"state": "done (from checkpoints)"}
        return True
    if not safety.wait_ok(name):
        STATUS["steps"][name] = {"state": "paused: checks failed for 10 min"}
        return False
    flagged = False
    with ProcessPoolExecutor(max_workers=MAX_WORKERS, initializer=variants.init_worker) as ex:
        running = {}
        while todo or running:
            el = time.time() - t0
            if el > 2 * BUDGET_S[name] and not flagged:
                log(f"{name}: past twice its budget ({BUDGET_S[name]} s); not starting more weeks (flagged)")
                flagged = True
                todo = []
            limit = 3 if safety.vllm.poll() else MAX_WORKERS
            STATUS["workers"] = limit
            if time.time() - last_check > 120:
                last_check = time.time()
                if not safety.wait_ok(name):
                    log(f"{name}: pausing; letting {len(running)} running weeks finish")
                    todo = []
                    STATUS["steps"][name] = {"state": "paused: checks failed for 10 min"}
            while todo and len(running) < limit:
                if safety.mem_gib() > MEM_STOP_GIB:
                    break
                s = safety.status()
                if not s["ok"]:
                    if not safety.wait_ok(name):
                        todo = []
                        STATUS["steps"][name] = {"state": "paused: checks failed for 10 min"}
                    break
                w = todo.pop(0)
                running[ex.submit(variants.cell, w, sample, n_perm)] = w
            if not running:
                break
            done, _ = wait(list(running), timeout=30, return_when=FIRST_COMPLETED)
            for f in done:
                w = running.pop(f)
                try:
                    write_json(f.result(), out_dir / f"{w}.json")
                except Exception as e:
                    log(f"{name}: week {w} failed: {e!r}")
    left = [w for w in weeks() if not (out_dir / f"{w}.json").exists()]
    state = "done" if not left else ("skipped past 2x budget" if flagged else STATUS["steps"][name].get("state", "incomplete"))
    STATUS["steps"][name] = {"state": state, "missing_weeks": left, "seconds": round(time.time() - t0)}
    log(f"{name}: {state}; {len(left)} weeks missing; {time.time() - t0:.0f} s")
    write_json(STATUS, STATUS_C)
    return not left


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--n-perm", type=int, default=200)
    a = ap.parse_args()
    if a.selftest:
        import variants
        print(json.dumps(variants.selftest(), indent=1))
        return 0
    safety = guard.Safety()
    if a.check:
        print(json.dumps(safety.status(), indent=1), "\n", safety.vllm.note)
        return 0
    log(f"=== gt1_review run start (priority {guard.PRIORITY}); {safety.vllm.note}")
    stop = threading.Event()
    threading.Thread(target=heartbeat, args=(safety, stop), daemon=True).start()
    full_ok = step2(safety, "full", a.n_perm)
    for s in ("0.2", "0.05"):
        step2(safety, s, a.n_perm)
    STATUS["current"] = "step3"
    if (RUNS / "work" / "full").exists() and any((RUNS / "work" / "full").glob("*.json")):
        if safety.wait_ok("step3"):
            import analyze
            t0 = time.time()
            try:
                STATUS["steps"]["step3"] = {"state": "done", **analyze.run(safety), "seconds": round(time.time() - t0),
                                            "full_complete": full_ok}
            except Exception:
                import traceback
                log("step3 failed\n" + traceback.format_exc())
                STATUS["steps"]["step3"] = {"state": "failed"}
        else:
            STATUS["steps"]["step3"] = {"state": "paused: checks failed for 10 min"}
    else:
        STATUS["steps"]["step3"] = {"state": "not run: no full-data cells"}
    STATUS["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_json(STATUS, STATUS_C)
    stop.set()
    log(f"=== gt1_review run end: {json.dumps(STATUS['steps'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
