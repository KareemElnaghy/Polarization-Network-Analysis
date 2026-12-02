"""Within-thread robustness check for GT2 v3. Resumable; per-week checkpoints in runs/gt2_v3_thread/weeks/<tag>/.

    .venv/Scripts/python.exe -I scripts/gt2_v3_thread/run.py --pilot   # 3 pilot weeks + pilot_report.md (foreground)
    .venv/Scripts/python.exe -I scripts/gt2_v3_thread/run.py           # full 53 weeks, then s20 (+ word drivers), outputs
    .venv/Scripts/python.exe -I scripts/gt2_v3_thread/run.py --report  # only rebuild outputs from checkpoints

Started detached by scripts/gt2_v3_thread/launch.py (log logs/gt2_v3_thread.log, heartbeat each minute).
Max 6 workers, BELOW_NORMAL priority, runs/PAUSE_ALL + Governor + 12 GB total-RSS stop + free RAM/disk check.
"""
from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (str(ROOT), str(HERE), str(ROOT / "scripts" / "gt2_v3")):
    if p not in sys.path:
        sys.path.insert(0, p)

import datetime as dt  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

import gt2lib as G  # noqa: E402
import thlib as T  # noqa: E402

RES = ROOT / "results" / "gt2_v3_thread"
RUNS = ROOT / "runs"
RUN = RUNS / "gt2_v3_thread"
WEEKDIR = RUN / "weeks"
MAIN_RUN = RUNS / "gt2_v3"
MAIN_RES = ROOT / "results" / "gt2_v3"
LABELS = ROOT / "data" / "processed" / "labels"
EDGES = {"full": ROOT / "data/processed/edges_clean", "s20": ROOT / "data/processed/edges_sampled/rate=0.2"}
DICT = ROOT / "data/external/simchon_osf/final_dict.csv"
MAXW = 6
MEM_STOP_GB = 12.0
# "Wednesday 14:00 Cairo": the brief arrived Thu 2026-11-26, so the next Wednesday, 2026-12-02 14:00 (UTC+2).
SAMPLE_DEADLINE = dt.datetime(2026, 12, 2, 12, 0, tzinfo=dt.timezone.utc)
PILOT_FIXED = ["2016-09-26", "2016-11-07"]
GOV = None
STATE = {"stage": "init", "done": 0, "total": 0, "running": [], "notes": [], "failed": [], "pause": ""}


def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def note(msg: str) -> None:
    STATE["notes"].append(msg)
    log("NOTE: " + msg)


def total_rss_gb() -> float:
    import psutil
    me = psutil.Process()
    tot = me.memory_info().rss
    for c in me.children(recursive=True):
        try:
            tot += c.memory_info().rss
        except Exception:
            pass
    return tot / 1e9


def resources_ok() -> str:
    import psutil
    if (RUNS / "PAUSE_ALL").exists():
        return "runs/PAUSE_ALL exists"
    ram = psutil.virtual_memory().available / 2**30
    disk = shutil.disk_usage(ROOT).free / 2**30
    if ram <= 8:
        return f"free RAM {ram:.1f} GB <= 8"
    if disk <= 25:
        return f"free disk {disk:.1f} GB <= 25"
    if total_rss_gb() > MEM_STOP_GB:
        return f"job RSS above {MEM_STOP_GB} GB"
    return ""


def limit() -> int:
    lim = MAXW
    try:
        lim = max(0, min(MAXW, int((RUN / "workers.txt").read_text().strip())))
    except Exception:
        pass
    if GOV is not None:
        try:
            lim = min(lim, GOV.allowed(MAXW))
        except Exception:
            pass
    return lim


def heartbeat_loop(stop: threading.Event) -> None:
    while not stop.wait(60):
        try:
            log(f"HEARTBEAT stage={STATE['stage']} done={STATE['done']}/{STATE['total']} running={STATE['running']} "
                f"rss={total_rss_gb():.2f}GB limit={limit()} pause='{STATE['pause']}'")
            G.write_json_atomic({**STATE, "t": time.time(), "pid": os.getpid()}, RUN / "status.json")
        except Exception:
            pass


