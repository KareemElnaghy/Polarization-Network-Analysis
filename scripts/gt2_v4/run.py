"""GT2 v4 compute bundle (exploratory, not frozen): S0 compact build -> S1 halves -> S2 within-user -> S3 vote variants
-> S4 thread weights -> S5 dictionary extras -> S6 side counts -> S7 composite -> S8 plots -> S9 REPORT + MANIFEST_DRAFT.
Unattended and resumable (per-week checkpoints in runs/gt2_v4/ck/). CPU only.

    .venv/Scripts/python.exe -I scripts/gt2_v4/run.py            # everything (re-run = resume)
    .venv/Scripts/python.exe -I scripts/gt2_v4/run.py --preflight  # safety checks only, writes nothing

Normally started detached by scripts/gt2_v4/launch.py (log logs/gt2_v4.log, status runs/gt2_v4/status.json).
Live worker limit: runs/gt2_v4/workers.txt (max 6). Respects runs/PAUSE_ALL and the prep-jobs Governor.
"""
from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for _p in (str(ROOT), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import collections  # noqa: E402
import datetime as dt  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

import numpy as np  # noqa: E402

import hlib as H  # noqa: E402
import v4lib as L  # noqa: E402

G = L.G
DBASE = Path(r"D:\SNA_gt")
RES = DBASE / "gt2_v4"                 # all outputs on D (approved 2026-11-27)
RUNS = ROOT / "runs"                   # only runs/PAUSE_ALL is read here
RUN = DBASE / "tmp" / "gt2_v4"         # checkpoints, compact tables, lock, workers.txt on D
STATUS = ROOT / "runs" / "gt2_v4" / "status.json"   # the one status file on C (scripts/jobs_status.py)
C_STOP_PCT = 2.5
CDIR = RUN / "compact"
CK = RUN / "ck"
V3 = ROOT / "results" / "gt2_v3"
V3T = ROOT / "results" / "gt2_v3_thread"
EDGES = ROOT / "data/processed/edges_clean"
EDGES20 = ROOT / "data/processed/edges_sampled/rate=0.2"
SHARDS = ROOT / "runs/gt2_v3/shards"
LABELS = ROOT / "data/processed/labels/venue=shared/set=main.parquet"
HEAVY = ROOT / "data/processed/labels/heavy_posters.parquet"
DICT = ROOT / "data/external/simchon_osf/final_dict.csv"
VLLM_DIR = Path(r"\\wsl.localhost\Ubuntu-24.04\home\ubuntu\vllm_logs")
MAXW = 3   # GT1 review runs at the same time (user, 2026-11-27)
MEM_STOP_GB = 10.0
BUDGET = {"S0": 10, "S1": 15, "S2": 15, "S3": 10, "S4": 5, "S5": 5, "S6": 5, "S7": 5, "S7b": 5, "S7c": 10,
          "S8": 5, "S9": 5}  # minutes
STAGE_NAMES = {"S0": "compact build", "S1": "shuffled baseline with halves", "S2": "within-user", "S3": "vote variants",
               "S4": "thread-size weights", "S5": "dictionary extras", "S6": "left-dominance counts",
               "S7": "composite", "S7b": "weekly noise", "S7c": "hypothesis tests", "S8": "plots", "S9": "report"}
CHECK_WAIT_S = 600
WEEK_LIMIT = 0
C = {"blue": "#2a78d6", "orange": "#eb6834", "aqua": "#1baf7a", "yellow": "#eda100", "magenta": "#e87ba4",
     "green": "#008300", "violet": "#6250d6", "grey": "#8a8984", "ink": "#0b0b0b", "ink2": "#52514e", "surface": "#fcfcfb"}


# ============================================================================ logging / state
def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


class State:
    stage = "init"
    done = 0
    total = 0
    t_stage = time.time()
    started = time.time()
    running: dict = {}
    vllm_cap = None
    vllm_readings: list = []
    cuts: list = []
    failed: list = []
    last_error = ""
    peak_task_gb = 0.0
    waiting_for = ""
    pause_reason = ""
    blocked = ""          # a safety check failed long enough to pause a stage; later stages pause at once if still failing
    limit = MAXW
    state = "running"
    notes: list = []
    stage_info: dict = {}
    last_check: dict = {}


S = State()
GOV = None
SAFE = None


def note(msg: str) -> None:
    S.notes.append(msg)
    log("NOTE: " + msg)


# ============================================================================ safety
class Safety:
    def __init__(self) -> None:
        import psutil
        import yaml
        self.ps = psutil
        guard = yaml.safe_load((ROOT / "config/prep_jobs.yaml").read_text(encoding="utf-8"))["load_guard"]
        self.disk_pct_rule = float(guard.get("min_free_disk_percent", 7))
        self.disk_gb_rule = max(25.0, float(guard.get("min_free_disk_gb", 25)))
        self.cpu = collections.deque(maxlen=12)
        psutil.cpu_percent(interval=None)
        self._stop = threading.Event()

    def start(self) -> None:
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        n = 0
        while not self._stop.wait(5):
            self.cpu.append(self.ps.cpu_percent(interval=None))
            n += 1
            if n % 24 == 0:   # every 2 minutes
                ok, why, d = self.check()
                S.last_check = d
                log(f"SAFETY {'ok' if ok else 'FAIL: ' + why} {d}")

    def check(self):
        vm = self.ps.virtual_memory()
        du = shutil.disk_usage(DBASE)            # disk rule applied to D for this job (approved)
        free_gb, free_pct = du.free / 1e9, 100 * du.free / du.total
        dc = shutil.disk_usage(ROOT)
        c_pct = 100 * dc.free / dc.total
        cpu1 = float(np.mean(self.cpu)) if self.cpu else self.ps.cpu_percent(interval=1)
        d = {"free_ram_gb": round(vm.available / 1e9, 1), "free_disk_gb": round(free_gb, 1),
             "free_disk_pct": round(free_pct, 1), "c_free_pct": round(c_pct, 2), "cpu_1min": round(cpu1, 0),
             "pause_all": (RUNS / "PAUSE_ALL").exists()}
        why = []
        if d["free_ram_gb"] <= 8:
            why.append(f"free RAM {d['free_ram_gb']} GB <= 8 GB")
        if free_gb <= self.disk_gb_rule:
            why.append(f"free disk on D {free_gb:.1f} GB <= {self.disk_gb_rule:.0f} GB")
        if free_pct < self.disk_pct_rule:
            why.append(f"free disk on D {free_pct:.1f}% < Governor rule {self.disk_pct_rule:g}%")
        if c_pct < C_STOP_PCT:
            why.append(f"C free {c_pct:.2f}% < {C_STOP_PCT}% (stop handing out tasks)")
        if d["pause_all"]:
            why.append("runs/PAUSE_ALL exists")
        if cpu1 >= 85:
            why.append(f"1-min CPU {cpu1:.0f}% >= 85%")
        return (not why), "; ".join(why), d


def gate(stage: str) -> bool:
    """Wait (up to 10 min) for the safety checks; False = pause this stage."""
    if WEEK_LIMIT:
        return True
    t0 = time.time()
    while True:
        ok, why, d = SAFE.check()
        if ok:
            S.pause_reason = ""
            S.blocked = ""
            return True
        S.pause_reason = why
        if S.blocked or time.time() - t0 > CHECK_WAIT_S:
            S.blocked = why
            log(f"PAUSED stage {stage}: {why}")
            return False
        time.sleep(15)


# ============================================================================ status / heartbeat / vLLM
def total_rss_gb() -> float:
    try:
        import psutil
        me = psutil.Process()
        tot = me.memory_info().rss
        for c in me.children(recursive=True):
            try:
                tot += c.memory_info().rss
            except Exception:
                pass
        return tot / 1e9
    except Exception:
        return 0.0


def read_worker_file() -> int:
    try:
        return max(0, min(MAXW, int((RUN / "workers.txt").read_text().strip())))
    except Exception:
        return MAXW


def current_limit() -> int:
    lim = read_worker_file()
    if GOV is not None and not WEEK_LIMIT:
        try:
            lim = min(lim, GOV.allowed(MAXW))
        except Exception:
            pass
    if S.vllm_cap:
        lim = min(lim, S.vllm_cap)
    return lim


def eta_seconds():
    el = time.time() - S.t_stage
    if S.done <= 0 or el < 20:
        return None
    return max(0.0, (S.total - S.done) * el / S.done)


def build_status() -> dict:
    now = time.time()
    eta = eta_seconds()
    gov = GOV.snapshot() if GOV is not None else {"state": "n/a", "reason": "governor not loaded"}
    state = S.state
    if state == "running" and S.pause_reason:
        state = "paused"
    elif state == "running" and gov.get("state") == "throttled":
        state = "throttled"
    iso = lambda t: dt.datetime.fromtimestamp(t).isoformat(timespec="seconds") if t else None  # noqa: E731
    return {"job": "gt2_v4", "state": state, "phase": S.stage, "pid": os.getpid(),
            "started_at": iso(S.started), "updated_at": iso(now), "updated_epoch": now, "started_epoch": S.started,
            "units_done": S.done, "units_total": S.total, "work_done": S.done, "work_total": S.total,
            "percent": round(100 * S.done / S.total, 2) if S.total else 0.0,
            "workers": S.limit, "allowed_workers": current_limit(), "current_units": sorted(S.running),
            "rows_per_second": 0.0, "output_bytes_so_far": 0, "peak_memory_gb": round(S.peak_task_gb, 2),
            "eta_seconds": round(eta) if eta is not None else None,
            "eta_clock_time": iso(now + eta) if eta is not None else None, "deadline_at": None,
            "at_risk": False, "hint": "", "last_error": S.last_error, "failed_units": S.failed,
            "waiting_for": S.waiting_for, "pause_reason": S.pause_reason, "system": gov, "safety": S.last_check,
            "stages": S.stage_info}


def heartbeat() -> None:
    eta = eta_seconds()
    eta_s = "-" if eta is None else f"{eta / 60:.1f} min"
    log(f"HEARTBEAT stage={S.stage} done={S.done}/{S.total} running={len(S.running)} limit={current_limit()} "
        f"rss={total_rss_gb():.1f}GB ETA(stage)={eta_s}" + (f" PAUSED({S.pause_reason})" if S.pause_reason else "")
        + (f" waiting={S.waiting_for}" if S.waiting_for else ""))


def status_loop(stop: threading.Event) -> None:
    tick = 0
    while not stop.wait(15):
        try:
            L.write_json_atomic(build_status(), STATUS)
        except Exception as e:
            S.last_error = f"status: {e}"
        tick += 1
        if tick % 4 == 0:
            heartbeat()


VLLM_RE = re.compile(r"INFO (\d\d)-(\d\d) (\d\d):(\d\d):(\d\d) .*?Avg prompt throughput: ([\d.]+) tokens/s, "
                     r"Avg generation throughput: ([\d.]+) tokens/s")


def vllm_reading() -> dict:
    logs = list(VLLM_DIR.glob("serve_*.log"))
    if not logs:
        raise FileNotFoundError(f"no serve_*.log in {VLLM_DIR}")
    f = max(logs, key=lambda p: p.stat().st_mtime)
    st = f.stat()
    with open(f, "rb") as fh:
        fh.seek(max(0, st.st_size - 4_000_000))
        lines = fh.read().decode("utf-8", "replace").splitlines()
    pts = []
    for ln in lines:
        m = VLLM_RE.search(ln)
        if m:
            mo, d, H, M, Sx = (int(x) for x in m.groups()[:5])
            pts.append((dt.datetime(dt.date.today().year, mo, d, H, M, Sx).timestamp(), float(m.group(6)), float(m.group(7))))
    if not pts:
        return {"file": f.name, "age_s": round(time.time() - st.st_mtime), "n": 0}
    newest = pts[-1][0]
    win = [p for p in pts if p[0] >= newest - 600]
    pr = sum(p[1] for p in win) / len(win)
    ge = sum(p[2] for p in win) / len(win)
    return {"file": f.name, "age_s": round(time.time() - st.st_mtime), "n": len(win), "prompt": round(pr, 1),
            "gen": round(ge, 1), "total": round(pr + ge, 1)}


def vllm_loop(stop: threading.Event) -> None:
    baseline = None
    warned = False
    while not stop.wait(600):
        try:
            r = vllm_reading()
        except Exception as e:
            if not warned:
                note(f"vLLM log could not be read ({type(e).__name__}: {e}); carrying on without the throughput check.")
                warned = True
            continue
        r["at"] = dt.datetime.now().isoformat(timespec="seconds")
        r["stale"] = stale = r.get("age_s", 0) > 900 or not r.get("n")
        if baseline is None and not stale:
            baseline = r["total"]
            r["role"] = "baseline (first 10 min of this run)"
        elif baseline and not stale:
            r["vs_baseline"] = round(r["total"] / baseline - 1, 3)
            if r["total"] < 0.9 * baseline and S.vllm_cap is None:
                S.vllm_cap = 2   # this job already runs at most 3 workers, so the cut goes one lower
                msg = f"vLLM throughput {r['total']} tok/s is {100 * (1 - r['total'] / baseline):.0f}% below the first-10-min " \
                      f"average {baseline} tok/s: workers cut to 2 for the rest of the run"
                S.cuts.append(f"{r['at']}: {msg}")
                log("WORKER CUT: " + msg)
        S.vllm_readings.append(r)
        log(f"vLLM reading: {r}")
        try:
            L.write_json_atomic(S.vllm_readings, RUN / "vllm_readings.json")
        except Exception:
            pass


# ============================================================================ dispatcher
def hidden_console() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        if not k32.GetConsoleWindow():
            k32.AllocConsole()
            hwnd = k32.GetConsoleWindow()
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception as e:
        S.last_error = f"hidden console: {e}"


def make_pool():
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    hidden_console()
    return ProcessPoolExecutor(max_workers=MAXW, mp_context=mp.get_context("spawn"), initializer=L.belownormal,
                               max_tasks_per_child=8)


def kill_children() -> None:
    try:
        import psutil
        for c in psutil.Process().children(recursive=True):
            try:
                c.kill()
            except Exception:
                pass
    except Exception:
        pass


def run_tasks(stage: str, tasks: list[dict]) -> tuple[dict, str]:
    """tasks: {key, fn, arg}. Returns (results, status) with status ok | timeout | paused | failed:<n>."""
    from concurrent.futures import FIRST_COMPLETED, wait
    from concurrent.futures.process import BrokenProcessPool

    S.stage, S.t_stage, S.done, S.total = stage, time.time(), 0, len(tasks)
    deadline = time.time() + 2 * 60 * BUDGET[stage]
    log(f"STAGE {stage}: {len(tasks)} tasks (budget {BUDGET[stage]} min, hard stop at 2x)")
    pending, futs, results, attempts = list(tasks), {}, {}, {}
    status = "ok"
    fail_since = None
    ex = make_pool()
    try:
        while pending or futs:
            if time.time() > deadline:
                status = "timeout"
                log(f"STAGE {stage} ran past twice its budget: {len(pending)} pending + {len(futs)} running tasks skipped")
                break
            S.limit = current_limit()
            S.waiting_for = ""
            if pending:
                ok, why, _ = SAFE.check()
                if ok and S.limit == 0:
                    ok, why = False, "Governor allows 0 workers: " + ((GOV.snapshot().get("reason") if GOV is not None else "") or "workers.txt is 0")
                if WEEK_LIMIT:
                    ok = True
                if not ok:
                    S.pause_reason = why
                    fail_since = fail_since or time.time()
                    if S.blocked or time.time() - fail_since > CHECK_WAIT_S:
                        S.blocked = why
                        status = "paused"
                        log(f"PAUSED stage {stage}: {why}; {len(pending)} tasks not started")
                        pending = []
                        if not futs:
                            break
                else:
                    fail_since, S.pause_reason, S.blocked = None, "", ""
                    for t in list(pending):
                        if len(futs) >= S.limit:
                            break
                        if total_rss_gb() > MEM_STOP_GB:
                            S.waiting_for = f"total RSS above {MEM_STOP_GB} GB"
                            break
                        futs[ex.submit(t["fn"], t["arg"])] = t
                        pending.remove(t)
                        S.running[t["key"]] = time.time()
            if not futs:
                time.sleep(3)
                continue
            done, _ = wait(list(futs), timeout=3, return_when=FIRST_COMPLETED)
            broken = False
            for f in done:
                t = futs.pop(f)
                S.running.pop(t["key"], None)
                try:
                    r = f.result()
                    results[t["key"]] = r
                    S.done += 1
                    S.peak_task_gb = max(S.peak_task_gb, float((r or {}).get("peak_gb") or 0))
                except BrokenProcessPool as e:
                    broken = True
                    attempts[t["key"]] = attempts.get(t["key"], 0) + 1
                    S.last_error = f"{t['key']}: worker died ({e})"
                    log("ERROR " + S.last_error)
                    (pending.insert(0, t) if attempts[t["key"]] < 3 else S.failed.append(t["key"]))
                except Exception as e:
                    attempts[t["key"]] = attempts.get(t["key"], 0) + 1
                    S.last_error = f"{t['key']}: {type(e).__name__}: {e}"
                    log("ERROR " + S.last_error + "\n" + "".join(traceback.format_exception(e))[-2500:])
                    if attempts[t["key"]] < 2:
                        pending.insert(0, t)
                    else:
                        S.failed.append(t["key"])
            if broken:
                for f, t in list(futs.items()):
                    pending.insert(0, t)
                    S.running.pop(t["key"], None)
                futs.clear()
                ex.shutdown(wait=False, cancel_futures=True)
                kill_children()
                ex = make_pool()
    finally:
        if status == "timeout":
            ex.shutdown(wait=False, cancel_futures=True)
            kill_children()
        else:
            ex.shutdown(wait=True, cancel_futures=True)
        S.running.clear()
    nfail = len(tasks) - len(results)
    if status == "ok" and nfail:
        status = f"failed:{nfail}"
    log(f"STAGE {stage} finished in {(time.time() - S.t_stage) / 60:.1f} min; {len(results)}/{len(tasks)} ok; status {status}")
    return results, status


def record(stage: str, t0: float, status: str, msg: str = "") -> None:
    S.stage_info[stage] = {"status": status, "minutes": round((time.time() - t0) / 60, 1), "budget_min": BUDGET[stage],
                           "note": msg}
    L.write_json_atomic(S.stage_info, RUN / "stage_info.json")


def parent_stage(stage: str, fn, *a):
    """Run a parent-side stage with a gate and a soft time limit (checked after it returns)."""
    t0 = time.time()
    S.stage, S.t_stage, S.done, S.total = stage, t0, 0, 1
    if not gate(stage):
        record(stage, t0, "paused", S.blocked)
        return None
    try:
        out = fn(*a)
        S.done = 1
        el = (time.time() - t0) / 60
        record(stage, t0, "ok" if el <= 2 * BUDGET[stage] else "over-budget", "")
        return out
    except Exception as e:
        S.last_error = f"{stage}: {type(e).__name__}: {e}"
        log("ERROR " + S.last_error + "\n" + traceback.format_exc()[-3000:])
        record(stage, t0, "failed", f"{type(e).__name__}: {e}")
        return None


# ============================================================================ inputs
def inputs() -> dict:
    import pandas as pd
    weeks = sorted(p.name[5:] for p in EDGES.glob("week=*"))
    if WEEK_LIMIT:
        weeks = weeks[10:10 + WEEK_LIMIT]
    words = pd.read_csv(DICT, dtype=str)["word"].dropna().astype(str).str.strip().tolist()
    wd = V3T / "check_b_word_drivers.csv"
    if wd.exists():
        drivers = pd.read_csv(wd).sort_values("contribution", ascending=False)
        top_src = str(wd.relative_to(ROOT))
    else:
        drivers, top_src = None, "missing (derived later from the 20% sample is not implemented: list empty)"
    top10 = drivers["word"].head(10).tolist() if drivers is not None else []
    top15 = drivers["word"].head(15).tolist() if drivers is not None else []
    lab = pd.read_parquet(LABELS, columns=["author", "side"])
    return {"weeks": weeks, "words": words, "unm": G.unmatchable(words), "top10": top10, "top15": top15,
            "top_src": top_src, "n_dem": int((lab["side"] == "dem").sum()), "n_rep": int((lab["side"] == "rep").sum()),
            "drivers": drivers}


def ckpath(stage: str, tag: str, key: str) -> Path:
    return CK / stage / tag / f"{key}.json"


def week_ready(w: str) -> bool:
    return L.compact_paths(CDIR, "full", w)["meta"].exists()


# ============================================================================ S0
def stage_s0(info: dict) -> None:
    t0 = time.time()
    tasks = []
    for w in info["weeks"]:
        if week_ready(w) and L.compact_paths(CDIR, "s20", w)["meta"].exists():
            continue
        tasks.append({"key": f"build:{w}", "fn": L.build_week, "arg": {
            "week": w, "cdir": str(CDIR), "dict_words": info["words"], "top_words": info["top10"], "unm": info["unm"],
            "labels_path": str(LABELS), "heavy_path": str(HEAVY), "edge_path": str(EDGES / f"week={w}" / "part.parquet"),
            "s20_edge_path": str(EDGES20 / f"week={w}" / "part.parquet"), "shard_root": str(SHARDS)}})
    _, st = run_tasks("S0", tasks) if tasks else ({}, "ok")
    n_ready = sum(week_ready(w) for w in info["weeks"])
    record("S0", t0, st, f"{n_ready}/{len(info['weeks'])} weeks built")


def week_stage(stage: str, fn, tags=("full",), extra=None, pre_tasks=None) -> str:
    t0 = time.time()
    if not gate(stage):
        record(stage, t0, "paused", S.blocked)
        return "paused"
    tasks = []
    for tag in tags:
        for w in INFO["weeks"]:
            out = ckpath(stage, tag, w)
            if out.exists() or not week_ready(w):
                continue
            tasks.append({"key": f"{stage}:{tag}:{w}", "fn": fn,
                          "arg": {"week": w, "tag": tag, "cdir": str(CDIR), "out": str(out), **(extra or {})}})
    tasks = list(pre_tasks or []) + tasks
    _, st = run_tasks(stage, tasks) if tasks else ({}, "ok")
    n = sum(ckpath(stage, t, w).exists() for t in tags for w in INFO["weeks"])
    record(stage, t0, st, f"{n}/{len(tags) * len(INFO['weeks'])} week results")
    return st


def load_ck(stage: str, tag: str, w: str):
    p = ckpath(stage, tag, w)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


# ============================================================================ S1 assembly
def assemble_s1(tag: str, stage: str = "S1"):
    import pandas as pd
    weeks = INFO["weeks"]
    rows, prow = [], []
    for w in weeks:
        r = load_ck(stage, tag, w) or {}
        meta = json.loads(L.compact_paths(CDIR, "full", w)["meta"].read_text()) if week_ready(w) else {}
        row = {"week_start": w, "partial": w in (weeks[0], weeks[-1]), "n_labelled": r.get("n_labelled"),
               "n_labelled_users": r.get("n_labelled_users"), "n_repliers": r.get("n_repliers")}
        ms = r.get("measures", {})
        if ms:
            any_m = ms[L.MEASURES[0]]
            for t in L.TYPES:
                row[f"n_{t}"] = any_m.get(f"n_{t}")
        for m in L.MEASURES:
            x = ms.get(m, {})
            for t in L.TYPES:
                row[f"{m}_{t}"] = x.get(t)
            for q in L.QN:
                for suf in ("", "_null_mean", "_null_sd", "_excess", "_z", "_boot_lo", "_boot_hi"):
                    row[f"{m}_{q}{suf}"] = x.get(f"{q}{suf}")
            row[f"{m}_n_valid"] = x.get("n_valid")
        if tag == "full":
            row["active_politics"] = meta.get("active_politics")
            row["active_PoliticalDiscussion"] = meta.get("active_PoliticalDiscussion")
        rows.append(row)
        for i in range(G.N_PERM):
            pr = {"week_start": w, "perm": i}
            for m in L.MEASURES:
                for q in L.QN:
                    p = ms.get(m, {}).get(f"{q}_perms")
                    pr[f"{m}_{q}"] = p[i] if p else None
            prow.append(pr)
    df = pd.DataFrame(rows)
    if tag in ("odd", "even"):
        RES.mkdir(parents=True, exist_ok=True)
        df.to_csv(RES / f"weekly_v4_{tag}.csv", index=False)
        return df, {}
    # reproduction check against v3
    v3 = pd.read_csv(V3 / ("weekly.csv" if tag == "full" else "s20/weekly.csv"))
    v3p = pd.read_csv(V3 / ("permutations.csv" if tag == "full" else "s20/permutations.csv"))
    mg = df[["week_start"]].merge(v3, on="week_start", how="left")
    rep = {}
    perm = pd.DataFrame(prow)
    pm = perm.merge(v3p, on=["week_start", "perm"], how="left")
    for m in L.MEASURES:
        df[f"{m}_gap_v3"] = mg[f"{m}_gap"].to_numpy()
        df[f"{m}_excess_v3"] = mg[f"{m}_excess"].to_numpy()
        rep[m] = {"gap": float(np.nanmax(np.abs(df[f"{m}_gap"].astype(float) - df[f"{m}_gap_v3"]))),
                  "excess": float(np.nanmax(np.abs(df[f"{m}_gap_excess"].astype(float) - df[f"{m}_excess_v3"]))),
                  "boot_lo": float(np.nanmax(np.abs(df[f"{m}_gap_boot_lo"].astype(float) - mg[f"{m}_boot_lo"]))),
                  "perms": float(np.nanmax(np.abs(pm[f"{m}_gap"].astype(float) - pm[f"gap_{m}"]))),
                  "weeks_compared": int(df[f"{m}_gap"].notna().sum())}
    RES.mkdir(parents=True, exist_ok=True)
    if tag == "full":
        df.to_csv(RES / "weekly_v4.csv", index=False)
        perm.to_csv(RES / "permutations_v4.csv", index=False)
    else:
        df.to_csv(RES / "weekly_v4_s20.csv", index=False)
        perm.to_csv(RES / "permutations_v4_s20.csv", index=False)
    L.write_json_atomic(rep, RUN / f"repro_{tag}.json")
    log(f"S1 assembled ({tag}); max |diff| vs v3: {rep}")
    return df, rep


# ============================================================================ S2
def stage_s2() -> str:
    t0 = time.time()
    if not gate("S2"):
        record("S2", t0, "paused", S.blocked)
        return "paused"
    weeks = [w for w in INFO["weeks"] if week_ready(w)]
    tasks = [{"key": f"S2:{m}", "fn": L.s2_measure, "arg": {"measure": m, "weeks": weeks, "cdir": str(CDIR),
                                                            "out": str(ckpath("S2", "full", m))}}
             for m in L.MEASURES if not ckpath("S2", "full", m).exists()]
    _, st = run_tasks("S2", tasks) if tasks else ({}, "ok")
    import pandas as pd
    rows = []
    for m in L.MEASURES:
        r = load_ck("S2", "full", m)
        if r:
            rows += r["rows"]
    if rows:
        pd.DataFrame(rows).to_csv(RES / "within_user.csv", index=False)
    record("S2", t0, st, f"{len(rows)} rows; {len(weeks)} weeks pooled")
    return st


# ============================================================================ comparisons
def spear(a, b):
    import pandas as pd
    from scipy.stats import spearmanr
    a, b = pd.to_numeric(pd.Series(a), errors="coerce").reset_index(drop=True), pd.to_numeric(pd.Series(b), errors="coerce").reset_index(drop=True)
    m = a.notna() & b.notna()
    if m.sum() < 5:
        return np.nan, int(m.sum())
    return float(spearmanr(a[m], b[m]).statistic), int(m.sum())


def compare(v, main, full_mask):
    import pandas as pd
    v = pd.to_numeric(pd.Series(v), errors="coerce").reset_index(drop=True)[full_mask.to_numpy()]
    mn = pd.to_numeric(pd.Series(main), errors="coerce").reset_index(drop=True)[full_mask.to_numpy()]
    ok = v.notna() & mn.notna()
    rho, n = spear(v[ok], mn[ok])
    return {"mean_variant": float(v[ok].mean()) if ok.any() else np.nan, "mean_main": float(mn[ok].mean()) if ok.any() else np.nan,
            "ratio_of_means": float(v[ok].mean() / mn[ok].mean()) if ok.any() and mn[ok].mean() != 0 else np.nan,
            "same_sign_share": float((np.sign(v[ok]) == np.sign(mn[ok])).mean()) if ok.any() else np.nan,
            "spearman": rho, "n_weeks": n}


# ============================================================================ S3 assembly
S3_VARIANTS = ["vote_main", "vote_thread", "vote_parent", "vote_parent_loose", "vote_pct", "vote_user_week", "vote_resid_threadsize"]
S3_LABEL = {"vote_main": "main (S3 seed)", "vote_thread": "within-thread", "vote_parent": "(a) within-parent (both types present)",
            "vote_parent_loose": "(a') within-parent (>=2 replies, label-free)", "vote_pct": "(b) score percentile in thread",
            "vote_user_week": "(c') within-user, weekly fixed effect", "vote_resid_threadsize": "(d) residual on log thread size"}


def assemble_s3(w1):
    import pandas as pd
    rows = []
    for w in INFO["weeks"]:
        r = load_ck("S3", "full", w) or {}
        row = {"week_start": w, "partial": w in (INFO["weeks"][0], INFO["weeks"][-1])}
        if w1 is not None:
            x = w1[w1.week_start == w]
            row["vote_gap_S1"] = float(x["vote_gap"].iloc[0]) if len(x) else None
            row["vote_excess_S1"] = float(x["vote_gap_excess"].iloc[0]) if len(x) else None
        for k in S3_VARIANTS:
            x = r.get("variants", {}).get(k, {})
            for f in ("gap", "gap_null_mean", "gap_null_sd", "gap_excess", "gap_z", "gap_boot_lo", "gap_boot_hi",
                      "half_L", "half_R", "abs_gap", "n_valid"):
                row[f"{k}_{f}"] = x.get(f)
        row["vote_resid_threadsize_beta"] = r.get("variants", {}).get("vote_resid_threadsize", {}).get("beta_logsize")
        row["vote_parent_n_parents"] = r.get("variants", {}).get("vote_parent", {}).get("n_parents")
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(RES / "vote_variants.csv", index=False)
    full = ~df["partial"].astype(bool)
    main = df["vote_gap_S1"] if "vote_gap_S1" in df else df["vote_main_gap"]
    summ = []
    main_ex = df["vote_excess_S1"] if "vote_excess_S1" in df else df["vote_main_gap_excess"]
    for k in S3_VARIANTS:
        c = compare(df[f"{k}_gap"], main, full)
        c.update({f"excess_{a}": b for a, b in compare(df[f"{k}_gap_excess"], main_ex, full).items()})
        z = pd.to_numeric(df[f"{k}_gap_z"], errors="coerce")[full]
        c.update({"variant": k, "label": S3_LABEL[k], "weeks_outside_null_2sd": int((z.abs() > 2).sum()),
                  "weeks_below_null": int((z < -2).sum()), "mean_z": float(z.mean()),
                  "unit": "percentile points (0-1)" if k == "vote_pct" else "score / active authors"})
        summ.append(c)
    # (c) within-user from S2 (monthly, min 3 + 3 replies, users equal) vs the monthly pooled main gap
    wu = RES / "within_user.csv"
    if wu.exists():
        u = pd.read_csv(wu)
        u = u[(u.measure == "vote") & (u.min_replies == 3) & (u.weighting == "users_equal") & (u.period != "year")
              & (u.period != "2015-12")]
        if len(u):
            c = compare(u["avg"], u["main_gap_period"], pd.Series(np.ones(len(u), bool)))
            c.update({"variant": "vote_user_month", "label": "(c) within-user, monthly (S2; >=3+3 replies)",
                      "weeks_outside_null_2sd": int((u["avg_z"].abs() > 2).sum()), "weeks_below_null": int((u["avg_z"] < -2).sum()),
                      "mean_z": float(u["avg_z"].mean()), "unit": "score / active authors (months, not weeks)"})
            summ.append(c)
    sm = pd.DataFrame(summ)
    sm.to_csv(RES / "vote_variants_summary.csv", index=False)
    return df, sm


# ============================================================================ S4 assembly
def assemble_s4():
    import pandas as pd
    rows = []
    for w in INFO["weeks"]:
        r = load_ck("S4", "full", w) or {}
        for k, x in r.get("weights", {}).items():
            m, wn = k.split("_", 1)
            rows.append({"week_start": w, "partial": w in (INFO["weeks"][0], INFO["weeks"][-1]), "measure": m,
                         "thread_weight": {"reply": "proportional_to_replies", "thread": "equal_per_thread", "sqrt": "sqrt_replies"}[wn],
                         **{f: x.get(f) for f in ("gap", "gap_null_mean", "gap_null_sd", "gap_excess", "gap_z", "gap_boot_lo",
                                                  "gap_boot_hi", "half_L", "half_R", "abs_gap", "abs_gap_excess", "abs_gap_z",
                                                  "n_valid", "n_threads", "share_top1", "share_top10", "replies_top1", "replies_top10")}})
    df = pd.DataFrame(rows)
    if not len(df):
        return df, pd.DataFrame()
    df.to_csv(RES / "thread_weights.csv", index=False)
    summ = []
    for m in L.MEASURES:
        base = df[(df.measure == m) & (df.thread_weight == "proportional_to_replies")].set_index("week_start")
        for wn in ("proportional_to_replies", "equal_per_thread", "sqrt_replies"):
            x = df[(df.measure == m) & (df.thread_weight == wn)].set_index("week_start").reindex(base.index)
            full = ~base["partial"].astype(bool)
            c = compare(x["gap"], base["gap"], full)
            c.update({f"excess_{a}": b for a, b in compare(x["gap_excess"], base["gap_excess"], full).items()})
            fx = x[full.to_numpy()]
            c.update({"measure": m, "thread_weight": wn, "weeks_outside_null_2sd": int((pd.to_numeric(fx["gap_z"]).abs() > 2).sum()),
                      "median_share_top1": float(pd.to_numeric(fx["share_top1"]).median()),
                      "median_share_top10": float(pd.to_numeric(fx["share_top10"]).median()),
                      "median_replies_top1": float(pd.to_numeric(fx["replies_top1"]).median()),
                      "median_replies_top10": float(pd.to_numeric(fx["replies_top10"]).median())})
            summ.append(c)
    sm = pd.DataFrame(summ)
    sm.to_csv(RES / "thread_weights_summary.csv", index=False)
    return df, sm


# ============================================================================ S5 assembly
def assemble_s5():
    import pandas as pd
    rows = []
    unm_rep = unm_occ = 0
    for w in INFO["weeks"]:
        r = load_ck("S5", "full", w) or {}
        unm_rep += r.get("n_replies_with_unmatchable_entry", 0)
        unm_occ += r.get("n_unmatchable_occurrences", 0)
        for k, x in r.get("variants", {}).items():
            rows.append({"week_start": w, "partial": w in (INFO["weeks"][0], INFO["weeks"][-1]), "variant": k,
                         **{f: x.get(f) for f in ("gap", "gap_null_mean", "gap_null_sd", "gap_excess", "gap_z", "gap_boot_lo",
                                                  "gap_boot_hi", "half_L", "half_R", "abs_gap", "abs_gap_excess", "n_valid")}})
    df = pd.DataFrame(rows)
    if len(df):
        df.to_csv(RES / "dictionary_extras.csv", index=False)
    # (b) word rates from the per-week accumulators
    names = json.loads((CDIR / "full" / "word_names.json").read_text())["names"]
    rate = cnt = den_rep = den_tok = None
    for w in INFO["weeks"]:
        p = L.compact_paths(CDIR, "full", w)["words"]
        if not p.exists():
            continue
        z = np.load(p)
        if rate is None:
            rate, cnt, den_rep, den_tok = z["rate"].copy(), z["cnt"].copy(), z["den_rep"].copy(), z["den_tok"].copy()
        else:
            rate += z["rate"]; cnt += z["cnt"]; den_rep += z["den_rep"]; den_tok += z["den_tok"]  # noqa: E702
    wr = []
    subs = {"all": [0, 1], "politics": [0], "PoliticalDiscussion": [1]}
    for sname, si in subs.items():
        R = rate[si].sum(0)
        Cn = cnt[si].sum(0)
        dr = den_rep[si].sum(0)
        dtk = den_tok[si].sum(0)
        for j, t in enumerate(L.TYPES):
            wr.append({"kind": "pooled", "subreddit": sname, "word": "(all entries)", "direction": t,
                       "mean_reply_rate": R[j].sum() / dr[j], "token_rate": Cn[j].sum() / dtk[j],
                       "n_replies_with_tokens": int(dr[j]), "n_tokens": int(dtk[j]), "n_matches": int(Cn[j].sum())})
        for word in INFO["top15"]:
            if word not in names:
                continue
            e = names.index(word)
            for j, t in enumerate(L.TYPES):
                wr.append({"kind": "word", "subreddit": sname, "word": word, "direction": t,
                           "mean_reply_rate": R[j, e] / dr[j], "token_rate": Cn[j, e] / dtk[j],
                           "n_replies_with_tokens": int(dr[j]), "n_tokens": int(dtk[j]), "n_matches": int(Cn[j, e])})
    wrd = pd.DataFrame(wr)
    wrd.to_csv(RES / "dictionary_word_rates.csv", index=False)
    extra = {"unmatchable_entries": INFO["unm"], "n_unmatchable": len(INFO["unm"]), "n_entries": len(INFO["words"]),
             "labelled_replies_containing_one": unm_rep, "occurrences": unm_occ, "top10_removed": INFO["top10"],
             "top10_source": INFO["top_src"]}
    L.write_json_atomic(extra, RES / "dictionary_unmatchable.json")
    summ = []
    if len(df):
        main = df[df.variant == "dict_main"].set_index("week_start")
        for k in ("dict_main", "dict_no_top10", "dict_no_unmatchable", "dict_hyphen_aware"):
            x = df[df.variant == k].set_index("week_start").reindex(main.index)
            c = compare(x["gap"], main["gap"], ~main["partial"].astype(bool))
            c.update({f"excess_{a}": b for a, b in compare(x["gap_excess"], main["gap_excess"], ~main["partial"].astype(bool)).items()})
            c.update({"variant": k, "weeks_outside_null_2sd": int((pd.to_numeric(x["gap_z"])[~main["partial"].astype(bool)].abs() > 2).sum()),
                      "max_abs_diff_vs_main": float(np.nanmax(np.abs(x["gap"].astype(float) - main["gap"].astype(float))))})
            summ.append(c)
    sm = pd.DataFrame(summ)
    sm.to_csv(RES / "dictionary_extras_summary.csv", index=False)
    return df, wrd, sm, extra


# ============================================================================ S6
def stage_s6():
    import pandas as pd
    import pyarrow.parquet as pq
    lab = pd.read_parquet(LABELS, columns=["author", "side"])
    side_map = dict(zip(lab["author"].astype(str), (lab["side"] == "rep").astype(np.int8)))
    n_lab = {"L": int((lab["side"] == "dem").sum()), "R": int((lab["side"] == "rep").sum())}
    del lab
    subs = ("all", "politics", "PoliticalDiscussion")
    rows = []
    year = {s: collections.Counter() for s in subs}
    year_auth = {s: set() for s in subs}
    for w in INFO["weeks"]:
        if not week_ready(w):
            continue
        meta = json.loads(L.compact_paths(CDIR, "full", w)["meta"].read_text())
        cp = pd.read_parquet(L.compact_paths(CDIR, "full", w)["pq"], columns=["sub", "s_side", "t_side"])
        typ = 2 * cp["s_side"].to_numpy().astype(int) + cp["t_side"].to_numpy()
        for s in subs:
            d = dict(meta[s])
            msk = np.ones(len(cp), bool) if s == "all" else (cp["sub"].to_numpy() == (0 if s == "politics" else 1))
            c = np.bincount(typ[msk], minlength=4)
            for j, t in enumerate(L.TYPES):
                d[f"n_{t}"] = int(c[j])
            year[s].update({k: v for k, v in d.items() if not k.startswith("active")})
            rows.append(derive_counts({"period": w, "partial": w in (INFO["weeks"][0], INFO["weeks"][-1]), "subreddit": s, **d}, n_lab))
        # distinct authors over the year (raw shards, all venue comments)
        afiles = sorted((SHARDS / "authors" / f"week={w}").glob("*.parquet"))
        for f in afiles:
            t = pq.read_table(f).to_pandas()
            for s, code in (("politics", 0), ("PoliticalDiscussion", 1)):
                a = t.loc[t["sub"] == code, "author"].astype(str)
                year_auth[s].update(a)
                year_auth["all"].update(a)
    for s in subs:
        sides = pd.Series(list(year_auth[s])).map(side_map)
        d = dict(year[s])
        d.update({"active_all": len(year_auth[s]), "active_L": int((sides == 0).sum()), "active_R": int((sides == 1).sum())})
        rows.append(derive_counts({"period": "year", "partial": False, "subreddit": s, **d}, n_lab))
    df = pd.DataFrame(rows)
    df.to_csv(RES / "side_counts.csv", index=False)
    return df


def derive_counts(d: dict, n_lab: dict) -> dict:
    d["labelled_users_L"], d["labelled_users_R"] = n_lab["L"], n_lab["R"]
    d["share_active_labelled"] = (d["active_L"] + d["active_R"]) / d["active_all"] if d.get("active_all") else None
    d["active_L_over_R"] = d["active_L"] / d["active_R"] if d.get("active_R") else None
    for sd in ("L", "R"):
        d[f"mean_score_{sd}"] = d[f"sum_score_{sd}"] / d[f"n_score_{sd}"] if d.get(f"n_score_{sd}") else None
        d[f"mean_contro_{sd}"] = d[f"sum_contro_{sd}"] / d[f"n_contro_{sd}"] if d.get(f"n_contro_{sd}") else None
        d[f"replies_per_active_{sd}"] = d[f"replies_auth_{sd}"] / d[f"active_{sd}"] if d.get(f"active_{sd}") else None
        d[f"replies_per_labelled_thread_{sd}"] = d[f"sum_thread_{sd}"] / d["threads_with_labelled"] if d.get("threads_with_labelled") else None
    d["replies_auth_L_over_R"] = d["replies_auth_L"] / d["replies_auth_R"] if d.get("replies_auth_R") else None
    d["replies_tgt_L_over_R"] = d["replies_tgt_L"] / d["replies_tgt_R"] if d.get("replies_tgt_R") else None
    return d


# ============================================================================ S7
def stage_s7():
    import pandas as pd
    f, s = pd.read_csv(RES / "weekly_v4.csv"), (pd.read_csv(RES / "weekly_v4_s20.csv") if (RES / "weekly_v4_s20.csv").exists() else None)
    series = {"dict_gap": ("dict_gap_excess", 1), "dict_abs": ("dict_abs_gap_excess", 1), "contro_gap": ("contro_gap_excess", 1),
              "contro_abs": ("contro_abs_gap_excess", 1), "vote_gap_aligned": ("vote_gap_excess", -1), "vote_abs": ("vote_abs_gap_excess", 1)}

    def zed(df):
        full = ~df["partial"].astype(bool)
        out = pd.DataFrame({"week_start": df["week_start"], "partial": df["partial"]})
        for k, (col, sg) in series.items():
            x = sg * pd.to_numeric(df[col], errors="coerce")
            out[f"z_{k}"] = (x - x[full].mean()) / x[full].std(ddof=1)
        return out

    zf = zed(f)
    zs = zed(s) if s is not None else None
    full = ~zf["partial"].astype(bool)
    rel = {}
    for k in series:
        rel[k] = spear(zf[f"z_{k}"][full], zs[f"z_{k}"][full])[0] if zs is not None else np.nan
    parts = ["dict_gap", "contro_abs", "vote_gap_aligned"]
    wts = np.array([max(0.0, rel[k]) if np.isfinite(rel[k]) else 0.0 for k in parts])
    wts = wts / wts.sum() if wts.sum() > 0 else np.ones(3) / 3

    def comps(z):
        z = z.copy()
        z["composite_equal"] = z[[f"z_{k}" for k in parts]].mean(axis=1)
        z["composite_reliability"] = (z[[f"z_{k}" for k in parts]] * wts).sum(axis=1, min_count=3)
        z["composite_no_contro"] = z[["z_dict_gap", "z_vote_gap_aligned"]].mean(axis=1)
        return z

    zf = comps(zf)
    out = zf.copy()
    if zs is not None:
        zs = comps(zs)
        for c in ("composite_equal", "composite_reliability", "composite_no_contro"):
            out[f"{c}_s20"] = zs[c].to_numpy()
            rel[c] = spear(zf[c][full], zs[c][full])[0]
    out.to_csv(RES / "composite.csv", index=False)
    cols = [c for c in out.columns if c.startswith("z_") or (c.startswith("composite") and not c.endswith("_s20"))]
    mat = pd.DataFrame(index=cols, columns=cols, dtype=float)
    for a in cols:
        for b in cols:
            mat.loc[a, b] = spear(out[a][full], out[b][full])[0]
    mat.to_csv(RES / "composite_spearman.csv")
    rel_df = pd.DataFrame([{"series": k, "reliability_spearman_full_vs_s20": v} for k, v in rel.items()])
    rel_df.to_csv(RES / "composite_reliability.csv", index=False)
    return out, mat, rel, dict(zip(parts, wts.tolist()))


# ============================================================================ S8 plots
def _ax_style(ax, zero="y", dates=True):
    ax.grid(True, color="#e4e3df", lw=0.6)
    if dates:
        import matplotlib.dates as mdates
        loc = mdates.AutoDateLocator(minticks=4, maxticks=10)
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(C["ink2"])
    ax.tick_params(colors=C["ink2"], labelsize=8)
    if zero == "y":
        ax.axhline(0, color=C["ink"], lw=0.8)
    elif zero == "x":
        ax.axvline(0, color=C["ink"], lw=0.8)


YLAB = {"dict": "dictionary-rate gap\n(cross-side minus same-side)", "contro": "controversial-share gap\n(cross-side minus same-side)",
        "vote": "score / active authors gap\n(cross-side minus same-side)"}
TITLE = {"dict": "Polarization-dictionary rate", "contro": "Controversy flag", "vote": "Visibility-corrected vote score"}


def stage_s8():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    plt.rcParams.update({"figure.facecolor": C["surface"], "axes.facecolor": C["surface"], "font.size": 9,
                         "axes.titlesize": 10, "axes.labelcolor": C["ink2"], "text.color": C["ink"]})
    made = []
    df = pd.read_csv(RES / "weekly_v4.csv")
    x = pd.to_datetime(df["week_start"])
    part = df["partial"].astype(bool)
    for m in L.MEASURES:
        for q, qn in (("gap", "gap"), ("abs_gap", "absolute gap (|half_L| + |half_R|) / 2")):
            g = df[f"{m}_{q}"].astype(float)
            if g.isna().all():
                continue
            nm, ns = df[f"{m}_{q}_null_mean"].astype(float), df[f"{m}_{q}_null_sd"].astype(float)
            fig, ax = plt.subplots(figsize=(11, 4.6))
            ax.fill_between(x, nm - 2 * ns, nm + 2 * ns, color=C["grey"], alpha=0.3, lw=0, label="shuffled-label null, mean ± 2 sd")
            ax.fill_between(x, df[f"{m}_{q}_boot_lo"].astype(float), df[f"{m}_{q}_boot_hi"].astype(float), color=C["blue"],
                            alpha=0.18, lw=0, label="user bootstrap 95% band")
            ax.plot(x, g, "-o", color=C["blue"], ms=3.5, lw=2, label=f"real {q.replace('_', ' ')}")
            ax.plot(x[part], g[part], "o", mfc="white", mec=C["orange"], ms=7, mew=1.5, label="partial week")
            _ax_style(ax)
            ax.set_xlabel("week (Monday start, UTC)")
            ax.set_ylabel(YLAB[m].replace("gap", "absolute gap") if q == "abs_gap" else YLAB[m])
            t = f"{TITLE[m]}: {qn}, r/politics + r/PoliticalDiscussion, 53 weeks"
            if m == "vote" and q == "gap":
                t += "\nnegative = cross-side replies get lower visibility-corrected scores than same-side replies"
            if q == "abs_gap":
                t += "\nthe null of an absolute value is above zero by construction; compare the line with the grey band, not with 0"
            ax.set_title(t, loc="left")
            ax.legend(fontsize=8, loc="best", frameon=False)
            fig.tight_layout()
            p = RES / f"{'gap' if q == 'gap' else 'absgap'}_{m}.png"
            fig.savefig(p, dpi=130)
            plt.close(fig)
            made.append(p)
        fig, ax = plt.subplots(figsize=(11, 4.6))
        for q, col, lab in (("half_L", C["blue"], "half_L = L→R − L→L (left authors)"),
                            ("half_R", C["orange"], "half_R = R→L − R→R (right authors)")):
            ax.fill_between(x, df[f"{m}_{q}_boot_lo"].astype(float), df[f"{m}_{q}_boot_hi"].astype(float), color=col, alpha=0.15, lw=0)
            ax.plot(x, df[f"{m}_{q}"].astype(float), "-o", color=col, ms=3, lw=2, label=lab + " (band: user bootstrap 95%)")
        _ax_style(ax)
        ax.set_xlabel("week (Monday start, UTC)")
        ax.set_ylabel(YLAB[m].replace("gap", "half-gap"))
        t = f"{TITLE[m]}: the two halves of the gap"
        if m == "vote":
            t += " (negative = replies to the other side scored lower)"
        ax.set_title(t, loc="left")
        ax.legend(fontsize=8, frameon=False)
        fig.tight_layout()
        p = RES / f"halves_{m}.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        made.append(p)
    # vote variants
    if (RES / "vote_variants.csv").exists():
        v = pd.read_csv(RES / "vote_variants.csv")
        xv = pd.to_datetime(v["week_start"])
        fig, ax = plt.subplots(figsize=(11, 4.8))
        for col, c, lab in (("vote_gap_S1", C["blue"], "main"), ("vote_thread_gap", C["orange"], "within-thread"),
                            ("vote_user_week_gap", C["aqua"], "within-user (weekly fixed effect)"),
                            ("vote_parent_gap", C["violet"], "within-parent (both types present)")):
            if col in v:
                ax.plot(xv, v[col].astype(float), "-o", color=c, ms=2.5, lw=2, label=lab)
        wu = RES / "within_user.csv"
        if wu.exists():
            u = pd.read_csv(wu)
            u = u[(u.measure == "vote") & (u.min_replies == 3) & (u.weighting == "users_equal") & (u.period != "year")]
            ax.plot(pd.to_datetime(u["period"] + "-15"), u["avg"], "D", color=C["magenta"], ms=7, mec="white", mew=1.2,
                    label="within-user, monthly (S2, ≥3 + 3 replies)")
        _ax_style(ax)
        ax.set_xlabel("week (Monday start, UTC)")
        ax.set_ylabel("score / active authors gap\n(cross-side minus same-side)")
        ax.set_title("Vote score gap: main vs within-thread, within-user and within-parent\n"
                     "negative = replies to the other side are scored lower than replies to one's own side", loc="left")
        ax.legend(fontsize=8, frameon=False, ncol=2)
        fig.tight_layout()
        p = RES / "vote_variants.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        made.append(p)
    # left-dominance counts
    if (RES / "side_counts.csv").exists():
        sc = pd.read_csv(RES / "side_counts.csv")
        wk = sc[(sc.period != "year") & (sc.subreddit == "all")]
        xs = pd.to_datetime(wk["period"])
        fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), sharex=True)
        panels = [(("active_L", "active_R"), "distinct active authors per week (labelled)", "authors"),
                  (("replies_auth_L", "replies_auth_R"), "replies written, by author side", "replies"),
                  (("replies_tgt_L", "replies_tgt_R"), "replies received, by target side", "replies"),
                  (("replies_per_active_L", "replies_per_active_R"), "replies per active labelled author", "replies per author")]
        for ax, (cols, t, yl) in zip(axes.ravel(), panels):
            ax.plot(xs, wk[cols[0]], "-", color=C["blue"], lw=2, label="left (dem)")
            ax.plot(xs, wk[cols[1]], "-", color=C["orange"], lw=2, label="right (rep)")
            _ax_style(ax)
            ax.set_title(t, loc="left")
            ax.set_ylabel(yl)
            ax.legend(fontsize=8, frameon=False)
        yr = sc[(sc.period == "year") & (sc.subreddit == "all")].iloc[0]
        fig.suptitle(f"Who is active in r/politics + r/PoliticalDiscussion (label file: {int(yr['labelled_users_L']):,} left vs "
                     f"{int(yr['labelled_users_R']):,} right users; active over the year: {int(yr['active_L']):,} left vs "
                     f"{int(yr['active_R']):,} right)", fontsize=10, x=0.01, ha="left")
        fig.tight_layout()
        p = RES / "side_counts.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        made.append(p)
    # dictionary word drivers
    drv = INFO.get("drivers")
    if drv is not None:
        d = drv.head(15).iloc[::-1]
        wr = pd.read_csv(RES / "dictionary_word_rates.csv") if (RES / "dictionary_word_rates.csv").exists() else None
        fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), gridspec_kw={"width_ratios": [1, 1.4]})
        ax = axes[0]
        ax.barh(d["word"], d["share_of_gap"] * 100, color=C["blue"], height=0.6)
        _ax_style(ax, zero="x", dates=False)
        ax.set_xlabel("share of the pooled dictionary gap (%)")
        ax.set_title("Top 15 words driving the dictionary gap\n(results/gt2_v3_thread word-driver output)", loc="left")
        if wr is not None:
            ax = axes[1]
            ww = wr[(wr.kind == "word") & (wr.subreddit == "all")]
            words = list(d["word"])
            ys = np.arange(len(words))
            for j, (t, c) in enumerate(zip(L.TYPES, (C["blue"], C["aqua"], C["yellow"], C["orange"]))):
                vals = [float(ww[(ww.word == wd) & (ww.direction == t)]["mean_reply_rate"].iloc[0]) * 1000
                        if len(ww[(ww.word == wd) & (ww.direction == t)]) else np.nan for wd in words]
                ax.barh(ys - (j - 1.5) * 0.2, vals, height=0.18, color=c, label=t.replace("L", "L").replace("R", "R"))
            ax.set_yticks(ys)
            ax.set_yticklabels(words)
            _ax_style(ax, zero="x", dates=False)
            ax.set_xlabel("mean per-reply rate (per 1,000 tokens)")
            ax.set_title("Same words: rate by direction type (author→target)", loc="left")
            ax.legend(fontsize=8, frameon=False, title="direction", title_fontsize=8)
        else:
            axes[1].axis("off")
        fig.tight_layout()
        p = RES / "dictionary_word_drivers.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        made.append(p)
    # composite
    if (RES / "composite.csv").exists():
        cp = pd.read_csv(RES / "composite.csv")
        xc = pd.to_datetime(cp["week_start"])
        fig, ax = plt.subplots(figsize=(11, 4.6))
        for col, c, lab in (("composite_equal", C["blue"], "composite (equal weights)"),
                            ("composite_no_contro", C["orange"], "composite without the controversy flag"),
                            ("composite_equal_s20", C["grey"], "composite (equal), 20% sample")):
            if col in cp:
                ax.plot(xc, cp[col], "-o", color=c, ms=2.5, lw=2, label=lab)
        _ax_style(ax)
        ax.set_xlabel("week (Monday start, UTC)")
        ax.set_ylabel("mean z-score of sign-aligned excess")
        ax.set_title("Composite of dict gap, contro absolute gap and −vote gap (z over the 51 full weeks; higher = more cross-side hostility)", loc="left")
        ax.legend(fontsize=8, frameon=False)
        fig.tight_layout()
        p = RES / "composite.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
        made.append(p)
    import matplotlib.image as mpimg
    checks = {}
    for p in made:
        img = mpimg.imread(p)
        checks[p.name] = {"bytes": p.stat().st_size, "pixel_sd": round(float(img[..., :3].std()), 4)}
    L.write_json_atomic(checks, RUN / "plot_checks.json")
    return checks


