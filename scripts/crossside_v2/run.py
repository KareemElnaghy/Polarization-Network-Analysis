"""Cross-side v2 runner: D1/D2 weekly cells (full, s20, s05, odd, even, s20r), D3 day tables and 3-day windows, D4/D5 analysis.

    .venv/Scripts/python.exe -I scripts/crossside_v2/run.py [--check] [--week 2016-06-27]

Checkpoints D:\\SNA_gt\\tmp\\crossside_v2\\{work,windows,days}; heartbeat D:\\SNA_gt\\tmp\\crossside_v2\\heartbeat.json;
status runs/crossside_v2/status.json (repo). GT1 on 3-day windows runs only if the weekly GT1-like series (GT1's code on the
participants of the labelled replies) has Spearman >= 0.8 with gt1_excess over the 51 full weeks (rule fixed before the run).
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
BUDGET_S = {"D1D2": 15 * 60, "D3": 10 * 60, "D4D5": 10 * 60}
TAGS = ["full", "s20", "s05", "odd", "even", "s20r"]
GT1_GATE = 0.8
STATUS = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "stages": {}, "workers": MAX_WORKERS, "current": None, "outputs": str(guard.OUT)}


def weeks():
    return sorted(p.stem for p in Path(r"D:\SNA_gt\tmp\gt2_v4\compact\full").glob("*.parquet"))


def save_status():
    write_json(STATUS, STATUS_C)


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
    """tasks: list of (key, args); results written to out_of(key) as JSON (skipped if present)."""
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
            if time.time() - t0 > 2 * BUDGET_S[name.split(":")[0]] and not flagged:
                log(f"{name}: past twice its budget; no new tasks (flagged)")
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
                              "missing": missing[:20], "n_missing": len(missing), "seconds": round(time.time() - t0)}
    log(f"{name}: {STATUS['stages'][name]['state']}; {len(missing)} missing; {time.time() - t0:.0f} s")
    save_status()
    return not missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--week", default=None)
    a = ap.parse_args()
    if a.week:
        import v2lib
        t0 = time.time()
        r = v2lib.week_cell(a.week, "full")
        print(json.dumps({k: v for k, v in r.items() if k != "series"}, default=float))
        for null, ser in r["series"].items():
            ser = {"gt1_like": ser} if null == "gt1_like" else ser
            print(null, json.dumps({k: {q: round(v[q], 4) for q in ("real", "null_mean", "excess", "z")} for k, v in ser.items()}))
        print(f"{time.time() - t0:.1f} s")
        return 0
    safety = guard.Safety()
    if a.check:
        print(json.dumps(safety.status(), indent=1), safety.vllm.note, guard.vllm_reading()[:3])
        return 0
    v0 = guard.vllm_reading()
    STATUS["vllm_start"] = {"mean_gen_tok_s": v0[0], "n_lines": v0[1], "file": v0[2], "basis": "last ~400 KB of the log before start"}
    log(f"=== crossside_v2 start ({guard.PRIORITY}; Governor dir {guard.GOVERNOR_DIR}); vLLM start reading {v0[0]:.1f} tok/s over {v0[1]} lines")
    stop = threading.Event()
    threading.Thread(target=heartbeat, args=(safety, stop), daemon=True).start()
    try:
        import v2lib
        tasks = [((t, w), (w, t)) for t in TAGS for w in weeks()]
        pool_stage(safety, "D1D2", tasks, v2lib.week_cell, lambda k: TMP / "work" / k[0] / f"{k[1]}.json", v2lib.init_worker)
        # GT1 gate
        import v2analysis
        wl = v2analysis.load_weekly()
        rho = v2analysis.gt1_gate(wl, v2analysis.context()[2])
        gt1_daily = rho >= GT1_GATE
        STATUS["gt1_gate"] = {"spearman_weekly_gt1_like_vs_gt1_excess": rho, "threshold": GT1_GATE, "gt1_on_windows": gt1_daily}
        log(f"GT1 gate: weekly Spearman {rho:.3f} -> GT1 on 3-day windows: {gt1_daily}")
        # D3: day tables, then windows
        t3 = time.time()
        pool_stage(safety, "D3:days", [(w, (w,)) for w in weeks()], v2lib.day_table, lambda k: TMP / "days_meta" / f"{k}.json",
                   v2lib.init_worker)
        import pandas as pd
        import pyarrow.parquet as pq
        day_week = {}
        for w in weeks():
            f = v2lib.DAYS / f"{w}.parquet"
            if f.exists():
                for d in pd.unique(pq.read_table(f, columns=["day"]).column("day").to_pandas()):
                    day_week.setdefault(d, set()).add(w)
        days = sorted(day_week)
        centers = days[1:-1]
        wtasks = []
        for c in centers:
            ct = pd.Timestamp(c)
            nb = [(ct + pd.Timedelta(days=k)).strftime("%Y-%m-%d") for k in (-1, 0, 1)]
            need = sorted(set().union(*[day_week.get(d, set()) for d in nb]))
            wtasks.append((c, (c, need, gt1_daily)))
        STATUS["days"] = {"first": days[0], "last": days[-1], "n_days": len(days), "n_windows": len(centers)}
        pool_stage(safety, "D3:windows", wtasks, v2lib.window_cell, lambda k: TMP / "windows" / f"{k}.json", v2lib.init_worker)
        STATUS["stages"]["D3"] = {"seconds": round(time.time() - t3)}
        # D4/D5
        STATUS["current"] = "D4D5"
        t4 = time.time()
        if safety.wait_ok("D4D5"):
            try:
                v2analysis.run_all_analysis(safety, gt1_daily, None)
                el = time.time() - t4
                STATUS["stages"]["D4D5"] = {"state": "done" + (" (flag: past 2x budget)" if el > 2 * BUDGET_S["D4D5"] else ""), "seconds": round(el)}
            except SystemExit:
                raise
            except Exception:
                import traceback
                log("D4D5 failed\n" + traceback.format_exc())
                STATUS["stages"]["D4D5"] = {"state": "failed", "seconds": round(time.time() - t4)}
        else:
            STATUS["stages"]["D4D5"] = {"state": "paused (checks failed 10 min)"}
    except SystemExit as e:
        STATUS["stopped"] = str(e)
        log(f"stopped: {e}")
    v1 = guard.vllm_reading(since_pos=v0[3])
    STATUS["vllm_end"] = {"mean_gen_tok_s": v1[0], "n_lines": v1[1], "file": v1[2], "basis": "lines appended during the run (else last ~400 KB)"}
    STATUS["vllm_watch_cut_to_1"] = bool(safety.vllm.cut)
    STATUS["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    STATUS["current"] = None
    save_status()
    stop.set()
    log(f"vLLM end reading {v1[0]:.1f} tok/s over {v1[1]} lines")
    log(f"=== crossside_v2 end: {json.dumps(STATUS['stages'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
