"""Modularity runner: M1 full (20 nulls) -> M2 full/s20/s05 (20) -> M1 s20/s05 (20) -> day tables + 3-day windows M1/M2 (5 nulls)
-> odd/even halves M1/M2 (10 nulls, reliability only) -> M3-M5 analysis.

    .venv/Scripts/python.exe -I scripts/modularity/run.py [--check] [--week 2016-06-27]

Checkpoints D:\\SNA_gt\\tmp\\modularity\\{work,windows,m1days,days_meta}; heartbeat D:\\SNA_gt\\tmp\\modularity\\heartbeat.json;
status runs/modularity/status.json (repo). vLLM: one reading at start, every 10 minutes, and at the end; workers cut to 1 if a
reading falls more than 10% below the start reading.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard  # noqa: E402
from guard import TMP, STATUS_C, log, write_json  # noqa: E402

import argparse  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait  # noqa: E402

MAX_WORKERS = 3
MEM_STOP_GIB = 10.0
# Amendment 2026-11-28 01:15 (user-approved, run time only, before any event test): 5 null graphs per week (finished weeks keep
# their 20), 3 per daily window, no odd/even halves; budgets = new estimates (a stage is skipped only past twice its budget).
BUDGET_S = {"M1full": 15 * 60, "M2": 12 * 60, "M1samples": 6 * 60, "daily": 35 * 60, "analysis": 5 * 60}
N_NULL, N_NULL_WIN = 5, 3
STATUS = {"state": "running", "started": time.strftime("%Y-%m-%d %H:%M:%S"), "stages": {}, "workers": MAX_WORKERS, "current": None,
          "outputs": str(guard.OUT), "vllm": [],
          "restart": {"first_launch_started": "2026-11-28 00:43:44", "stopped_at": "2026-11-28 01:15:26",
                      "reason": "user-approved amendment (run time only): 5 nulls per week, 3 per window, no halves",
                      "finished_before_stop": {"M1/full": 31}}}
VL = {"start": None, "pos": None, "last": 0.0, "cut": False}


def weeks():
    return sorted(p.stem for p in Path(r"D:\SNA_gt\tmp\gt2_v4\compact\full").glob("*.parquet"))


def save_status():
    write_json(STATUS, STATUS_C)


def vllm_check(force=False):
    if not force and time.time() - VL["last"] < 600:
        return VL["cut"]
    VL["last"] = time.time()
    m, n, f, pos = guard.vllm_reading(since_pos=VL["pos"])
    VL["pos"] = pos if pos is not None else VL["pos"]
    STATUS["vllm"].append({"time": time.strftime("%H:%M:%S"), "mean_gen_tok_s": m, "n_lines": n, "file": f})
    if VL["start"] is None:
        VL["start"] = m
        log(f"vLLM start reading {m:.1f} tok/s ({n} lines)")
    else:
        drop = VL["start"] == VL["start"] and m == m and m < 0.9 * VL["start"]
        log(f"vLLM reading {m:.1f} tok/s ({n} lines) vs start {VL['start']:.1f}" + (" -> 1 worker" if drop and not VL["cut"] else ""))
        VL["cut"] = VL["cut"] or drop
    save_status()
    return VL["cut"]


def heartbeat(safety, stop):
    while not stop.wait(60):
        try:
            s = safety.status()
            write_json({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "status": STATUS, "checks": s}, TMP / "heartbeat.json")
            log(f"heartbeat: {STATUS['current']}, workers {STATUS['workers']}, RAM free {s['ram_gib']:.1f} GiB, D {s['d_free_gb']:.1f} GB, "
                f"C {s['c_free_pct']:.2f}%, cpu1 {s['cpu1']:.0f}%, checks {'ok' if s['ok'] else 'FAIL: ' + '; '.join(s['fails'])}")
        except Exception as e:
            log(f"heartbeat error {e!r}")


def pool_stage(safety, name, tasks, fn, out_of, init):
    STATUS["current"] = name
    todo = [(k, a) for k, a in tasks if not out_of(k).exists()]
    log(f"{name}: {len(todo)} of {len(tasks)} tasks to do")
    t0, last_check, flagged = time.time(), time.time(), False
    if todo and not safety.wait_ok(name):
        STATUS["stages"][name] = {"state": "paused (checks failed 10 min)"}
        return False
    with ProcessPoolExecutor(max_workers=MAX_WORKERS, initializer=init) as ex:
        running = {}
        while todo or running:
            if time.time() - t0 > 2 * BUDGET_S[name] and not flagged:
                log(f"{name}: past twice its budget; no new tasks (flagged)")
                flagged, todo = True, []
            limit = 1 if vllm_check() else MAX_WORKERS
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
                k, a = todo.pop(0)
                running[ex.submit(fn, *a)] = k
            if not running:
                break
            done, _ = wait(list(running), timeout=30, return_when=FIRST_COMPLETED)
            for f in done:
                k = running.pop(f)
                try:
                    write_json(f.result(), out_of(k))
                except Exception as e:
                    log(f"{name}: {k} failed: {e!r}")
    missing = [k for k, _ in tasks if not out_of(k).exists()]
    STATUS["stages"][name] = {"state": "done" if not missing else ("skipped past 2x budget" if flagged else "incomplete"),
                              "n_missing": len(missing), "missing": [str(m) for m in missing[:10]], "seconds": round(time.time() - t0)}
    log(f"{name}: {STATUS['stages'][name]['state']}; {len(missing)} missing; {time.time() - t0:.0f} s")
    save_status()
    return not missing


def wpath(k):
    return TMP / "work" / k[0] / k[2] / f"{k[1]}.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--week", default=None)
    a = ap.parse_args()
    if a.week:
        import modlib
        for s in ("M1", "M2"):
            t0 = time.time()
            r = modlib.week_cell(s, a.week, "full", 3)
            r.pop("nulls", None)
            print(s, json.dumps(r, default=float)[:900], f"{time.time() - t0:.1f} s")
        return 0
    safety = guard.Safety()
    if a.check:
        print(json.dumps(safety.status(), indent=1), guard.vllm_reading()[:3])
        return 0
    log(f"=== modularity start ({guard.PRIORITY}; Governor dir {guard.GOVERNOR_DIR})")
    vllm_check(force=True)
    stop = threading.Event()
    threading.Thread(target=heartbeat, args=(safety, stop), daemon=True).start()
    try:
        import modlib
        W = weeks()
        init = modlib.init_worker
        pool_stage(safety, "M1full", [(("M1", w, "full"), ("M1", w, "full", N_NULL)) for w in W], modlib.week_cell, wpath, init)
        pool_stage(safety, "M2", [(("M2", w, t), ("M2", w, t, N_NULL)) for t in ("full", "s20", "s05") for w in W], modlib.week_cell, wpath, init)
        pool_stage(safety, "M1samples", [(("M1", w, t), ("M1", w, t, N_NULL)) for t in ("s20", "s05") for w in W], modlib.week_cell, wpath, init)
        # daily
        t3 = time.time()
        STATUS["current"] = "daily"
        import pandas as pd
        import pyarrow.parquet as pq
        BUDGET_S["daily_days"] = BUDGET_S["daily"]
        pool_stage(safety, "daily_days", [(w, (w,)) for w in W], modlib.m1_day_table, lambda k: TMP / "days_meta" / f"{k}.json", init)
        day_week = {}
        for w in W:
            for root in (modlib.M1DAYS, modlib.V2DAYS):
                f = root / f"{w}.parquet"
                if f.exists():
                    for d in pd.unique(pq.read_table(f, columns=["day"]).column("day").to_pandas()):
                        day_week.setdefault(d, set()).add(w)
        days = sorted(day_week)
        centers = days[1:-1]
        wt = []
        for s in ("M2", "M1"):
            for c in centers:
                ct = pd.Timestamp(c)
                need = sorted(set().union(*[day_week.get((ct + pd.Timedelta(days=k)).strftime("%Y-%m-%d"), set()) for k in (-1, 0, 1)]))
                wt.append(((s, c), (s, c, need, N_NULL_WIN)))
        STATUS["days"] = {"first": days[0], "last": days[-1], "n_windows": len(centers)}
        pool_stage(safety, "daily", wt, modlib.window_cell, lambda k: TMP / "windows" / k[0] / f"{k[1]}.json", init)
        STATUS["stages"]["daily_total_seconds"] = round(time.time() - t3)
        STATUS["current"] = "analysis"
        t5 = time.time()
        if safety.wait_ok("analysis"):
            import modanalysis
            try:
                modanalysis.run_analysis(safety)
                el = time.time() - t5
                STATUS["stages"]["analysis"] = {"state": "done" + (" (flag: past 2x budget)" if el > 2 * BUDGET_S["analysis"] else ""),
                                                "seconds": round(el)}
            except SystemExit:
                raise
            except Exception:
                import traceback
                log("analysis failed\n" + traceback.format_exc())
                STATUS["stages"]["analysis"] = {"state": "failed"}
        else:
            STATUS["stages"]["analysis"] = {"state": "paused (checks failed 10 min)"}
    except SystemExit as e:
        STATUS["stopped"] = str(e)
        log(f"stopped: {e}")
    vllm_check(force=True)
    STATUS["vllm_cut_to_1"] = VL["cut"]
    st = [v for v in STATUS["stages"].values() if isinstance(v, dict) and "state" in v]
    STATUS["state"] = "ok" if "stopped" not in STATUS and st and all(v["state"].startswith("done") for v in st) else "incomplete"
    STATUS["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    STATUS["current"] = None
    save_status()
    stop.set()
    log(f"=== modularity end: {json.dumps(STATUS['stages'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