# ============================================================================ S9 report
def fmt(x, nd=4):
    try:
        if x is None or (isinstance(x, float) and not np.isfinite(x)):
            return "n/a"
        if isinstance(x, (int, np.integer)) and not isinstance(x, bool):
            return f"{int(x):,}"
        ax = abs(float(x))
        if ax != 0 and (ax < 1e-3 or ax >= 1e5):
            return f"{float(x):.3e}"
        return f"{float(x):.{nd}f}"
    except Exception:
        return str(x)


def md_table(df, cols, names=None, nd=4) -> list[str]:
    names = names or cols
    out = ["| " + " | ".join(names) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(fmt(r[c], nd) if not isinstance(r[c], str) else r[c] for c in cols) + " |")
    return out


def stage_s9(ctx: dict):
    import pandas as pd
    Lr = ["# GT2 v4 compute bundle: report (exploratory, not frozen)", "",
          f"Generated by `scripts/gt2_v4/run.py` at {dt.datetime.now().isoformat(timespec='seconds')}; wall time "
          f"{(time.time() - S.started) / 60:.0f} min. Log `logs/gt2_v4.log`; checkpoints `runs/gt2_v4/`. No freeze file written.", "",
          "## Stage status", "", "| stage | what | status | minutes | budget | note |", "|---|---|---|---|---|---|"]
    for k in BUDGET:
        i = S.stage_info.get(k, {"status": "not run", "minutes": None, "budget_min": BUDGET[k], "note": ""})
        Lr.append(f"| {k} | {STAGE_NAMES[k]} | {i['status']} | {fmt(i['minutes'], 1)} | {i['budget_min']} | {i.get('note', '')} |")
    if S.cuts:
        Lr += ["", "Worker cuts: " + "; ".join(S.cuts)]
    if S.failed:
        Lr += ["", "Failed units (flagged, run continued): " + ", ".join(S.failed)]
    Lr += [""]
    w = ctx.get("w1")
    if w is not None:
        full = ~w["partial"].astype(bool)
        Lr += ["## S1. Shuffled baseline with both halves", "",
               "half_L = L→R − L→L (do left authors treat right targets differently from left targets?), half_R = R→L − R→R "
               "(the same for right authors), gap = (half_L + half_R) / 2, abs_gap = (|half_L| + |half_R|) / 2. "
               "Null: 100 label permutations per week (v3 seeds); band: 200 user-bootstrap draws.", "",
               "Excess (real minus the shuffled-label null mean) is the primary quantity; the raw value is shown alongside.", "",
               "| measure | quantity | mean excess (51 full weeks) | mean raw value | weeks z > 2 | weeks z < −2 | weeks boot band excludes 0 |",
               "|---|---|---|---|---|---|---|"]
        for m in L.MEASURES:
            for q in L.QN:
                z = pd.to_numeric(w[f"{m}_{q}_z"], errors="coerce")[full]
                lo, hi = w[f"{m}_{q}_boot_lo"].astype(float)[full], w[f"{m}_{q}_boot_hi"].astype(float)[full]
                Lr.append(f"| {m} | {q} | {fmt(w[f'{m}_{q}_excess'].astype(float)[full].mean())} | "
                          f"{fmt(w[f'{m}_{q}'].astype(float)[full].mean())} | {int((z > 2).sum())} | {int((z < -2).sum())} | "
                          f"{int(((lo > 0) | (hi < 0)).sum())} |")
        Lr += ["", "Reproduction of v3 (max absolute difference over 53 weeks):", ""]
        for tag in ("full", "s20"):
            rp = ctx.get(f"repro_{tag}")
            if rp:
                Lr.append(f"- {tag}: " + "; ".join(f"{m} gap {rp[m]['gap']:.2e}, excess {rp[m]['excess']:.2e}, boot_lo {rp[m]['boot_lo']:.2e}, "
                                                    f"perms {rp[m]['perms']:.2e}" for m in L.MEASURES))
        exact = all(ctx.get("repro_full", {}).get(m, {}).get("gap", 1) < 1e-12 and ctx.get("repro_full", {}).get(m, {}).get("excess", 1) < 1e-12
                    for m in L.MEASURES)
        opp = {m: int((np.sign(w[f"{m}_half_L"].astype(float)) != np.sign(w[f"{m}_half_R"].astype(float)))[full].sum()) for m in L.MEASURES}
        Lr += ["", "**What this means.** " + ("The rerun reproduces v3 exactly (same unit, seeds and permutations), so the halves can be read "
               "against the published gap. " if exact else "The rerun does NOT reproduce v3 to machine precision; see the differences above; the new numbers are used. ")
               + "Weeks (of 51) in which the two halves have opposite signs: " + ", ".join(f"{m} {opp[m]}" for m in L.MEASURES)
               + ". Where halves disagree in sign, the signed gap understates how differently each side treats the other, and abs_gap is the "
               "better summary; where they agree, gap and abs_gap coincide.", ""]
    u = ctx.get("wu")
    if u is not None and len(u):
        y = u[u.period == "year"]
        Lr += ["## S2. Within-user check", "",
               "Per user: mean on cross-side replies minus mean on same-side replies (pooled over the year; users with at least k "
               "cross- and k same-side replies), averaged within left and right users, then over the two sides. Null: labels permuted "
               "among users (100); band: users resampled (200).", ""]
        Lr += md_table(y, ["measure", "min_replies", "weighting", "left_users", "right_users", "avg", "avg_z", "avg_boot_lo", "avg_boot_hi",
                           "main_gap_period", "n_users_L", "n_users_R", "n_replies_L", "n_replies_R"],
                       ["measure", "k", "weighting", "left users", "right users", "average", "z", "boot lo", "boot hi", "main pooled gap",
                        "users L", "users R", "replies L", "replies R"])
        mo = u[(u.period != "year") & (u.min_replies == 3) & (u.weighting == "users_equal")]
        Lr += ["", "Monthly (k = 3, users equal): months with |z| > 2 per measure: " +
               ", ".join(f"{m} {int((mo[mo.measure == m]['avg_z'].abs() > 2).sum())}/{int((mo.measure == m).sum())}" for m in L.MEASURES), ""]
        yy = y[(y.min_replies == 3) & (y.weighting == "users_equal")].set_index("measure")
        txt = []
        for m in L.MEASURES:
            if m in yy.index:
                r = yy.loc[m]
                same = np.sign(r["avg"]) == np.sign(r["main_gap_period"])
                txt.append(f"{m}: within-user {fmt(r['avg'])} vs pooled {fmt(r['main_gap_period'])} "
                           f"({fmt(r['avg'] / r['main_gap_period'], 2)}x, {'same sign' if same else 'OPPOSITE sign'}, z {fmt(r['avg_z'], 1)})")
        Lr += ["**What this means.** Comparing each user with themselves removes who-replies-to-whom composition (e.g. a few very "
               "active users who mostly reply across). " + "; ".join(txt) + ". A within-user value close to the pooled gap means the gap "
               "is behaviour that changes with the target, not a mix of different kinds of users.", ""]
    v = ctx.get("s3")
    if v is not None and len(v):
        Lr += ["## S3. Vote variants", "", "Compared with the main vote gap (S1) over the 51 full weeks (the monthly within-user row: 12 full months). "
               "The percentile variant is in percentile units, so its ratio is not comparable; use sign share and Spearman.", ""]
        v = v.copy()
        for c_ in ("excess_mean_variant", "excess_ratio_of_means", "excess_same_sign_share", "excess_spearman"):
            if c_ not in v:
                v[c_] = np.nan
        Lr += md_table(v, ["label", "excess_mean_variant", "excess_ratio_of_means", "excess_same_sign_share", "excess_spearman",
                           "mean_variant", "ratio_of_means", "n_weeks", "weeks_below_null", "mean_z"],
                       ["variant", "mean excess", "ratio to main (excess)", "same sign (excess)", "Spearman (excess)",
                        "mean raw gap", "ratio (raw)", "n", "weeks z < −2", "mean z"], nd=3)
        th = v[v.variant == "vote_thread"]
        Lr += ["", "**What this means.** " + (f"The within-thread variant keeps {fmt(100 * th['excess_ratio_of_means'].iloc[0], 0)}% of the main excess "
               "(earlier: 81%). " if len(th) else "") + "Variants that stay negative with a high same-sign share show the vote penalty "
               "for cross-side replies is not produced by which threads, parents or users the replies sit in; a variant that shrinks "
               "towards zero points to where the main gap comes from.", ""]
    t4 = ctx.get("s4")
    if t4 is not None and len(t4):
        Lr += ["## S4. Thread-size weighting of the within-thread variant", "",
               "`proportional_to_replies` = every reply counts once (the existing within-thread variant); `equal_per_thread` = each "
               "thread counts once; `sqrt_replies` = thread weight ∝ √(labelled replies). Shares: contribution of the largest 1% / 10% "
               "of threads (by labelled replies) to each week's gap (median over full weeks; can exceed 1 or be negative when other "
               "threads pull the other way).", ""]
        Lr += md_table(t4, ["measure", "thread_weight", "excess_mean_variant", "excess_ratio_of_means", "excess_spearman",
                            "excess_same_sign_share", "weeks_outside_null_2sd",
                            "median_share_top1", "median_share_top10", "median_replies_top10"],
                       ["measure", "weighting", "mean excess", "ratio to reply-weighted (excess)", "Spearman (excess)",
                        "same sign", "weeks |z|>2",
                        "share top 1%", "share top 10%", "replies in top 10%"], nd=3)
        Lr += ["", "**What this means.** If the equal-per-thread gap is much smaller than the reply-weighted one, the gap lives in a "
               "few large threads (the megathreads); the top-1% share says how concentrated it is.", ""]
    s5 = ctx.get("s5")
    if s5 is not None:
        df5, wr, sm5, extra = s5
        Lr += ["## S5. Dictionary extras", "", f"(a) Removing the 10 biggest contributors ({', '.join(extra['top10_removed'])}; from "
               f"`{extra['top10_source']}`). (c) {extra['n_unmatchable']} of {extra['n_entries']} entries can never match the tokeniser "
               f"(letters and apostrophes only): {', '.join(extra['unmatchable_entries'])}. Dropping them changes nothing by construction; "
               f"a hyphen-aware count finds them {extra['occurrences']:,} times in {extra['labelled_replies_containing_one']:,} labelled replies "
               "(`dict_hyphen_aware` adds those hits to the numerator, denominator unchanged).", ""]
        if len(sm5):
            Lr += md_table(sm5, ["variant", "excess_mean_variant", "excess_ratio_of_means", "excess_same_sign_share", "excess_spearman",
                                 "mean_variant", "weeks_outside_null_2sd", "max_abs_diff_vs_main"],
                           ["variant", "mean excess", "ratio to main (excess)", "same sign", "Spearman (excess)", "mean raw gap",
                            "weeks |z|>2", "max |raw diff|"], nd=4)
        pooled = wr[(wr.kind == "pooled")]
        piv = pooled.pivot(index="subreddit", columns="direction", values="mean_reply_rate").reset_index()
        Lr += ["", "(b) Mean per-reply dictionary rate by direction type:", ""] + md_table(piv, ["subreddit"] + list(L.TYPES), nd=5)
        nt = sm5[sm5.variant == "dict_no_top10"] if len(sm5) else []
        keep = float(nt["excess_ratio_of_means"].iloc[0]) if len(nt) else np.nan
        Lr += ["", "**What this means.** " + (f"Without the top 10 words the gap keeps {fmt(100 * keep, 0)}% of its size. " if len(nt) else "")
               + ("So most of the dictionary gap comes from a handful of words (several of them topic words such as Muslims, ISIS, gun, "
                  "violence) that cross-side exchanges use more; it is weak evidence of broadly more hostile language. "
                  if np.isfinite(keep) and keep < 0.5 else
                  "So the gap is spread over many dictionary words and does not hinge on a few topic words. " if np.isfinite(keep) else "")
               + "Compare the per-direction table: if LR, RL and RR are all above LL, part of the gap is a left-to-left baseline effect.", ""]
    sc = ctx.get("s6")
    if sc is not None:
        yr = sc[sc.period == "year"].set_index("subreddit")
        Lr += ["## S6. Does the left dominate these subreddits?", ""]
        cols = ["active_all", "active_L", "active_R", "share_active_labelled", "replies_auth_L", "replies_auth_R", "replies_tgt_L", "replies_tgt_R",
                "replies_per_active_L", "replies_per_active_R", "mean_score_L", "mean_score_R", "mean_contro_L", "mean_contro_R",
                "n_LL", "n_LR", "n_RL", "n_RR"]
        Lr += ["| quantity | all | politics | PoliticalDiscussion |", "|---|---|---|---|"]
        Lr.append(f"| labelled users in the label file (L / R) | {yr.loc['all', 'labelled_users_L']:,} / {yr.loc['all', 'labelled_users_R']:,} | | |")
        for c in cols:
            Lr.append(f"| {c} | " + " | ".join(fmt(yr.loc[s, c], 3) for s in ("all", "politics", "PoliticalDiscussion")) + " |")
        a = yr.loc["all"]
        Lr += ["", "**What can and cannot be concluded.** The label file has more right than left users "
               f"({a['labelled_users_L']:,} vs {a['labelled_users_R']:,}), but it counts everyone who received a label, not who is active "
               "in these two subreddits. "
               f"Inside the venue over the year, {fmt(a['active_L'])} left vs {fmt(a['active_R'])} right labelled users were active "
               f"(ratio {fmt(a['active_L'] / a['active_R'], 2)}); left authors wrote {fmt(a['replies_auth_L_over_R'], 2)}x as many replies "
               f"and received {fmt(a['replies_tgt_L_over_R'], 2)}x as many; per active author {fmt(a['replies_per_active_L'], 1)} vs "
               f"{fmt(a['replies_per_active_R'], 1)} replies. So the left dominates the *conversation* of the labelled users. What cannot be "
               f"concluded: only {fmt(100 * a['share_active_labelled'], 0)}% of active authors carry a label, so the unlabelled majority's "
               "lean is unknown, and labelling rates may differ by side (a right-leaning user who posts in right-wing subreddits is easier "
               "to label). The counts describe the labelled subset, not the whole subreddit.", ""]
    cp = ctx.get("s7")
    if cp is not None:
        out, mat, rel, wts = cp
        Lr += ["## S7. Composite sensitivity", "",
               "Weekly excess per series, sign-aligned (vote × −1, so higher = more cross-side penalty everywhere), z-scored over the 51 full weeks. "
               f"Reliability = Spearman between full and 20% weekly series. Reliability weights used: {', '.join(f'{k} {v:.2f}' for k, v in wts.items())}.", "",
               "| series | reliability (full vs 20%) |", "|---|---|"]
        Lr += [f"| {k} | {fmt(v, 3)} |" for k, v in rel.items()]
        Lr += ["", "Spearman matrix (51 full weeks):", "", "| | " + " | ".join(mat.columns) + " |", "|---|" + "---|" * len(mat.columns)]
        for i, r in mat.iterrows():
            Lr.append(f"| {i} | " + " | ".join(fmt(x, 2) for x in r) + " |")
        Lr += ["", "**What this means.** A composite only adds information if its parts move together; low or negative off-diagonal "
               "Spearman values mean the three measures track different things and an average would blur them. The composite's own "
               "full-vs-20% reliability says whether it is more stable than its best single part.", ""]
    Lr += report_s7b_s7c(ctx)
    pc = ctx.get("s8")
    if pc:
        Lr += ["## S8. Plots", "", "| file | bytes | pixel sd (0 = blank) |", "|---|---|---|"] + \
              [f"| `{k}` | {v['bytes']:,} | {v['pixel_sd']} |" for k, v in pc.items()] + [""]
    Lr += ["## Judgement calls", "",
           "- **Compact tables (stage S0, not in the brief).** v3 kept no per-reply shards of the labelled unit (only raw score/"
           "controversiality/author shards in `runs/gt2_v3/shards/`), so S0 rebuilds the unit per week from the edges with v3's "
           "code path (labels set=main, dem = L, rep = R, heavy posters of the week unlabelled at both ends, raw shards for score, "
           "controversiality and active authors) into `runs/gt2_v4/compact/`. The 20% sample is the same rows filtered to the sample's comment ids.",
           "- **Seeds.** S1 uses the week as the seed (v3); S3 and S4 use `thread:<week>` (the v3 within-thread run), so their "
           "main/within-thread numbers reproduce the earlier outputs; S3's own `vote_main` therefore has a different null draw "
           "from S1 (same real gap), and S3 comparisons use S1's gap. S2 uses the fixed seed `v4s2`.",
           "- **S2.** Users are the authors (sources); qualification (k cross and k same replies) is recomputed under each permutation; "
           "periods = calendar month of the reply's timestamp (UTC), so 2015-12 has four days and is left out of comparisons. "
           "`min_n` weights each user by min(n_cross, n_same).",
           "- **S3 (a) within-parent.** All replies to one parent share its author as target, so within-parent compares left with right "
           "repliers to the same comment. Main version keeps parents with at least one cross- and one same-side reply (recomputed in "
           "every permutation); `vote_parent_loose` keeps parents with >= 2 labelled replies (label-free) for comparison.",
           "- **S3 (b) percentile.** Rank of the reply's raw score among all venue replies of its thread in that week (average ties); "
           "NaN in threads with < 2 scored replies. **(c)** monthly from S2 plus a weekly within-user fixed-effect version "
           "(`vote_user_week`: users with >= 1 cross and >= 1 same reply that week, demeaned within user). **(d)** OLS of vote on "
           "log(all venue replies in the thread that week) within week over the labelled unit; gap on residuals.",
           "- **S4.** 'Equal-weight within-thread gap' in the brief is read as the existing within-thread variant, where every reply "
           "counts once (= thread weight proportional to replies); the comparison baseline is that variant. Top threads ranked by "
           "labelled replies with a valid value.",
           "- **S5.** Top-10 list from `results/gt2_v3_thread/check_b_word_drivers.csv` (by contribution). Removing a word removes its "
           "matches from the numerator; tokens stay in the denominator. Per-word rates: mean over replies of (word count / tokens).",
           "- **S6.** Activity and reply counts use the raw labels (no heavy-poster exclusion), on all venue replies; direction counts "
           "are the labelled unit (heavy posters excluded) as in v3. Active authors come from the raw comment shards (all venue "
           "comments, including top-level); year values are distinct authors over the 53 weeks.",
           "- **S7.** contro enters the composite as its absolute gap (per the brief), dict and vote as signed gaps; vote_abs is shown "
           "in the matrix unaligned (an absolute value has no direction).",
           "- **Safety.** Six workers max, below-normal priority; Governor, PAUSE_ALL, RAM, disk (absolute and percentage rule), "
           "CPU checks before every task and every 2 minutes; vLLM throughput check every 10 minutes."]
    if S.notes:
        Lr += ["", "## Notes from the run", ""] + [f"- {n}" for n in S.notes]
    (RES / "REPORT.md").write_text("\n".join(Lr) + "\n", encoding="utf-8")
    write_manifest()
    try:
        write_numbers(ctx)
    except Exception as e:
        note(f"NUMBERS.md could not be written: {type(e).__name__}: {e}")


