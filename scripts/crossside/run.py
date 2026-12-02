"""Cross-side reply share job: C0 readout, C1/C2 compute (full, 20%, 5%, odd/even halves), C3/C4 analysis and plots.

    .venv/Scripts/python.exe -I scripts/crossside/run.py [--check] [--week 2016-06-27]

Checkpoints D:\\SNA_gt\\tmp\\crossside\\work\\<tag>\\<week>.json (re-running skips them); heartbeat
D:\\SNA_gt\\tmp\\crossside\\heartbeat.json and the log every minute; status runs/crossside/status.json (repo).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard  # noqa: E402
from guard import ROOT, TMP, STATUS_C, log, write_json  # noqa: E402

import argparse  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait  # noqa: E402

MAX_WORKERS = 3
MEM_STOP_GIB = 10.0
BUDGET_S = {"C0": 5 * 60, "C1C2": 10 * 60, "C3C4": 10 * 60}
TAGS = ["full", "s20", "s05", "odd", "even"]
STATUS = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "stages": {}, "workers": MAX_WORKERS, "current": None,
          "outputs": str(guard.OUT)}


def weeks():
    return sorted(p.stem for p in Path(r"D:\SNA_gt\tmp\gt2_v4\compact\full").glob("*.parquet"))


def save_status():
    write_json(STATUS, STATUS_C)


def heartbeat(safety, stop):
    while not stop.wait(60):
        try:
            s = safety.status()
            write_json({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "status": STATUS, "checks": s, "mem_gib": safety.mem_gib()},
                       TMP / "heartbeat.json")
            log(f"heartbeat: {STATUS['current']}, workers {STATUS['workers']}, RAM free {s['ram_gib']:.1f} GiB, D {s['d_free_gb']:.1f} GB, "
                f"C {s['c_free_pct']:.2f}%, cpu1 {s['cpu1']:.0f}%, checks {'ok' if s['ok'] else 'FAIL: ' + '; '.join(s['fails'])}")
        except Exception as e:
            log(f"heartbeat error {e!r}")


def compute(safety):
    import cslib
    name = "C1C2"
    STATUS["current"] = name
    todo = [(t, w) for t in TAGS for w in weeks() if not (TMP / "work" / t / f"{w}.json").exists()]
    log(f"{name}: {len(todo)} cells to do")
    t0, last_check, flagged = time.time(), time.time(), False
    if todo and not safety.wait_ok(name):
        STATUS["stages"][name] = {"state": "paused (checks failed 10 min)"}
        return
    with ProcessPoolExecutor(max_workers=MAX_WORKERS, initializer=cslib.init_worker) as ex:
        running = {}
        while todo or running:
            if time.time() - t0 > 2 * BUDGET_S[name] and not flagged:
                log(f"{name}: past twice its budget; no new cells (flagged)")
                flagged, todo = True, []
            limit = 1 if safety.vllm.poll() else MAX_WORKERS
            STATUS["workers"] = limit
            if time.time() - last_check > 120:
                last_check = time.time()
                if not safety.wait_ok(name):
                    todo = []
            while todo and len(running) < limit and safety.mem_gib() < MEM_STOP_GIB:
                if not safety.status()["ok"]:
                    if not safety.wait_ok(name):
                        todo = []
                    break
                t, w = todo.pop(0)
                running[ex.submit(cslib.cell, w, t)] = (t, w)
            if not running:
                break
            done, _ = wait(list(running), timeout=30, return_when=FIRST_COMPLETED)
            for f in done:
                t, w = running.pop(f)
                try:
                    write_json(f.result(), TMP / "work" / t / f"{w}.json")
                except Exception as e:
                    log(f"{name}: {t} {w} failed: {e!r}")
    missing = {t: [w for w in weeks() if not (TMP / "work" / t / f"{w}.json").exists()] for t in TAGS}
    nmiss = sum(len(v) for v in missing.values())
    STATUS["stages"][name] = {"state": "done" if not nmiss else ("skipped past 2x budget" if flagged else "incomplete"),
                              "missing": {k: v for k, v in missing.items() if v}, "seconds": round(time.time() - t0)}
    log(f"{name}: {STATUS['stages'][name]['state']}; {nmiss} cells missing; {time.time() - t0:.0f} s")
    save_status()


def in_process(safety, name, fn):
    STATUS["current"] = name
    t0 = time.time()
    if not safety.wait_ok(name):
        STATUS["stages"][name] = {"state": "paused (checks failed 10 min)"}
        return
    try:
        fn(safety)
        el = time.time() - t0
        STATUS["stages"][name] = {"state": "done" + (" (flag: past twice its budget)" if el > 2 * BUDGET_S[name] else ""),
                                  "seconds": round(el)}
    except SystemExit:
        raise
    except Exception:
        import traceback
        log(f"{name} failed\n{traceback.format_exc()}")
        STATUS["stages"][name] = {"state": "failed", "seconds": round(time.time() - t0)}
    save_status()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--week", default=None, help="dry run of one full-data cell (printed, not saved)")
    a = ap.parse_args()
    if a.week:
        import cslib
        t0 = time.time()
        r = cslib.cell(a.week, "full")
        print(json.dumps({k: r[k] for k in r if k != "series"}, indent=1, default=float))
        print(json.dumps({k: {q: round(v[q], 5) if isinstance(v[q], float) else v[q] for q in ("real", "null_mean", "excess", "z")}
                          for k, v in r["series"].items()}, indent=1))
        print(f"{time.time() - t0:.1f} s")
        return 0
    safety = guard.Safety()
    if a.check:
        print(json.dumps(safety.status(), indent=1), safety.vllm.note)
        return 0
    log(f"=== crossside run start ({guard.PRIORITY}; Governor dir {guard.GOVERNOR_DIR}); {safety.vllm.note}")
    stop = threading.Event()
    threading.Thread(target=heartbeat, args=(safety, stop), daemon=True).start()
    try:
        import csanalysis
        in_process(safety, "C0", csanalysis.run_c0)
        compute(safety)
        in_process(safety, "C3C4", csanalysis.run_c3c4)
    except SystemExit as e:
        STATUS["stopped"] = str(e)
        log(f"stopped: {e}")
    STATUS["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    STATUS["current"] = None
    save_status()
    stop.set()
    log(f"=== crossside run end: {json.dumps(STATUS['stages'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