def make_pool(n):
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            if not k32.GetConsoleWindow():
                k32.AllocConsole()
                h = k32.GetConsoleWindow()
                if h:
                    ctypes.windll.user32.ShowWindow(h, 0)
        except Exception:
            pass
    return ProcessPoolExecutor(max_workers=n, mp_context=mp.get_context("spawn"), initializer=T.belownormal,
                               max_tasks_per_child=1)


def run_tasks(stage: str, tasks: list[dict]) -> None:
    from concurrent.futures import FIRST_COMPLETED, wait
    from concurrent.futures.process import BrokenProcessPool
    STATE.update(stage=stage, done=0, total=len(tasks))
    log(f"STAGE {stage}: {len(tasks)} weeks to do")
    pending, futs, attempts = list(tasks), {}, {}
    ex = make_pool(MAXW)
    waited_since = None
    try:
        while pending or futs:
            lim = limit()
            why = resources_ok() if pending else ""
            STATE["pause"] = why or ("worker limit 0" if lim == 0 else "")
            if pending and not why and len(futs) < lim:
                waited_since = None
                t = pending.pop(0)
                futs[ex.submit(T.analyse_week, t)] = t
                STATE["running"] = [x["week"] for x in futs.values()]
                continue
            if why and not futs:
                if "PAUSE_ALL" not in why and "Governor" not in why:
                    waited_since = waited_since or time.time()
                    if time.time() - waited_since > 300 and "RSS" not in why:
                        note(f"waited 5 min for resources ({why}); still waiting before the next week")
                        waited_since = time.time()
                time.sleep(10)
                continue
            if not futs:
                time.sleep(5)
                continue
            done, _ = wait(list(futs), timeout=5, return_when=FIRST_COMPLETED)
            broken = False
            for f in done:
                t = futs.pop(f)
                try:
                    r = f.result()
                    STATE["done"] += 1
                    log(f"done {stage}:{t['week']} in {r.get('seconds')} s (peak {r.get('peak_gb')} GB)")
                except Exception as e:
                    broken |= isinstance(e, BrokenProcessPool)
                    k = t["week"]
                    attempts[k] = attempts.get(k, 0) + 1
                    log(f"ERROR {stage}:{k}: {type(e).__name__}: {e}\n" + "".join(traceback.format_exception(e))[-2000:])
                    if attempts[k] < 3:
                        pending.insert(0, t)
                    else:
                        STATE["failed"].append(f"{stage}:{k}")
                        log(f"FAILED {stage}:{k} after 3 attempts; carrying on")
            STATE["running"] = [x["week"] for x in futs.values()]
            if broken:
                for t in futs.values():
                    pending.insert(0, t)
                futs.clear()
                ex.shutdown(wait=False, cancel_futures=True)
                ex = make_pool(MAXW)
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    log(f"STAGE {stage} finished")


# ------------------------------------------------------------------ inputs
def inputs() -> dict:
    import pandas as pd
    info = {}
    lab_path = LABELS / "venue=shared" / "set=main.parquet"
    heavy_path = LABELS / "heavy_posters.parquet"
    lab = pd.read_parquet(lab_path, columns=["author", "side"])  # raises if unreadable
    pd.read_parquet(heavy_path)
    info.update(labels_path=str(lab_path), heavy_path=str(heavy_path), n_labelled=len(lab))
    info["weeks"] = sorted(p.name[5:] for p in EDGES["full"].glob("week=*"))
    info["counts"] = json.loads((MAIN_RUN / "week_counts.json").read_text())
    words = pd.read_csv(DICT, dtype=str)["word"].dropna().astype(str).str.strip()
    info["dict_words"] = [w for w in words if w]
    shards = MAIN_RUN / "shards"
    if not (shards / "venue").exists():
        raise RuntimeError("main run compact shards missing")
    info["shard_root"] = str(shards)
    # measures the main run produced
    wk = pd.read_csv(MAIN_RES / "weekly.csv", nrows=2)
    info["measures"] = [m for m in G.MEASURES if f"{m}_gap" in wk.columns]
    return info