MANIFEST = {
    "weekly_v4.csv": "One row per week (53). week_start (Monday, UTC), partial (first/last week), n_* counts of the labelled unit by "
                     "direction type, then per measure m in dict/contro/vote: m_LL..m_RR (type means), and for q in half_L, half_R, gap, "
                     "abs_gap: m_q (real), m_q_null_mean, m_q_null_sd (100 label permutations), m_q_excess (real − null mean), m_q_z "
                     "(excess / null sd), m_q_boot_lo/hi (user bootstrap 2.5/97.5%); m_n_valid; m_gap_v3, m_excess_v3 (v3 values for the "
                     "reproduction check); active_politics/active_PoliticalDiscussion (vote denominators). Signs: half_L = L→R − L→L, "
                     "half_R = R→L − R→R; positive = more on cross-side replies. For vote, negative = cross-side replies scored lower.",
    "weekly_v4_s20.csv": "Same as weekly_v4.csv on the 20% sample (no active-author columns).",
    "permutations_v4.csv": "week_start, perm (0-99), m_q for every measure and quantity: the value under each label permutation.",
    "permutations_v4_s20.csv": "Same for the 20% sample.",
    "within_user.csv": "measure, period (year or YYYY-MM by reply timestamp), min_replies (3 or 5), weighting (users_equal | min_n), "
                       "left_users / right_users / avg (mean over users of cross-mean − same-mean) each with _null_mean, _null_sd, _excess, "
                       "_z, _boot_lo, _boot_hi; main_gap_period (pooled typed-means gap over the same replies); n_users_L/R, n_replies_L/R "
                       "(qualifying users and the replies they cover).",
    "vote_variants.csv": "One row per week: vote_gap_S1 (main), and for each variant (vote_main, vote_thread, vote_parent, vote_parent_loose, "
                         "vote_pct, vote_user_week, vote_resid_threadsize): _gap, _gap_null_mean, _gap_null_sd, _gap_excess, _gap_z, "
                         "_gap_boot_lo/hi, _half_L, _half_R, _abs_gap, _n_valid; vote_resid_threadsize_beta (slope on log thread size); "
                         "vote_parent_n_parents. Units: score / active authors, except vote_pct (percentile 0-1). Negative = cross-side lower.",
    "vote_variants_summary.csv": "variant, label, mean_variant, mean_main, ratio_of_means, same_sign_share, spearman, n_weeks, "
                                 "weeks_outside_null_2sd, weeks_below_null, mean_z, unit (51 full weeks; monthly row: 12 months).",
    "thread_weights.csv": "Long: week_start, partial, measure, thread_weight (proportional_to_replies | equal_per_thread | sqrt_replies), "
                          "gap and its null/excess/z/boot, half_L, half_R, abs_gap(+excess, z), n_valid, n_threads, share_top1/top10 "
                          "(share of the week's gap from the largest 1%/10% of threads), replies_top1/top10 (their share of replies).",
    "thread_weights_summary.csv": "Per measure and weighting: comparison with the reply-weighted within-thread gap and median shares.",
    "dictionary_extras.csv": "Long: week_start, partial, variant (dict_main, dict_no_top10, dict_no_unmatchable, dict_hyphen_aware), gap with "
                             "null/excess/z/boot, half_L, half_R, abs_gap, abs_gap_excess, n_valid.",
    "dictionary_extras_summary.csv": "Per variant: comparison with dict_main over the 51 full weeks.",
    "dictionary_word_rates.csv": "kind (pooled | word), subreddit (all | politics | PoliticalDiscussion), word, direction (LL, LR, RL, RR = "
                                 "author side → target side), mean_reply_rate, token_rate, n_replies_with_tokens, n_tokens, n_matches (year).",
    "dictionary_unmatchable.json": "Entries that can never match, counts of hyphen-aware occurrences, top-10 list used.",
    "side_counts.csv": "period (week or year), partial, subreddit (all | politics | PoliticalDiscussion): active_all/L/R (distinct authors; "
                       "L/R = labelled), share_active_labelled, replies_auth_L/R/U (replies by author side), replies_tgt_L/R/U (by target "
                       "side), sum/n/mean score and controversiality by author side, replies_per_active_L/R, threads_with_labelled, "
                       "sum_thread_L/R, replies_per_labelled_thread_L/R, threads_L/R_majority, n_LL..n_RR (labelled unit), "
                       "labelled_users_L/R (label file), L-over-R ratios.",
    "composite.csv": "week_start, partial, z_* (z-scored sign-aligned weekly excess: dict_gap, dict_abs, contro_gap, contro_abs, "
                     "vote_gap_aligned = −vote excess, vote_abs), composite_equal, composite_reliability, composite_no_contro, and their "
                     "_s20 versions. Higher = more cross-side penalty.",
    "composite_spearman.csv": "Spearman matrix of the z series and composites (51 full weeks).",
    "composite_reliability.csv": "series, reliability_spearman_full_vs_s20.",
    "gap_<m>.png / absgap_<m>.png": "Weekly real gap / absolute gap with null band (mean ± 2 sd) and bootstrap band.",
    "halves_<m>.png": "half_L and half_R with bootstrap bands.",
    "vote_variants.png": "Main vs within-thread, within-user (weekly and monthly) and within-parent vote gaps.",
    "side_counts.png": "Weekly active authors, replies written, replies received and replies per author by side.",
    "dictionary_word_drivers.png": "Top-15 word contributions and their per-direction rates.",
    "composite.png": "Composite series (full, without contro, 20% sample).",
    "REPORT.md": "This run's report.",
    "weekly_v4_odd.csv / weekly_v4_even.csv": "S1 quantities on the two halves of the replies split by crc32(comment_id) parity "
                                               "(independent halves, used for split-sample reliability).",
    "reliability.csv": "series (z_* and composites), smoothing_weeks (1, 2, 4; centred rolling mean), kind (level | change = "
                       "week-to-week difference): split-half Spearman and Pearson (odd vs even), Spearman-Brown corrected values "
                       "(full-data reliability), noise_share = 1 − Spearman-Brown Pearson, full-vs-20% Spearman/Pearson (NOT independent: "
                       "the 20% sample is a subset of the full data), and for change rows the persistence baselines on the full series: "
                       "MAE/RMSE of forecast change = 0 and of forecast change = last change. Units: z (sd of the weekly excess over 51 weeks).",
    "hypothesis_tests.csv": "hypothesis (H1-H4), evidence, measure, statistic, direction (+1, −1, 0 = two-sided; fixed before looking), "
                            "value, null_mean, null_sd, excess, z, ci_lo, ci_hi (pooled user bootstrap 95%), weeks_outside_share "
                            "(share of full weeks, or months for S2 rows, outside the 2-sd null band in the stated direction), "
                            "n_periods, verdict (supported | not supported | unclear | descriptive), source, note.",
    "hypothesis_weekly.csv": "Per week: every S7c weekly quantity (value, null_mean, null_sd, excess, z, boot_lo, boot_hi) as <key>_<field>.",
    "NUMBERS.md": "Every figure used by the notes document with the file and column it came from.",
}


def write_manifest():
    Lm = ["# MANIFEST_DRAFT: results/gt2_v4/ (draft; the final ground-truth document comes after the decisions)", "",
          "Unit: replies in r/politics + r/PoliticalDiscussion with both author (source) and target labelled (set=main; dem = L, rep = R; "
          "heavy posters of the week unlabelled). Direction types: LL, LR, RL, RR = author side → target side. "
          "gap = ((LR − LL) + (RL − RR)) / 2; positive = higher on cross-side replies. Measures: dict = dictionary tokens / tokens; "
          "contro = controversiality flag (0/1); vote = reply score / distinct active authors in that subreddit that week "
          "(negative gap = cross-side replies scored lower). 53 weeks, first and last partial. Null = 100 label permutations; "
          "band = 200 user-bootstrap draws (95%).", "", "| file | present | columns and conventions |", "|---|---|---|"]
    for f, d in MANIFEST.items():
        pres = "yes" if ("<" in f or (RES / f).exists()) else "no"
        Lm.append(f"| `{f}` | {pres} | {d} |")
    (RES / "MANIFEST_DRAFT.md").write_text("\n".join(Lm) + "\n", encoding="utf-8")


# ============================================================================ main
INFO: dict = {}


def acquire_lock() -> bool:
    lock = RUN / "lock"
    if lock.exists():
        try:
            import psutil
            pid = int(lock.read_text().strip() or 0)
            if pid and pid != os.getpid() and psutil.pid_exists(pid) and "python" in psutil.Process(pid).name().lower():
                log(f"another run.py is running (pid {pid}); exiting")
                return False
        except Exception:
            pass
    lock.write_text(str(os.getpid()))
    return True