def job(info, tag, w, word_drivers=False):
    return {"week": w, "tag": tag, "out_dir": str(WEEKDIR / tag), "measures": info["measures"],
            "dict_words": info["dict_words"], "labels_path": info["labels_path"], "heavy_path": info["heavy_path"],
            "edge_path": str(EDGES[tag] / f"week={w}" / "part.parquet"), "shard_root": info["shard_root"],
            "word_drivers": word_drivers}


def done(tag, w, measures, word_drivers=False):
    d = WEEKDIR / tag
    ok = (d / f"{w}.base.json").exists() and all((d / f"{w}.{m}.json").exists() for m in measures)
    if word_drivers:
        ok = ok and (d / f"{w}.words_num.npy").exists()
    return ok


def pilot_weeks(info):
    weeks = info["weeks"]
    inner = weeks[1:-1]
    vals = sorted(info["counts"][w]["venue"] for w in inner)
    med = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2
    cand = sorted((w for w in inner if w not in PILOT_FIXED), key=lambda w: abs(info["counts"][w]["venue"] - med))
    return [cand[0]] + PILOT_FIXED, med


def load(tag, w, m):
    f = WEEKDIR / tag / f"{w}.{m}.json"
    return json.loads(f.read_text()) if f.exists() else None


# ------------------------------------------------------------------ pilot
def pilot(info):
    pw, med = pilot_weeks(info)
    tasks = [job(info, "full", w) for w in pw if not done("full", w, info["measures"])]
    run_tasks("pilot", tasks)
    import pandas as pd
    main = pd.read_csv(MAIN_RES / "weekly.csv").set_index("week_start")
    L = ["# Pilot: within-thread GT2 v3", "",
         f"Weeks: {pw[0]} (venue edge count nearest the median, {med:,.0f}), {pw[1]}, {pw[2]}.", "",
         "`plain` = the ordinary (not demeaned) gap computed by this code on the same unit: it must equal the main "
         "run's gap. `within` = thread-demeaned gap; the shuffled-label null mean should be near 0 (relative to the null sd).", "",
         "| week | measure | main gap | plain gap (check) | within gap | null mean | null sd | null mean / null sd | z | threads | replies | min type n | sec |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    checks = {}
    for w in pw:
        b = json.loads((WEEKDIR / "full" / f"{w}.base.json").read_text())
        for m in info["measures"]:
            r = load("full", w, m)
            mg = main.loc[w, f"{m}_gap"]
            eq = abs(r["plain_gap_check"] - mg) <= 1e-9 * max(1, abs(mg)) + 1e-12
            nz = abs(r["null_mean"]) / r["null_sd"] if r["null_sd"] else float("nan")
            checks[f"{w}:{m}"] = {"plain_equals_main": bool(eq), "null_mean_over_sd": nz}
            L.append(f"| {w} | {m} | {mg:.4g} | {r['plain_gap_check']:.4g} ({'OK' if eq else 'DIFFERS'}) | {r['gap']:.4g} | "
                     f"{r['null_mean']:.3g} | {r['null_sd']:.3g} | {nz:.2f} | {r['z']:+.2f} | {r['n_threads']:,} | "
                     f"{r['n_replies']:,} | {min(r['n_LL'], r['n_LR'], r['n_RL'], r['n_RR']):,} | {b['seconds']} |")
    ok_eq = all(c["plain_equals_main"] for c in checks.values())
    ok_null = all(c["null_mean_over_sd"] < 0.5 for c in checks.values())
    L += ["", f"- plain gap equals the main run in every pilot week and measure: **{ok_eq}**",
          f"- shuffled-label null mean within 0.5 null sd of 0 everywhere: **{ok_null}** "
          f"(max {max(c['null_mean_over_sd'] for c in checks.values()):.2f})", ""]
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "pilot_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    G.write_json_atomic({"weeks": pw, "checks": checks, "ok_eq": ok_eq, "ok_null": ok_null}, RUN / "pilot_checks.json")
    log("\n".join(L))
    return ok_eq


# ------------------------------------------------------------------ main pipeline
def pipeline(info):
    ms = info["measures"]
    if not pilot(info):
        note("pilot: plain gap differs from the main run; continuing, but see pilot_report.md")
    tasks = [job(info, "full", w) for w in info["weeks"] if not done("full", w, ms)]
    run_tasks("full", tasks)
    now = dt.datetime.now(dt.timezone.utc)
    if now < SAMPLE_DEADLINE:
        tasks = [job(info, "s20", w, word_drivers="dict" in ms) for w in info["weeks"]
                 if not done("s20", w, ms, "dict" in ms)]
        run_tasks("s20", tasks)
        G.write_json_atomic({"s20": "ran", "at": now.isoformat()}, RUN / "sample_decision.json")
    else:
        note(f"full run finished after the deadline {SAMPLE_DEADLINE.isoformat()}; 20% samples skipped")
        G.write_json_atomic({"s20": "skipped (deadline)", "at": now.isoformat()}, RUN / "sample_decision.json")
    import report
    report.build()


def main():
    import argparse
    global GOV
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    T.belownormal()
    for d in (RES, RUN, WEEKDIR):
        d.mkdir(parents=True, exist_ok=True)
    if a.report:
        import report
        report.build()
        return 0
    lock = RUN / "lock"
    if lock.exists() and not a.pilot:
        import psutil
        try:
            pid = int(lock.read_text().strip() or 0)
            if pid and pid != os.getpid() and psutil.pid_exists(pid) and "python" in psutil.Process(pid).name().lower():
                log(f"another run.py active (pid {pid}); exiting")
                return 3
        except Exception:
            pass
    if not a.pilot:
        lock.write_text(str(os.getpid()))
    log(f"gt2_v3_thread run.py start pid={os.getpid()} args={vars(a)}")
    try:
        info = inputs()
    except Exception as e:
        (RES / "STOPPED.md").write_text(f"# Stopped\n\nThe main run's compact data or labels could not be read: "
                                        f"{type(e).__name__}: {e}\n", encoding="utf-8")
        log("STOPPED: inputs unreadable: " + repr(e))
        return 2
    log(f"measures (as in the main run): {info['measures']}; weeks {len(info['weeks'])}; dictionary entries {len(info['dict_words'])}")
    try:
        import yaml
        from src.prep_jobs.governor import Governor
        guard = yaml.safe_load((ROOT / "config/prep_jobs.yaml").read_text(encoding="utf-8"))["load_guard"]
        GOV = Governor(guard, RUN, RUNS, RUN)
        GOV.start()
        log("Governor loaded")
    except Exception as e:
        note(f"Governor not loaded ({type(e).__name__}: {e}); using PAUSE_ALL, RAM/disk checks and the RSS stop")
    stop = threading.Event()
    threading.Thread(target=heartbeat_loop, args=(stop,), daemon=True).start()
    try:
        if a.pilot:
            return 0 if pilot(info) else 4
        pipeline(info)
        STATE["stage"] = "done"
        return 0
    except Exception as e:
        STATE["stage"] = "failed"
        log("FATAL " + "".join(traceback.format_exception(e)))
        return 1
    finally:
        stop.set()
        G.write_json_atomic({**STATE, "t": time.time()}, RUN / "status.json")
        G.write_json_atomic({"notes": STATE["notes"], "failed": STATE["failed"]}, RUN / "run_meta.json")
        if not a.pilot:
            lock.unlink(missing_ok=True)
        log("run.py exit")


if __name__ == "__main__":
    sys.exit(main())