def pipeline() -> int:
    import pandas as pd
    global INFO
    INFO = inputs()
    log(f"inputs: {len(INFO['weeks'])} weeks, {len(INFO['words'])} dictionary entries, top10 {INFO['top10']}, "
        f"labels L {INFO['n_dem']:,} / R {INFO['n_rep']:,}")
    ctx: dict = {}
    t0 = time.time()
    if gate("S0"):
        stage_s0(INFO)
    else:
        record("S0", t0, "paused", S.blocked)
    # S1
    st = week_stage("S1", L.s1_week, tags=("full", "s20"))
    if any(ckpath("S1", "full", w).exists() for w in INFO["weeks"]):
        ctx["w1"], ctx["repro_full"] = assemble_s1("full")
        if any(ckpath("S1", "s20", w).exists() for w in INFO["weeks"]):
            _, ctx["repro_s20"] = assemble_s1("s20")
    log(f"S1 status {st}")
    stage_s2()
    if (RES / "within_user.csv").exists():
        ctx["wu"] = pd.read_csv(RES / "within_user.csv")
    week_stage("S3", L.s3_week)
    if any(ckpath("S3", "full", w).exists() for w in INFO["weeks"]):
        _, ctx["s3"] = assemble_s3(ctx.get("w1"))
    week_stage("S4", L.s4_week)
    if any(ckpath("S4", "full", w).exists() for w in INFO["weeks"]):
        _, ctx["s4"] = assemble_s4()
    week_stage("S5", L.s5_week)
    if any(ckpath("S5", "full", w).exists() for w in INFO["weeks"]):
        ctx["s5"] = assemble_s5()
    ctx["s6"] = parent_stage("S6", stage_s6)
    if (RES / "weekly_v4.csv").exists():
        ctx["s7"] = parent_stage("S7", stage_s7)
    # S7b: independent odd/even halves, then reliability and persistence baselines
    week_stage("S7b", L.s1_week, tags=("odd", "even"))
    for tag in ("odd", "even"):
        if any(ckpath("S7b", tag, w).exists() for w in INFO["weeks"]):
            assemble_s1(tag, stage="S7b")
    if (RES / "weekly_v4.csv").exists():
        t7 = time.time()
        try:
            ctx["s7b"] = stage_s7b((ctx.get("s7") or (None, None, None, None))[3])
            S.stage_info["S7b"]["note"] += "; reliability.csv written"
        except Exception as e:
            log("ERROR S7b analysis " + traceback.format_exc()[-2500:])
            record("S7b", t7, "failed", f"{type(e).__name__}: {e}")
    stage_s7c(ctx)
    if (RES / "weekly_v4.csv").exists():
        ctx["s8"] = parent_stage("S8", stage_s8)
    t9 = time.time()
    stage_s9(ctx)   # always written, even when earlier stages paused
    record("S9", t9, "ok")
    stage_s9(ctx)   # again so the S9 row shows in the report
    return 0


def main() -> int:
    global GOV, SAFE
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--selftest", type=int, default=0, help="N weeks into runs/gt2_v4/selftest (gate bypassed, 2 workers)")
    args = ap.parse_args()
    if args.selftest:
        global RES, RUN, CDIR, CK, MAXW, WEEK_LIMIT, STATUS
        RUN = DBASE / "tmp" / "gt2_v4_selftest"
        RES, CDIR, CK = RUN / "results", RUN / "compact", RUN / "ck"
        MAXW, WEEK_LIMIT = 2, args.selftest
        STATUS = RUN / "status.json"
    SAFE = Safety()
    if args.preflight:
        ok, why, d = SAFE.check()
        print(json.dumps({"ok": ok, "why": why, **d, "disk_pct_rule": SAFE.disk_pct_rule}))
        return 0 if ok else 2
    for d in (RES, RUN, CDIR, CK, STATUS.parent):
        d.mkdir(parents=True, exist_ok=True)
    if not acquire_lock():
        return 3
    L.belownormal()
    if not (RUN / "workers.txt").exists():
        (RUN / "workers.txt").write_text(str(MAXW))
    log(f"gt2_v4 run.py start pid={os.getpid()} python={sys.executable}")
    try:
        import yaml
        from src.prep_jobs.governor import Governor
        guard = yaml.safe_load((ROOT / "config/prep_jobs.yaml").read_text(encoding="utf-8"))["load_guard"]
        GOV = Governor(guard, RUN, RUNS, RUN)   # output_dir on D: its disk rule now looks at D (approved)
        GOV.start()
        log(f"Governor loaded (disk rule on {RUN.drive}): {GOV.snapshot()}")
    except Exception as e:
        note(f"Governor could not be loaded ({type(e).__name__}: {e}); own checks only")
    SAFE.start()
    stop = threading.Event()
    threading.Thread(target=status_loop, args=(stop,), daemon=True).start()
    threading.Thread(target=vllm_loop, args=(stop,), daemon=True).start()
    heartbeat()
    try:
        rc = pipeline()
        S.state = "done"
        return rc
    except Exception as e:
        S.state = "failed"
        S.last_error = f"{type(e).__name__}: {e}"
        log("FATAL " + traceback.format_exc())
        return 1
    finally:
        try:
            L.write_json_atomic(build_status(), STATUS)
        except Exception:
            pass
        stop.set()
        log("gt2_v4 run.py end")





# ============================================================================ S7b: weekly noise
SERIES = {"dict_gap": ("dict_gap_excess", 1), "dict_abs": ("dict_abs_gap_excess", 1), "contro_gap": ("contro_gap_excess", 1),
          "contro_abs": ("contro_abs_gap_excess", 1), "vote_gap_aligned": ("vote_gap_excess", -1), "vote_abs": ("vote_abs_gap_excess", 1)}
PARTS = ["dict_gap", "contro_abs", "vote_gap_aligned"]


def composite_frame(df, wts=None):
    import pandas as pd
    full = ~df["partial"].astype(bool)
    out = pd.DataFrame({"week_start": df["week_start"], "partial": df["partial"]})
    for k, (col, sg) in SERIES.items():
        x = sg * pd.to_numeric(df[col], errors="coerce")
        out[f"z_{k}"] = (x - x[full].mean()) / x[full].std(ddof=1)
    w = np.array([(wts or {}).get(k, 1 / 3) for k in PARTS], float)
    w = w / w.sum() if w.sum() > 0 else np.ones(3) / 3
    out["composite_equal"] = out[[f"z_{k}" for k in PARTS]].mean(axis=1)
    out["composite_reliability"] = (out[[f"z_{k}" for k in PARTS]] * w).sum(axis=1, min_count=3)
    out["composite_no_contro"] = out[["z_dict_gap", "z_vote_gap_aligned"]].mean(axis=1)
    return out


def _pearson(a, b):
    import pandas as pd
    a, b = pd.Series(a).reset_index(drop=True), pd.Series(b).reset_index(drop=True)
    m = a.notna() & b.notna()
    return float(np.corrcoef(a[m], b[m])[0, 1]) if m.sum() >= 5 else np.nan


def _sb(r):
    return 2 * r / (1 + r) if np.isfinite(r) and r > -1 else np.nan


def stage_s7b(wts):
    import pandas as pd
    src = {"full": "weekly_v4.csv", "s20": "weekly_v4_s20.csv", "odd": "weekly_v4_odd.csv", "even": "weekly_v4_even.csv"}
    Z = {k: composite_frame(pd.read_csv(RES / f), wts) for k, f in src.items() if (RES / f).exists()}
    full = ~Z["full"]["partial"].astype(bool)
    names = [c for c in Z["full"].columns if c.startswith("z_") or c.startswith("composite")]
    rows = []
    for name in names:
        for sm in (1, 2, 4):
            for kind in ("level", "change"):
                def prep(z):
                    x = z.loc[full.to_numpy(), name].reset_index(drop=True)
                    if sm > 1:
                        x = x.rolling(sm, center=True, min_periods=sm).mean()
                    return x.diff() if kind == "change" else x
                row = {"series": name, "smoothing_weeks": sm, "kind": kind}
                if "odd" in Z and "even" in Z:
                    a, b = prep(Z["odd"]), prep(Z["even"])
                    rs, n = spear(a, b)
                    rp = _pearson(a, b)
                    row.update({"split_spearman": rs, "split_pearson": rp, "split_n": n, "sb_spearman": _sb(rs),
                                "sb_pearson": _sb(rp), "noise_share": 1 - _sb(rp) if np.isfinite(_sb(rp)) else np.nan})
                if "s20" in Z:
                    a, b = prep(Z["full"]), prep(Z["s20"])
                    row.update({"full_vs_s20_spearman": spear(a, b)[0], "full_vs_s20_pearson": _pearson(a, b)})
                if kind == "change":
                    y = prep(Z["full"]).dropna().reset_index(drop=True)
                    e1 = y.diff().dropna()
                    row.update({"sd_change": float(y.std(ddof=1)), "mae_change0": float(y.abs().mean()),
                                "rmse_change0": float(np.sqrt((y ** 2).mean())), "mae_lastchange": float(e1.abs().mean()),
                                "rmse_lastchange": float(np.sqrt((e1 ** 2).mean())), "n_changes": int(len(y))})
                rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(RES / "reliability.csv", index=False)
    return out


# ============================================================================ S7c: hypothesis tests
RULE = ("Rule fixed before looking: a statement is 'supported' if the real value is outside the null band (2 sd) in the "
        "stated direction in at least 75% of full weeks (months for the S2 rows), or the pooled user-bootstrap 95% interval "
        "excludes 0 in the stated direction; 'not supported' if the interval does not exclude 0 in that direction (or excludes "
        "it in the opposite one) and fewer than 25% of weeks are outside the band; otherwise 'unclear'. Directions: H1 = same "
        "sign as the pooled main gap of that measure; H2 = positive (left half larger); H3 = two-sided; H4 = left share above 0.5.")


def verdict(zs, lo, hi, direction):
    zs = np.asarray([z for z in zs if z is not None and np.isfinite(z)], float)
    lo = np.nan if lo is None else lo
    hi = np.nan if hi is None else hi
    if direction > 0:
        out, ci, wrong = zs > 2, lo > 0, hi < 0
    elif direction < 0:
        out, ci, wrong = zs < -2, hi < 0, lo > 0
    else:
        out, ci, wrong = np.abs(zs) > 2, (lo > 0) or (hi < 0), False
    share = float(out.mean()) if len(zs) else np.nan
    if not wrong and ((np.isfinite(share) and share >= 0.75) or ci):
        v = "supported"
    elif wrong or (not ci and (not np.isfinite(share) or share < 0.25)):
        v = "not supported"
    else:
        v = "unclear"
    return v, share, len(zs)


def tercile_cuts():
    import pandas as pd
    tn = np.concatenate([L.load_compact(CDIR, "full", w, ["thread_n_all"])["thread_n_all"].to_numpy()
                         for w in INFO["weeks"] if week_ready(w)])
    return [float(x) for x in np.quantile(tn, [1 / 3, 2 / 3])]


def stage_s7c(ctx):
    import pandas as pd
    t0 = time.time()
    if not gate("S7c"):
        record("S7c", t0, "paused", S.blocked)
        return
    cuts = tercile_cuts()
    weeks = [w for w in INFO["weeks"] if week_ready(w)]
    pre = [{"key": f"S7c:pool:{m}", "fn": H.h_pooled,
            "arg": {"measure": m, "weeks": weeks, "cdir": str(CDIR), "cuts": cuts, "labels_path": str(LABELS),
                    "out": str(ckpath("S7c", "pool", m))}}
           for m in ("dict", "vote", "contro") if not ckpath("S7c", "pool", m).exists()]
    st = week_stage("S7c", H.h_week, extra={"cuts": cuts}, pre_tasks=pre)
    try:
        ctx["s7c"] = assemble_s7c(ctx, cuts)
        S.stage_info["S7c"]["note"] += f"; thread-size tercile cuts {cuts}"
    except Exception as e:
        log("ERROR S7c assembly " + traceback.format_exc()[-3000:])
        record("S7c", t0, "failed", f"{type(e).__name__}: {e}")
    log(f"S7c status {st}")


def assemble_s7c(ctx, cuts):
    import pandas as pd
    from scipy.stats import spearmanr
    wrows = []
    for w in INFO["weeks"]:
        r = load_ck("S7c", "full", w) or {}
        row = {"week_start": w, "partial": w in (INFO["weeks"][0], INFO["weeks"][-1])}
        for k, d in (r.get("derived") or {}).items():
            for f, v in d.items():
                row[f"{k}_{f}"] = v
        wrows.append(row)
    wk = pd.DataFrame(wrows)
    wk.to_csv(RES / "hypothesis_weekly.csv", index=False)
    full = ~wk["partial"].astype(bool)
    pool = {m: load_ck("S7c", "pool", m) for m in ("dict", "vote", "contro")}
    rows = []

    def add(hyp, evidence, measure, key, direction, src, note="", pooled=None, zs=None, descriptive=False):
        d = pooled if pooled is not None else ((pool.get(measure) or {}).get("derived", {}).get(key, {}))
        if zs is None:
            zs = list(pd.to_numeric(wk.get(f"{key}_z", pd.Series(dtype=float)), errors="coerce")[full]) if f"{key}_z" in wk else []
        if descriptive:
            v, share, n = "descriptive", np.nan, len(zs)
        else:
            v, share, n = verdict(zs, d.get("boot_lo"), d.get("boot_hi"), direction)
        rows.append({"hypothesis": hyp, "evidence": evidence, "measure": measure, "statistic": key, "direction": direction,
                     "value": d.get("value"), "null_mean": d.get("null_mean"), "null_sd": d.get("null_sd"),
                     "excess": d.get("excess"), "z": d.get("z"), "ci_lo": d.get("boot_lo"), "ci_hi": d.get("boot_hi"),
                     "weeks_outside_share": share, "n_periods": n, "verdict": v, "source": src, "note": note})

    # H1 thread choice
    for m in ("dict", "vote", "contro"):
        pm = (pool.get(m) or {}).get("derived", {})
        sgn = int(np.sign((pm.get(f"gap_{m}") or {}).get("value") or 0))
        add("H1", "between-thread part of the gap (main minus within-thread), pooled year + weekly", m, f"H1_between_{m}", sgn,
            "hypothesis_weekly.csv / runs ck S7c pool", "direction = sign of the pooled main gap")
        sh = pm.get(f"H1_share_within_{m}", {})
        ws = pd.to_numeric(wk.get(f"H1_share_within_{m}_value"), errors="coerce")[full] if f"H1_share_within_{m}_value" in wk else pd.Series(dtype=float)
        half = (sh.get("boot_lo") is not None and sh.get("boot_hi") is not None and sh["boot_lo"] <= 0.5 <= sh["boot_hi"])
        add("H1", "within-thread share of the gap (pooled; weekly median and IQR in note)", m, f"H1_share_within_{m}", 0,
            "hypothesis_weekly.csv", f"weekly median {fmt(ws.median(), 3)}, IQR {fmt(ws.quantile(.25), 3)}-{fmt(ws.quantile(.75), 3)}; "
            f"0.5 inside the pooled 95% band: {half}", descriptive=True)
        for si, sn in ((0, "politics"), (1, "PoliticalDiscussion")):
            add("H1", f"within-thread share of the gap, r/{sn} (pooled)", m, f"H1_share_within_{m}_sub{si}", 0,
                "runs ck S7c pool", descriptive=True)
        r2 = (pool.get(m) or {}).get("r2", {})
        for k in ("r2_side", "r2_thread", "r2_both", "r2_side_added_after_threads"):
            add("H1", f"variance decomposition (reply level, full data, all weeks): {k}", m, k, 0, "runs ck S7c pool (r2)",
                f"n {r2.get('n')}, threads {r2.get('n_threads')} ({r2.get('n_singleton_threads')} with one labelled reply)",
                pooled={"value": r2.get(k)}, descriptive=True)
        for sk, sn in (("sub0", "politics"), ("sub1", "PoliticalDiscussion")):
            r2s = ((pool.get(m) or {}).get("r2_by_sub") or {}).get(sk, {})
            add("H1", f"variance decomposition r/{sn}: R2 added by direction type after thread fixed effects", m,
                "r2_side_added_after_threads", 0, "runs ck S7c pool (r2_by_sub)",
                f"R2 side {fmt(r2s.get('r2_side'), 5)}, threads {fmt(r2s.get('r2_thread'), 4)}",
                pooled={"value": r2s.get("r2_side_added_after_threads")}, descriptive=True)
    # H2 the left drives the dictionary gap
    add("H2", "half_L minus half_R of the dictionary gap (all replies)", "dict", "H2_LmR_dict_main", 1, "hypothesis_weekly.csv / pool")
    add("H2", "half_L minus half_R among replies to the same parent (parents with both types)", "dict", "H2_LmR_dict_parent", 1,
        "hypothesis_weekly.csv / pool")
    add("H2", "half_L minus half_R within threads", "dict", "H2_LmR_dict_thread", 1, "hypothesis_weekly.csv / pool")
    add("H2", "half_L (left authors: to right minus to left), all replies", "dict", "H2_halfL_dict_main", 1, "pool")
    add("H2", "half_R (right authors: to left minus to right), all replies", "dict", "H2_halfR_dict_main", 1, "pool")
    wu = ctx.get("wu")
    if wu is not None and len(wu):
        for q, ev in (("left_minus_right", "within-user dictionary gap, left users minus right users (S2, k=3, users equal)"),
                      ("left_users", "left authors' rate to right minus to left, users who do both (S2, k=3, users equal)"),
                      ("right_users", "right authors' rate to left minus to right, users who do both (S2, k=3, users equal)")):
            sel = wu[(wu.measure == "dict") & (wu.min_replies == 3) & (wu.weighting == "users_equal")]
            yr = sel[sel.period == "year"]
            mo = sel[(sel.period != "year") & (sel.period != "2015-12")]
            if len(yr) and f"{q}_z" in sel:
                y = yr.iloc[0]
                add("H2", ev, "dict", q, 1, "within_user.csv", "periods = calendar months",
                    pooled={"value": y[q], "null_mean": y[f"{q}_null_mean"], "null_sd": y[f"{q}_null_sd"], "excess": y[f"{q}_excess"],
                            "z": y[f"{q}_z"], "boot_lo": y[f"{q}_boot_lo"], "boot_hi": y[f"{q}_boot_hi"]},
                    zs=list(mo[f"{q}_z"]))
    if (RES / "dictionary_word_rates.csv").exists():
        wr = pd.read_csv(RES / "dictionary_word_rates.csv")
        pr = wr[(wr.kind == "pooled") & (wr.subreddit == "all")].set_index("direction")["mean_reply_rate"]
        add("H2", "per-direction mean dictionary rate (S5b): " + ", ".join(f"{t} {pr.get(t, np.nan):.5f}" for t in L.TYPES), "dict",
            "mean_reply_rate", 0, "dictionary_word_rates.csv (kind=pooled, subreddit=all)", pooled={"value": None}, descriptive=True)
    # H3 vote gap reflects audience and attention
    add("H3", f"vote gap in the largest minus the smallest thread-size tercile (cuts {cuts[0]:.0f}, {cuts[1]:.0f} replies)",
        "vote", "H3_tercile_diff", 0, "hypothesis_weekly.csv / pool")
    for k in ("vote_t1", "vote_t2", "vote_t3"):
        add("H3", f"vote gap in thread-size tercile {k[-1]}", "vote", f"H3_gap_{k}", 0, "pool", descriptive=True)
    for si, sn in ((0, "politics"), (1, "PoliticalDiscussion")):
        add("H3", f"vote gap in r/{sn} (pooled)", "vote", f"gap_vote_sub{si}", 0, "pool", descriptive=True)
    w1 = ctx.get("w1")
    if w1 is not None:
        act = pd.to_numeric(w1["active_politics"], errors="coerce") + pd.to_numeric(w1["active_PoliticalDiscussion"], errors="coerce")
        f1 = ~w1["partial"].astype(bool)
        for col in ("vote_gap", "vote_gap_excess"):
            a, b = pd.to_numeric(w1[col], errors="coerce")[f1], act[f1]
            ok = a.notna() & b.notna()
            rr = spearmanr(a[ok], b[ok]) if ok.sum() > 4 else None
            add("H3", f"Spearman of weekly {col} with weekly active authors (politics + PoliticalDiscussion)", "vote", col, 0,
                "weekly_v4.csv", f"p = {rr.pvalue:.3g}, n = {int(ok.sum())}" if rr is not None else "",
                pooled={"value": float(rr.statistic) if rr is not None else None}, descriptive=True)
    if (RES / "vote_variants_summary.csv").exists():
        vs = pd.read_csv(RES / "vote_variants_summary.csv")
        for _, r in vs.iterrows():
            add("H3", f"S3 variant: {r['label']} (ratio of mean excess to the main vote excess)", "vote", r["variant"], 0,
                "vote_variants_summary.csv (excess_ratio_of_means)", pooled={"value": r.get("excess_ratio_of_means")}, descriptive=True)
    # H4 the left dominates these subreddits
    sc = ctx.get("s6")
    if sc is not None:
        yr = sc[(sc.period == "year")].set_index("subreddit")
        a = yr.loc["all"]
        share_lab = a["labelled_users_L"] / (a["labelled_users_L"] + a["labelled_users_R"])
        rows.append({"hypothesis": "H4", "evidence": "basis 1, labelled users in the label file: left share", "measure": "count",
                     "statistic": "labelled_users_L / (L + R)", "direction": 1, "value": share_lab, "excess": share_lab - 0.5,
                     "weeks_outside_share": np.nan, "n_periods": 0, "verdict": "supported" if share_lab > 0.5 else "not supported",
                     "source": "side_counts.csv (period=year, subreddit=all)", "note": "a fixed count: no interval"})
        wkc = sc[(sc.period != "year") & (sc.subreddit == "all") & (~sc.partial.astype(bool))]
        rng = np.random.default_rng(20261127)
        for basis, lc, rc in (("basis 2, distinct active labelled authors", "active_L", "active_R"),
                              ("basis 3, replies written by labelled authors", "replies_auth_L", "replies_auth_R"),
                              ("replies received by labelled targets (extra)", "replies_tgt_L", "replies_tgt_R")):
            sh = (wkc[lc] / (wkc[lc] + wkc[rc])).to_numpy(float)
            boots = np.array([sh[rng.integers(0, len(sh), len(sh))].mean() for _ in range(2000)]) - 0.5
            yv = a[lc] / (a[lc] + a[rc])
            lo, hi = np.percentile(boots, [2.5, 97.5])
            v, s_, n = verdict(list(np.where(sh > 0.5, 3.0, -3.0)), lo, hi, 1)
            rows.append({"hypothesis": "H4", "evidence": f"{basis}: left share (year value; weekly shares bootstrapped over weeks)",
                         "measure": "count", "statistic": f"{lc} / ({lc} + {rc})", "direction": 1, "value": yv,
                         "excess": yv - 0.5, "ci_lo": lo + 0.5, "ci_hi": hi + 0.5, "weeks_outside_share": s_, "n_periods": n,
                         "verdict": v, "source": "side_counts.csv", "note": "band = 2,000 bootstrap draws of the mean weekly share; "
                         "'outside the null' = weekly share above 0.5"})
            for sn in ("politics", "PoliticalDiscussion"):
                b = yr.loc[sn]
                rows.append({"hypothesis": "H4", "evidence": f"{basis}, r/{sn}: left share (year)", "measure": "count",
                             "statistic": f"{lc} / ({lc} + {rc})", "direction": 1, "value": b[lc] / (b[lc] + b[rc]),
                             "verdict": "descriptive", "source": "side_counts.csv"})
    out = pd.DataFrame(rows)
    out.to_csv(RES / "hypothesis_tests.csv", index=False)
    return out


def report_s7b_s7c(ctx) -> list:
    import pandas as pd
    Lr = []
    rb = ctx.get("s7b")
    if rb is not None and len(rb):
        Lr += ["## S7b. Weekly noise (for RQ4)", "",
               "The 20% sample is a subset of the full data, so it is not independent; reliability therefore uses an odd/even split "
               "of replies by crc32(comment_id) parity (each half re-run through S1 with its own null). Split-half correlations are "
               "for half the data; the Spearman-Brown value (2r / (1 + r)) estimates the reliability of the full-data series. "
               "noise share = 1 − Spearman-Brown Pearson. Persistence errors are on the full-data series in z units (sd of the weekly excess).", ""]
        sel = rb[rb.series.isin(["z_dict_gap", "z_contro_abs", "z_vote_gap_aligned", "z_contro_gap", "composite_equal",
                                 "composite_no_contro"])]
        Lr += md_table(sel, ["series", "smoothing_weeks", "kind", "split_spearman", "split_pearson", "sb_pearson", "noise_share",
                             "full_vs_s20_spearman", "sd_change", "rmse_change0", "rmse_lastchange"],
                       ["series", "smooth (wk)", "kind", "split Spearman", "split Pearson", "Spearman-Brown", "noise share",
                        "full vs 20% (not indep.)", "sd of change", "RMSE change=0", "RMSE change=last"], nd=3)
        Lr += ["", "**What this means.** For the week-to-week change rows, a noise share near or above 1 means the weekly change is "
               "mostly sampling noise; any pipeline forecasting RQ4 changes has to beat the RMSE of 'change = 0' to show skill. "
               "Smoothing raises reliability at the cost of time resolution. Full table: `reliability.csv`.", ""]
    ht = ctx.get("s7c")
    if ht is not None and len(ht):
        Lr += ["## S7c. Hypothesis tests", "", RULE, ""]
        Lr += md_table(ht, ["hypothesis", "evidence", "measure", "value", "excess", "z", "ci_lo", "ci_hi", "weeks_outside_share",
                            "n_periods", "verdict"],
                       ["H", "evidence", "measure", "value", "excess", "z", "CI lo", "CI hi", "share outside", "n", "verdict"], nd=4)
        Lr += ["", "**What this means.** Each verdict follows the rule above mechanically; 'descriptive' rows carry the numbers the "
               "brief asked for without a test. H4 is stated on three separate bases because they disagree in principle: the label "
               "file, the set of active authors, and the volume of replies measure different things. Notes per row: "
               "`hypothesis_tests.csv` (column note).", ""]
    return Lr


def write_numbers(ctx):
    import pandas as pd
    N = []

    def add(label, value, file, col):
        N.append((label, value, file, col))
    w = RES / "weekly_v4.csv"
    if w.exists():
        d = pd.read_csv(w)
        f = ~d["partial"].astype(bool)
        for m in L.MEASURES:
            for q in ("gap", "abs_gap"):
                add(f"{m} {q}: mean weekly excess (51 full weeks)", d[f"{m}_{q}_excess"][f].mean(), "gt2_v4/weekly_v4.csv",
                    f"{m}_{q}_excess, mean where partial = False")
                add(f"{m} {q}: weeks with z beyond ±2", int((d[f"{m}_{q}_z"][f].abs() > 2).sum()), "gt2_v4/weekly_v4.csv", f"{m}_{q}_z")
        for k in ("LL", "LR", "RL", "RR"):
            add(f"labelled replies {k} (53 weeks)", int(d[f"n_{k}"].sum()), "gt2_v4/weekly_v4.csv", f"n_{k}, sum")
    for tag in ("full", "s20"):
        pth = RUN / f"repro_{tag}.json"
        if pth.exists():
            rp = json.loads(pth.read_text())
            for m in L.MEASURES:
                add(f"reproduction of v3 ({tag}), {m}: max |gap diff|, max |excess diff|", f"{rp[m]['gap']:.2e}, {rp[m]['excess']:.2e}",
                    f"tmp/gt2_v4/repro_{tag}.json", f"{m}.gap / {m}.excess")
    sc = RES / "side_counts.csv"
    if sc.exists():
        s6 = pd.read_csv(sc)
        y = s6[(s6.period == "year")].set_index("subreddit")
        for sub in ("all", "politics", "PoliticalDiscussion"):
            for c in ("labelled_users_L", "labelled_users_R", "active_all", "active_L", "active_R", "share_active_labelled",
                      "replies_auth_L", "replies_auth_R", "replies_tgt_L", "replies_tgt_R", "replies_per_active_L",
                      "replies_per_active_R", "replies_per_labelled_thread_L", "replies_per_labelled_thread_R",
                      "mean_score_L", "mean_score_R", "mean_contro_L", "mean_contro_R"):
                if sub != "all" and c.startswith("labelled_users"):
                    continue
                add(f"{c} ({sub}, year)", y.loc[sub, c], "gt2_v4/side_counts.csv", f"{c}, period=year, subreddit={sub}")
    ht = RES / "hypothesis_tests.csv"
    if ht.exists():
        h = pd.read_csv(ht)
        for _, r in h.iterrows():
            add(f"{r['hypothesis']} {r['measure']}: {r['evidence']} [verdict: {r['verdict']}]",
                f"{fmt(r['value'], 5)} (CI {fmt(r.get('ci_lo'), 5)} to {fmt(r.get('ci_hi'), 5)})",
                "gt2_v4/hypothesis_tests.csv", f"value / ci_lo / ci_hi, statistic={r['statistic']}")
    hw = RES / "hypothesis_weekly.csv"
    if hw.exists():
        h = pd.read_csv(hw)
        f = ~h["partial"].astype(bool)
        for m in L.MEASURES:
            c = f"H1_share_within_{m}_value"
            if c in h:
                add(f"within-thread share of the {m} gap: weekly median (51 full weeks)", h[c][f].median(),
                    "gt2_v4/hypothesis_weekly.csv", c + ", median")
    for fn, col, lab in (("vote_variants_summary.csv", "excess_ratio_of_means", "vote variant {} : ratio of mean excess to main"),
                         ("thread_weights_summary.csv", "excess_ratio_of_means", "thread weighting {} : ratio to reply-weighted"),
                         ("dictionary_extras_summary.csv", "excess_ratio_of_means", "dictionary variant {} : ratio to main")):
        if (RES / fn).exists():
            t = pd.read_csv(RES / fn)
            for _, r in t.iterrows():
                key = r.get("variant") if "variant" in t else f"{r.get('measure')}/{r.get('thread_weight')}"
                add(lab.format(key), r.get(col), f"gt2_v4/{fn}", f"{col}, row {key}")
    wd = V3T / "check_b_word_drivers.csv"
    if wd.exists():
        t = pd.read_csv(wd).sort_values("contribution", ascending=False).head(15)
        for _, r in t.iterrows():
            add(f"word share of the dictionary gap: {r['word']}", r["share_of_gap"], "results/gt2_v3_thread/check_b_word_drivers.csv",
                f"share_of_gap, word={r['word']}")
        add("top-10 words: summed share of the gap", t.head(10)["share_of_gap"].sum(), "results/gt2_v3_thread/check_b_word_drivers.csv",
            "share_of_gap, sum of the top 10 by contribution")
    if (RES / "dictionary_word_rates.csv").exists():
        t = pd.read_csv(RES / "dictionary_word_rates.csv")
        for _, r in t[t.kind == "pooled"].iterrows():
            add(f"mean dictionary rate {r['direction']} ({r['subreddit']})", r["mean_reply_rate"], "gt2_v4/dictionary_word_rates.csv",
                f"mean_reply_rate, kind=pooled, subreddit={r['subreddit']}, direction={r['direction']}")
    if (RES / "within_user.csv").exists():
        t = pd.read_csv(RES / "within_user.csv")
        t = t[(t.period == "year")]
        for _, r in t.iterrows():
            add(f"within-user {r['measure']} (k={r['min_replies']}, {r['weighting']}): average, left, right; users L/R",
                f"{fmt(r['avg'], 6)}, {fmt(r['left_users'], 6)}, {fmt(r['right_users'], 6)}; {r['n_users_L']}/{r['n_users_R']}",
                "gt2_v4/within_user.csv", "avg / left_users / right_users / n_users_L / n_users_R, period=year")
    if (RES / "composite_reliability.csv").exists():
        t = pd.read_csv(RES / "composite_reliability.csv")
        for _, r in t.iterrows():
            add(f"reliability full vs 20% (not independent): {r['series']}", r["reliability_spearman_full_vs_s20"],
                "gt2_v4/composite_reliability.csv", "reliability_spearman_full_vs_s20")
    if (RES / "reliability.csv").exists():
        t = pd.read_csv(RES / "reliability.csv")
        for _, r in t[t.smoothing_weeks == 1].iterrows():
            add(f"split-half reliability (Spearman-Brown Pearson) {r['series']} {r['kind']}", r.get("sb_pearson"),
                "gt2_v4/reliability.csv", f"sb_pearson, series={r['series']}, smoothing_weeks=1, kind={r['kind']}")
    Lm = ["# NUMBERS: every figure for the notes document, with its source", "",
          f"Generated {dt.datetime.now().isoformat(timespec='seconds')}. Paths are relative to D:\\SNA_gt\\ unless they start with results/ "
          "(repo, read-only inputs).", "", "| figure | value | file | column / selector |", "|---|---|---|---|"]
    for lab, v, f, c in N:
        vs = v if isinstance(v, str) else fmt(v, 5)
        Lm.append(f"| {lab} | {vs} | `{f}` | {c} |")
    (RES / "NUMBERS.md").write_text("\n".join(Lm) + "\n", encoding="utf-8")

if __name__ == "__main__":
    sys.exit(main())
