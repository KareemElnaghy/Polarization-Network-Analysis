"""Ground truth #2 v3: pilot -> full 53 weeks -> 5% and 20% samples -> outputs and REPORT.md. Unattended, resumable.

    .venv/Scripts/python.exe -I scripts/gt2_v3/run.py              # everything (re-run = resume)
    .venv/Scripts/python.exe -I scripts/gt2_v3/run.py --only dict  # add/redo only the dictionary measure
    .venv/Scripts/python.exe -I scripts/gt2_v3/run.py --selftest   # synthetic check of the statistics, no data

Normally started detached by scripts/gt2_v3/launch.py (log: logs/gt2_v3.log; status: runs/gt2_v3/status.json,
shown by scripts/jobs_status.py). Live worker limit: write a number into runs/gt2_v3/workers.txt.
Respects runs/PAUSE_ALL and the prep-jobs Governor (src/prep_jobs/governor.py, config/prep_jobs.yaml load_guard).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (str(ROOT), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import datetime as dt  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

import gt2lib as G  # noqa: E402

RES = ROOT / "results" / "gt2_v3"
RUNS = ROOT / "runs"
RUN = RUNS / "gt2_v3"
SHARDS = RUN / "shards"
WEEKDIR = RUN / "weeks"
RAW = ROOT / "data" / "raw"
LABELS = ROOT / "data" / "processed" / "labels"
EDGES = {"full": ROOT / "data/processed/edges_clean",
         "s05": ROOT / "data/processed/edges_sampled/rate=0.05",
         "s20": ROOT / "data/processed/edges_sampled/rate=0.2"}
DICT_DIRS = [ROOT / "data/external/simchon_dictionary", ROOT / "data/external/simchon_osf"]
GT1_PATHS = [ROOT / "results/ground_truth/ground_truth_weekly.csv",
             ROOT / "archive/presentation_context/results/ground_truth/ground_truth_weekly.csv"]
VLLM_DIR = Path(r"\\wsl.localhost\Ubuntu-24.04\home\ubuntu\vllm_logs")
MONTHS = ["2015-12"] + [f"2016-{m:02d}" for m in range(1, 13)]
SAMPLE_DEADLINE = dt.datetime(2026, 11, 25, 10, 0, tzinfo=dt.timezone.utc)  # Wed 12:00 Cairo
MAXW = 12
MEM_STOP_GB = 14.0
ANALYSIS_MEM_BUDGET_GB = 11.0
PILOT_FIXED = ["2016-09-26", "2016-11-07"]
MEASURE_NAMES = {"dict": "polarization-dictionary rate", "contro": "controversy flag", "vote": "visibility-corrected vote score"}


# ============================================================================ logging / state
def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


class State:
    stage = "init"
    done = 0
    total = 0
    done_w = 0.0
    total_w = 0.0
    t_stage = time.time()
    started = time.time()
    running: dict[str, float] = {}
    running_kind: dict[str, str] = {}
    weights: dict[str, float] = {}
    vllm_cap: int | None = None
    vllm_readings: list[dict] = []
    vllm_note = ""
    cuts: list[str] = []
    failed: list[str] = []
    last_error = ""
    peak_task_gb = 0.0
    waiting_for = ""
    pause_reason = ""
    limit = MAXW
    state = "running"
    notes: list[str] = []
    timings: dict[str, float] = {}


S = State()
GOV = None


def note(msg: str) -> None:
    S.notes.append(msg)
    log("NOTE: " + msg)


def read_worker_file() -> int:
    f = RUN / "workers.txt"
    try:
        return max(0, min(MAXW, int(f.read_text().strip())))
    except Exception:
        return MAXW


def current_limit() -> int:
    lim = read_worker_file()
    if GOV is not None:
        try:
            lim = min(lim, GOV.allowed(MAXW))
        except Exception:
            pass
    if S.vllm_cap:
        lim = min(lim, S.vllm_cap)
    return lim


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


def progress_weight() -> float:
    w = 0.0
    for key, kind in list(S.running_kind.items()):
        if kind == "month":
            try:
                p = json.loads((SHARDS / "progress" / f"{key.split(':')[1]}.json").read_text())
                w += S.weights.get(key, 0) * min(1.0, p["frac"])
            except Exception:
                pass
    return w


def eta_seconds():
    el = time.time() - S.t_stage
    wd = S.done_w + progress_weight()
    if wd <= 0 or el < 30:
        return None
    return max(0.0, (S.total_w - wd) / (wd / el))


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
    return {"job": "gt2_v3", "state": state, "phase": S.stage, "pid": os.getpid(),
            "started_at": iso(S.started), "updated_at": iso(now), "updated_epoch": now, "started_epoch": S.started,
            "units_done": S.done, "units_total": S.total, "work_done": round(S.done_w, 1),
            "work_total": round(S.total_w, 1),
            "percent": round(100 * S.done_w / S.total_w, 2) if S.total_w else 0.0,
            "workers": S.limit, "allowed_workers": current_limit(), "current_units": sorted(S.running),
            "rows_per_second": 0.0, "output_bytes_so_far": 0, "peak_memory_gb": round(S.peak_task_gb, 2),
            "eta_seconds": round(eta) if eta is not None else None,
            "eta_clock_time": iso(now + eta) if eta is not None else None,
            "deadline_at": SAMPLE_DEADLINE.astimezone().isoformat(timespec="seconds"),
            "at_risk": False, "hint": "", "last_error": S.last_error, "failed_units": S.failed,
            "waiting_for": S.waiting_for, "pause_reason": S.pause_reason, "system": gov}


def status_loop(stop: threading.Event) -> None:
    tick = 0
    while not stop.wait(15):
        try:
            G.write_json_atomic(build_status(), RUN / "status.json")
        except Exception as e:  # never let the status thread die
            S.last_error = f"status: {e}"
        tick += 1
        if tick % 4 == 0:
            heartbeat()


def heartbeat() -> None:
    eta = eta_seconds()
    eta_s = "-" if eta is None else f"{eta / 60:.0f} min (~{(dt.datetime.now() + dt.timedelta(seconds=eta)).strftime('%H:%M')})"
    gov = GOV.snapshot() if GOV is not None else {}
    log(f"HEARTBEAT stage={S.stage} done={S.done}/{S.total} running={len(S.running)} "
        f"[{', '.join(sorted(S.running))[:120]}] limit={current_limit()} rss={total_rss_gb():.1f}GB "
        f"gov={gov.get('state', '-')}{(':' + gov.get('reason', '')) if gov.get('reason') else ''} "
        f"cpu={gov.get('cpu', 0):.0f}% ram={gov.get('ram_percent', 0):.0f}% ETA(stage)={eta_s}"
        + (f" PAUSED({S.pause_reason})" if S.pause_reason else "") + (f" waiting={S.waiting_for}" if S.waiting_for else ""))


# ============================================================================ vLLM proxy monitor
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
            t = dt.datetime(2026, mo, d, H, M, Sx).timestamp()
            pts.append((t, float(m.group(6)), float(m.group(7))))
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
                note(f"vLLM log could not be read ({type(e).__name__}: {e}); carrying on without the proxy.")
                warned = True
            continue
        r["at"] = dt.datetime.now().isoformat(timespec="seconds")
        stale = r.get("age_s", 0) > 900 or not r.get("n")
        r["stale"] = stale
        if baseline is None and not stale:
            baseline = r["total"]
            r["role"] = "baseline"
        elif baseline and not stale:
            r["vs_baseline"] = round(r["total"] / baseline - 1, 3)
            if r["total"] < 0.9 * baseline and S.vllm_cap is None:
                S.vllm_cap = 6
                msg = (f"vLLM throughput {r['total']} tok/s is {100 * (1 - r['total'] / baseline):.0f}% below the baseline "
                       f"{baseline} tok/s: workers cut to 6 (from now on)")
                S.cuts.append(f"{r['at']}: {msg}")
                log("WORKER CUT: " + msg)
        S.vllm_readings.append(r)
        log(f"vLLM proxy reading: {r}")
        try:
            G.write_json_atomic(S.vllm_readings, RUN / "vllm_readings.json")
        except Exception:
            pass


# ============================================================================ task dispatcher
def make_pool():
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    ctx = mp.get_context("spawn")
    hidden_console()
    return ProcessPoolExecutor(max_workers=MAXW, mp_context=ctx, initializer=G.lowprio, max_tasks_per_child=1)


def hidden_console() -> None:
    """A detached parent has no console, so every spawned python.exe worker would open its own window.
    Give the parent one console and hide it; workers inherit it (no windows). No-op when a console exists."""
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


def pool_test() -> str:
    ex = make_pool()
    try:
        r = [ex.submit(G.peak_gb).result(timeout=120) for _ in range(2)]
    finally:
        ex.shutdown(wait=True)
    return f"pool ok: {r}"


def run_tasks(stage: str, tasks: list[dict], analysis_cap: int = MAXW) -> dict:
    """tasks: {key, kind ('month'|'week'), weight, fn, arg, ready: callable}. Returns key -> result."""
    from concurrent.futures import FIRST_COMPLETED, wait
    from concurrent.futures.process import BrokenProcessPool

    S.stage, S.t_stage, S.done, S.total = stage, time.time(), 0, len(tasks)
    S.done_w, S.total_w = 0.0, float(sum(t["weight"] for t in tasks))
    S.weights = {t["key"]: t["weight"] for t in tasks}
    log(f"STAGE {stage}: {len(tasks)} tasks (analysis cap {analysis_cap})")
    pending = list(tasks)
    attempts: dict[str, int] = {}
    results: dict[str, dict] = {}
    futs: dict = {}
    ex = make_pool()
    try:
        while pending or futs:
            S.limit = current_limit()
            if (RUNS / "PAUSE_ALL").exists():
                S.pause_reason = "runs/PAUSE_ALL exists"
            elif S.limit == 0:
                S.pause_reason = (GOV.snapshot().get("reason") if GOV is not None else "") or "worker limit 0"
            else:
                S.pause_reason = ""
            S.waiting_for = ""
            if not S.pause_reason:
                for t in list(pending):
                    if len(futs) >= S.limit:
                        break
                    if (RUNS / "PAUSE_ALL").exists():
                        S.pause_reason = "runs/PAUSE_ALL exists"
                        break
                    if not t["ready"]():
                        continue
                    if t["kind"] == "week" and sum(1 for x in futs.values() if x["kind"] == "week") >= analysis_cap:
                        continue
                    if total_rss_gb() > MEM_STOP_GB:
                        S.waiting_for = f"memory above {MEM_STOP_GB} GB"
                        break
                    futs[ex.submit(t["fn"], t["arg"])] = t
                    pending.remove(t)
                    S.running[t["key"]] = time.time()
                    S.running_kind[t["key"]] = t["kind"]
            if not futs:
                if pending and not S.pause_reason and not S.waiting_for and not any(t["ready"]() for t in pending):
                    for t in pending:
                        S.failed.append(t["key"])
                        log(f"SKIPPED {t['key']}: its inputs failed")
                    pending = []
                    break
                time.sleep(5)
                continue
            done, _ = wait(list(futs), timeout=5, return_when=FIRST_COMPLETED)
            broken = False
            for f in done:
                t = futs.pop(f)
                S.running.pop(t["key"], None)
                S.running_kind.pop(t["key"], None)
                try:
                    r = f.result()
                    results[t["key"]] = r
                    S.done += 1
                    S.done_w += t["weight"]
                    S.peak_task_gb = max(S.peak_task_gb, float(r.get("peak_gb") or 0))
                    log(f"done {t['key']} in {r.get('seconds')} s (peak {r.get('peak_gb')} GB)")
                except BrokenProcessPool as e:
                    broken = True
                    attempts[t["key"]] = attempts.get(t["key"], 0) + 1
                    S.last_error = f"{t['key']}: worker process died ({e})"
                    log("ERROR " + S.last_error)
                    (pending.insert(0, t) if attempts[t["key"]] < 3 else S.failed.append(t["key"]))
                except Exception as e:
                    attempts[t["key"]] = attempts.get(t["key"], 0) + 1
                    S.last_error = f"{t['key']}: {type(e).__name__}: {e}"
                    log("ERROR " + S.last_error + "\n" + "".join(traceback.format_exception(e))[-3000:])
                    if attempts[t["key"]] < 3:
                        pending.insert(0, t)
                    else:
                        S.failed.append(t["key"])
                        log(f"FAILED {t['key']} after 3 attempts; flagged, carrying on")
            if broken:
                for f, t in list(futs.items()):
                    pending.insert(0, t)
                    S.running.pop(t["key"], None)
                    S.running_kind.pop(t["key"], None)
                futs.clear()
                ex.shutdown(wait=False, cancel_futures=True)
                ex = make_pool()
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    S.timings[stage] = round(time.time() - S.t_stage, 1)
    log(f"STAGE {stage} finished in {S.timings[stage] / 60:.1f} min; {len(results)} ok")
    return results


# ============================================================================ stage 0: inputs
def stop_run(reason: str) -> None:
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "STOPPED.md").write_text(f"# Ground truth #2 v3 stopped\n\n{dt.datetime.now().isoformat(timespec='seconds')}\n\n"
                                    f"Reason: {reason}\n", encoding="utf-8")
    log("STOPPED: " + reason)


def find_dictionary(info: dict):
    import pandas as pd
    for d in DICT_DIRS:
        if not d.exists():
            continue
        for f in sorted(d.glob("*.csv")):
            try:
                t = pd.read_csv(f, dtype=str)
            except Exception:
                continue
            if list(t.columns) == ["word"] and 150 <= len(t) <= 400:
                words = [w for w in t["word"].dropna().astype(str).str.strip() if w]
                info["dict_file"] = str(f.relative_to(ROOT))
                return words
    # not on disk yet: try the OSF API (root of project bm8uy, file final_dict.csv)
    try:
        import urllib.request
        req = urllib.request.Request("https://api.osf.io/v2/nodes/bm8uy/files/osfstorage/",
                                     headers={"User-Agent": "python-urllib research-script"})
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.loads(r.read().decode("utf-8"))
        for it in j.get("data", []):
            if it["attributes"].get("name") == "final_dict.csv":
                out = ROOT / "data/external/simchon_osf"
                out.mkdir(parents=True, exist_ok=True)
                urllib.request.urlretrieve(it["links"]["download"], out / "final_dict.csv")
                return find_dictionary(info)
    except Exception as e:
        info["dict_download_error"] = f"{type(e).__name__}: {e}"
    return None


def stage0() -> dict:
    import pandas as pd
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    info: dict = {}
    lab_path = LABELS / "venue=shared" / "set=main.parquet"
    heavy_path = LABELS / "heavy_posters.parquet"
    lab = pd.read_parquet(lab_path, columns=["author", "side", "share", "n_comments"])
    hv = pd.read_parquet(heavy_path)
    info.update(labels_path=str(lab_path), heavy_path=str(heavy_path), n_labelled=int(len(lab)),
                n_dem=int((lab["side"] == "dem").sum()), n_rep=int((lab["side"] == "rep").sum()),
                n_heavy_rows=int(len(hv)), n_heavy_weeks=int(hv["week_start"].nunique()),
                n_heavy_labelled=int(hv["author"].isin(set(lab["author"])).sum()))
    weeks = sorted(p.name[5:] for p in EDGES["full"].glob("week=*"))
    if len(weeks) == 0:
        raise RuntimeError("no edge weeks found")
    cache = RUN / "week_counts.json"
    if cache.exists():
        counts = json.loads(cache.read_text())
    else:
        counts = {}
        for w in weeks:
            col = pq.read_table(EDGES["full"] / f"week={w}/part.parquet", columns=["subreddit"]).column(0)
            vc = {d["values"]: d["counts"] for d in pc.value_counts(col).to_pylist()}
            counts[w] = {"venue": int(vc.get("politics", 0) + vc.get("PoliticalDiscussion", 0)),
                         "politics": int(vc.get("politics", 0)), "PoliticalDiscussion": int(vc.get("PoliticalDiscussion", 0)),
                         "NeutralPolitics": int(vc.get("NeutralPolitics", 0))}
        G.write_json_atomic(counts, cache)
    info["weeks"] = weeks
    info["counts"] = counts
    words = find_dictionary(info)
    info["dict_words"] = words
    if words:
        info["dict_n"] = len(words)
        info["dict_unmatchable"] = G.unmatchable(words)
        info["dict_wildcards"] = [w for w in words if w.endswith("*")]
    gt1 = next((p for p in GT1_PATHS if p.exists()), None)
    info["gt1_path"] = str(gt1.relative_to(ROOT)) if gt1 else None
    return info


def week_months(week: str) -> list[str]:
    d0 = dt.date.fromisoformat(week)
    ms = sorted({(d0 + dt.timedelta(days=i)).strftime("%Y-%m") for i in range(7)})
    return [m for m in ms if m in MONTHS]


def month_task(m: str) -> dict:
    f = RAW / f"comments_{m}.bz2"
    return {"key": f"month:{m}", "kind": "month", "weight": f.stat().st_size / 1e6, "fn": G.extract_month,
            "arg": {"month": m, "raw_path": str(f), "shard_root": str(SHARDS)}, "ready": lambda: True}


def month_done(m: str) -> bool:
    return (SHARDS / "done" / f"{m}.json").exists()


def week_task(info: dict, tag: str, w: str, measures=G.MEASURES, examples=False, dict_only=False) -> dict:
    ms = week_months(w)
    arg = {"week": w, "tag": tag, "out_dir": str(WEEKDIR / tag), "measures": list(measures),
           "dict_words": info.get("dict_words"), "labels_path": info["labels_path"], "heavy_path": info["heavy_path"],
           "edge_path": str(EDGES[tag] / f"week={w}" / "part.parquet"), "shard_root": str(SHARDS),
           "examples": examples, "dict_only": dict_only, "exclude_heavy": True}
    ready = (lambda: True) if dict_only else (lambda ms=ms: all(month_done(m) for m in ms))
    return {"key": f"{tag}:{w}", "kind": "week", "weight": info["counts"][w]["venue"] / 1e4, "fn": G.analyse_week,
            "arg": arg, "ready": ready}


def week_done(tag: str, w: str, measures) -> bool:
    d = WEEKDIR / tag
    return (d / f"{w}.base.json").exists() and all((d / f"{w}.{m}.json").exists() for m in measures)


# ============================================================================ assembly
def load_week(tag: str, w: str) -> dict:
    d = WEEKDIR / tag
    out = {}
    for part in ("base",) + G.MEASURES:
        f = d / f"{w}.{part}.json"
        out[part] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    return out


def assemble(info: dict, tag: str, skipped: dict) -> "object":
    import numpy as np
    import pandas as pd

    weeks = info["weeks"]
    outdir = RES if tag == "full" else RES / tag
    outdir.mkdir(parents=True, exist_ok=True)
    rows, prow = [], []
    for w in weeks:
        r = load_week(tag, w)
        b = r["base"] or {}
        row = {"week_start": w, "partial": w in (weeks[0], weeks[-1])}
        for k in ("LL", "LR", "RL", "RR"):
            row[f"n_{k}"] = b.get(f"n_{k}")
        ns = [row[f"n_{k}"] for k in ("LL", "LR", "RL", "RR")]
        row["low_count_flag"] = any(x is None or x < 200 for x in ns)
        for m in G.MEASURES:
            x = r[m] if (r[m] and m not in skipped) else {}
            for k in ("LL", "LR", "RL", "RR"):
                row[f"{m}_{k}"] = x.get(k)
            for k in ("gap", "null_mean", "null_sd", "excess", "boot_lo", "boot_hi", "outside_null"):
                row[f"{m}_{k}"] = x.get(k)
            row[f"{m}_overall"] = x.get("overall")
        dx = r["dict"] if (r["dict"] and "dict" not in skipped) else {}
        row["dict_neutralpolitics"] = dx.get("neutralpolitics")
        row["n_overall"] = b.get("n_overall")
        row["n_neutralpolitics"] = b.get("n_neutralpolitics")
        for m in G.MEASURES:  # extras after the required columns
            x = r[m] if (r[m] and m not in skipped) else {}
            row[f"{m}_outside_pct"] = x.get("outside_pct")
            row[f"{m}_n_valid"] = x.get("n_valid")
        for k in ("raw_match_share", "n_labelled_replies", "n_labelled_users", "n_repliers", "n_heavy_removed",
                  "n_heavy_users", "n_self_replies", "active_politics", "active_PoliticalDiscussion", "seconds"):
            row[k] = b.get(k)
        rows.append(row)
        perms = {m: ((r[m] or {}).get("perms") if m not in skipped else None) for m in G.MEASURES}
        for i in range(G.N_PERM):
            prow.append({"week_start": w, "perm": i,
                         **{f"gap_{m}": (perms[m][i] if perms[m] else None) for m in G.MEASURES}})
    df = pd.DataFrame(rows)
    df.to_csv(outdir / "weekly.csv", index=False)
    pd.DataFrame(prow).to_csv(outdir / "permutations.csv", index=False)
    plots(df, outdir, tag, skipped)
    write_summary(df, outdir, tag, skipped)
    log(f"assembled {tag}: {outdir / 'weekly.csv'} ({int(df['n_LL'].notna().sum())} weeks with data)")
    return df


def plots(df, outdir: Path, tag: str, skipped: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    x = pd.to_datetime(df["week_start"])
    ylab = {"dict": "gap in dictionary rate\n(cross-side minus same-side)",
            "contro": "gap in share of controversial replies\n(cross-side minus same-side)",
            "vote": "gap in score / active authors\n(cross-side minus same-side)"}
    for m in G.MEASURES:
        if m in skipped or df[f"{m}_gap"].isna().all():
            continue
        g = df[f"{m}_gap"].astype(float)
        nm, ns = df[f"{m}_null_mean"].astype(float), df[f"{m}_null_sd"].astype(float)
        fig, ax = plt.subplots(figsize=(11, 4.8))
        ax.fill_between(x, nm - 2 * ns, nm + 2 * ns, color="0.6", alpha=0.35, label="shuffled-label null (mean ± 2 sd)")
        ax.fill_between(x, df[f"{m}_boot_lo"].astype(float), df[f"{m}_boot_hi"].astype(float), color="tab:blue",
                        alpha=0.2, label="user bootstrap 95% band")
        ax.plot(x, g, "-o", color="tab:blue", ms=3.5, lw=1.4, label="real gap")
        part = df["partial"].astype(bool)
        ax.plot(x[part], g[part], "o", mfc="white", mec="tab:red", ms=6, label="partial week")
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xlabel("week (Monday start, UTC)")
        ax.set_ylabel(ylab[m])
        title = f"Ground truth #2 ({tag}): {MEASURE_NAMES[m]}, shared venue r/politics + r/PoliticalDiscussion"
        if m == "vote":
            title += "\nnegative gap = replies to the other side get lower visibility-corrected scores than replies to one's own side"
        ax.set_title(title, fontsize=10)
        ax.legend(fontsize=8, loc="best")
        fig.tight_layout()
        fig.savefig(outdir / f"gap_{m}.png", dpi=130)
        plt.close(fig)


def measure_stats(df, m: str) -> dict:
    import numpy as np
    g = df[f"{m}_gap"].astype(float)
    ok = g.notna()
    if not ok.any():
        return {}
    full = ok & ~df["partial"].astype(bool)
    on = df[f"{m}_outside_null"].fillna(False).astype(bool)
    op = df[f"{m}_outside_pct"].fillna(False).astype(bool)
    ex = df[f"{m}_excess"].astype(float)
    return {"n": int(ok.sum()), "mean": float(g[ok].mean()), "median": float(g[ok].median()), "min": float(g[ok].min()),
            "max": float(g[ok].max()), "week_min": df.loc[g.idxmin(), "week_start"], "week_max": df.loc[g.idxmax(), "week_start"],
            "mean_full": float(g[full].mean()) if full.any() else float("nan"),
            "outside_null": int(on[ok].sum()), "outside_pct": int(op[ok].sum()),
            "pos_outside": int((on & (ex > 0))[ok].sum()), "neg_outside": int((on & (ex < 0))[ok].sum()),
            "mean_excess": float(ex[ok].mean()), "mean_null_mean": float(df[f"{m}_null_mean"].astype(float)[ok].mean()),
            "mean_null_sd": float(df[f"{m}_null_sd"].astype(float)[ok].mean()),
            "boot_excl_zero": int(((df[f"{m}_boot_lo"].astype(float) > 0) | (df[f"{m}_boot_hi"].astype(float) < 0))[ok].sum()),
            "overall_mean": float(df[f"{m}_overall"].astype(float).mean()),
            "same_side_mean": float(((df[f"{m}_LL"].astype(float) + df[f"{m}_RR"].astype(float)) / 2).mean()),
            "cross_side_mean": float(((df[f"{m}_LR"].astype(float) + df[f"{m}_RL"].astype(float)) / 2).mean())}


def fmt(x, nd=4):
    try:
        if x is None or (isinstance(x, float) and x != x):
            return "n/a"
        if isinstance(x, (int,)) and not isinstance(x, bool):
            return f"{x:,}"
        ax = abs(float(x))
        if ax != 0 and (ax < 1e-3 or ax >= 1e5):
            return f"{float(x):.3e}"
        return f"{float(x):.{nd}f}"
    except Exception:
        return str(x)


def write_summary(df, outdir: Path, tag: str, skipped: dict) -> None:
    L = [f"# Ground truth #2 v3 ({tag}): summary", "",
         f"Weeks: {len(df)} ({df['week_start'].iloc[0]} .. {df['week_start'].iloc[-1]}; first and last marked partial). "
         f"Weeks with any direction count under 200: {int(df['low_count_flag'].sum())}.", ""]
    for m in G.MEASURES:
        L.append(f"## {MEASURE_NAMES[m]} (`{m}`)")
        if m in skipped:
            L += [f"Skipped: {skipped[m]}", ""]
            continue
        s = measure_stats(df, m)
        if not s:
            L += ["No values.", ""]
            continue
        L += [f"- mean gap {fmt(s['mean'])} (median {fmt(s['median'])}; range {fmt(s['min'])} [{s['week_min']}] to "
              f"{fmt(s['max'])} [{s['week_max']}]); mean over full weeks {fmt(s['mean_full'])}",
              f"- same-side mean {fmt(s['same_side_mean'])}, cross-side mean {fmt(s['cross_side_mean'])}, label-free venue mean {fmt(s['overall_mean'])}",
              f"- weeks outside the null (|excess| > 2 null sd): {s['outside_null']}/{s['n']} "
              f"({s['pos_outside']} above, {s['neg_outside']} below); outside the 2.5-97.5% permutation range: {s['outside_pct']}/{s['n']}",
              f"- mean null mean {fmt(s['mean_null_mean'])}, mean null sd {fmt(s['mean_null_sd'])}, mean excess {fmt(s['mean_excess'])}",
              f"- weeks whose bootstrap band excludes 0: {s['boot_excl_zero']}/{s['n']}", ""]
        if m == "dict":
            L.insert(-1, f"- r/NeutralPolitics weekly mean rate: {fmt(df['dict_neutralpolitics'].astype(float).mean())}")
        if m == "vote":
            L.insert(-1, "- sign: a negative gap means replies to the other side are voted lower than replies to one's own side")
    (outdir / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ============================================================================ pilot report
def pilot_weeks(info: dict) -> list[str]:
    weeks = info["weeks"]
    inner = [w for w in weeks[1:-1]]
    vals = sorted(info["counts"][w]["venue"] for w in inner)
    med = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2
    cand = sorted((w for w in inner if w not in PILOT_FIXED), key=lambda w: abs(info["counts"][w]["venue"] - med))
    info["pilot_median"] = med
    return [cand[0]] + PILOT_FIXED


def write_pilot_report(info: dict, pw: list[str], ext: dict, an: dict, skipped: dict) -> dict:
    import numpy as np
    L = ["# Ground truth #2 v3: pilot report", "",
         f"Generated {dt.datetime.now().isoformat(timespec='seconds')}. Pilot weeks: {pw[0]} (venue edge count "
         f"{info['counts'][pw[0]]['venue']:,}, nearest the median {info['pilot_median']:,.0f} of the 51 full weeks), "
         f"{pw[1]} (first general-election debate), {pw[2]} (election week).", "",
         "## 1. Inputs"]
    if "dict" in skipped:
        L.append(f"- Dictionary: SKIPPED ({skipped['dict']})")
    else:
        L.append(f"- Dictionary loaded: {info['dict_file']} ({info['dict_n']} entries, {len(info['dict_wildcards'])} wildcard entries; "
                 f"{len(info['dict_unmatchable'])} entries can never match the letters-and-apostrophes tokeniser: "
                 f"{', '.join(info['dict_unmatchable'])})")
    W = {w: load_week("full", w) for w in pw}
    for w in pw:
        b = W[w]["base"] or {}
        c = W[w]["contro"] or {}
        L.append(f"- {w}: raw ids matched for {fmt(100 * (b.get('raw_match_share') or float('nan')), 2)}% of "
                 f"{b.get('n_overall', 0):,} venue edges; controversiality=1 share among all venue replies {fmt(c.get('overall'))}; "
                 f"active authors politics {b.get('active_politics', 0):,}, PoliticalDiscussion {b.get('active_PoliticalDiscussion', 0):,}")
    for m, r in ext.items():
        L.append(f"- extraction {m}: {r['lines']:,} raw lines, {r['venue_rows']:,} venue comments kept, {r['seconds'] / 60:.1f} min")
    ctr_present = any((W[w]["contro"] or {}).get("overall") for w in pw)
    L.append(f"- controversiality field present and non-zero: {'yes' if ctr_present else 'NO'}")
    L.append("- Tokenisation examples (5, from the pilot weeks):")
    exs = []
    for w in pw:
        exs += (W[w]["dict"] or {}).get("examples", [])
    for e in exs[:5]:
        t = e["text"].replace("\n", " ")[:300]
        L.append(f"  - [{e['subreddit']}] \"{t}\" -> {e['n_tokens']} tokens, matched {e['matched']} (rate {e['rate']:.3f})")
    L += ["", "## 2. Counts per direction type (author side -> target side)", "",
          "| week | L->L | L->R | R->L | R->R | flag |", "|---|---|---|---|---|---|"]
    for w in pw:
        b = W[w]["base"] or {}
        ns = [b.get(f"n_{k}", 0) for k in ("LL", "LR", "RL", "RR")]
        L.append(f"| {w} | " + " | ".join(f"{n:,}" for n in ns) + f" | {'UNDER 200' if min(ns) < 200 else 'ok'} |")
    L += ["", "## 3. Shuffled-label gaps (should be near zero)", "",
          "| week | measure | null mean | null sd | null mean / (sd/sqrt(100)) | check |", "|---|---|---|---|---|---|"]
    checks = {"null_ok": True, "outside": {}}
    for w in pw:
        for m in G.MEASURES:
            r = W[w][m]
            if not r or m in skipped:
                continue
            z = (r["null_mean"] or 0) / ((r["null_sd"] or np.nan) / 10)
            ok = abs(z) < 3 or abs(r["null_mean"] or 0) < 0.1 * (r["null_sd"] or 0)
            checks["null_ok"] &= bool(ok)
            L.append(f"| {w} | {m} | {fmt(r['null_mean'])} | {fmt(r['null_sd'])} | {z:.2f} | {'ok' if ok else 'FLAG'} |")
    L += ["", "## 4. Real gap vs the null", "",
          "| week | measure | real gap | null mean | excess | null sd | outside (2 sd) | outside 2.5-97.5% | bootstrap 95% |",
          "|---|---|---|---|---|---|---|---|---|"]
    for w in pw:
        for m in G.MEASURES:
            r = W[w][m]
            if not r or m in skipped:
                continue
            L.append(f"| {w} | {m} | {fmt(r['gap'])} | {fmt(r['null_mean'])} | {fmt(r['excess'])} | {fmt(r['null_sd'])} | "
                     f"{r['outside_null']} | {r['outside_pct']} | [{fmt(r['boot_lo'])}, {fmt(r['boot_hi'])}] |")
            checks["outside"].setdefault(m, 0)
            checks["outside"][m] += int(bool(r["outside_null"]))
    L += ["", "## 5. Dictionary rate: shared venue vs r/NeutralPolitics (edges)", ""]
    if "dict" in skipped:
        L.append("Skipped (no dictionary).")
    else:
        L += ["| week | venue (all replies) | same-side mean | cross-side mean | r/NeutralPolitics | NP replies |", "|---|---|---|---|---|---|"]
        for w in pw:
            r = W[w]["dict"] or {}
            b = W[w]["base"] or {}
            ss = np.nanmean([r.get("LL") or np.nan, r.get("RR") or np.nan])
            cs = np.nanmean([r.get("LR") or np.nan, r.get("RL") or np.nan])
            L.append(f"| {w} | {fmt(r.get('overall'))} | {fmt(ss)} | {fmt(cs)} | {fmt(r.get('neutralpolitics'))} | {b.get('n_neutralpolitics', 0):,} |")
    secs = [((W[w]["base"] or {}).get("seconds") or np.nan) for w in pw]
    peaks = [((W[w]["base"] or {}).get("peak_gb") or np.nan) for w in pw]
    per_mb = [r["seconds"] / (r["bytes"] / 1e6) for r in ext.values() if r.get("bytes")]
    info["pilot_sec_per_week"] = float(np.nanmean(secs))
    info["pilot_peak_gb"] = float(np.nanmax(peaks))
    info["pilot_sec_per_mb"] = float(np.mean(per_mb)) if per_mb else 0.6
    L += ["", "## 6. Time", "",
          f"- analysis time per week: {', '.join(f'{w} {s:.0f} s' for w, s in zip(pw, secs))}; peak worker memory {np.nanmax(peaks):.2f} GB",
          f"- extraction: {info['pilot_sec_per_mb']:.2f} s per MB of bz2 per worker"]
    rest = [m for m in MONTHS if not month_done(m)]
    rest_mb = sum((RAW / f"comments_{m}.bz2").stat().st_size / 1e6 for m in rest)
    lim = max(1, current_limit())
    ext_eta = max([(RAW / f"comments_{m}.bz2").stat().st_size / 1e6 * info["pilot_sec_per_mb"] for m in rest] or [0])
    ext_eta = max(ext_eta, rest_mb * info["pilot_sec_per_mb"] / lim)
    cap = analysis_cap(info)
    an_eta = 53 * info["pilot_sec_per_week"] * 1.1 / cap
    info["full_eta_min"] = (ext_eta + an_eta) / 60
    L.append(f"- full-run estimate: extraction of {len(rest)} remaining months about {ext_eta / 60:.0f} min "
             f"(up to {lim} workers), analysis of 53 weeks about {an_eta / 60:.0f} min ({cap} weeks at a time); "
             f"total about {info['full_eta_min']:.0f} min -> ETA {(dt.datetime.now() + dt.timedelta(minutes=info['full_eta_min'])).strftime('%a %H:%M')}")
    L += ["", "## Check summary", f"- null near zero in all pilot cells: {checks['null_ok']}",
          f"- pilot weeks outside the null per measure: {checks['outside']}",
          f"- any direction count under 200: {any(min((W[w]['base'] or {}).get(f'n_{k}', 0) for k in ('LL', 'LR', 'RL', 'RR')) < 200 for w in pw)}",
          "", "Failed checks are flagged only; the full run continues automatically."]
    (RES / "pilot_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    log(f"pilot report written; full-run ETA about {info['full_eta_min']:.0f} min")
    return checks


def analysis_cap(info: dict) -> int:
    peak = info.get("pilot_peak_gb")
    if not isinstance(peak, (int, float)) or not (peak == peak) or peak <= 0:
        peak = 3.0
    return max(1, min(MAXW, int(ANALYSIS_MEM_BUDGET_GB / (peak * 1.25))))


def write_examples(info: dict, pw: list[str]) -> None:
    exs = []
    for w in pw:
        for e in (load_week("full", w)["dict"] or {}).get("examples", []):
            exs.append((w, e))
    L = ["# Tokenisation examples (polarization dictionary, Simchon et al. 2022)", "",
         "Tokeniser: lowercase; drop lines starting with '>' (quotes); remove URLs and [removed]/[deleted]; tokens = runs of "
         "letters and apostrophes (edge apostrophes stripped); rate = dictionary tokens / all tokens.", ""]
    for i, (w, e) in enumerate(exs[:5], 1):
        L += [f"## Example {i} (week {w}, r/{e['subreddit']})", "", "```", e["text"], "```",
              f"tokens: {e['n_tokens']}; matched ({len(e['matched'])}): {', '.join(e['matched'])}; rate {e['rate']:.4f}", ""]
    (RES / "tokenisation_examples.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ============================================================================ report
def spearman_block(dfs: dict, info: dict) -> list[str]:
    import pandas as pd
    from scipy.stats import spearmanr

    def sp(a, b):
        a, b = pd.to_numeric(a, errors="coerce"), pd.to_numeric(b, errors="coerce")
        m = a.notna() & b.notna()
        if m.sum() < 5:
            return f"n/a (n={int(m.sum())})"
        r = spearmanr(a[m], b[m])
        return f"{r.statistic:+.3f} (p={r.pvalue:.3g}, n={int(m.sum())})"

    df = dfs["full"]
    L = ["Across weeks, full data, all 53 weeks where both values exist (partial weeks included):", "",
         "| pair | gap vs gap | excess vs excess |", "|---|---|---|"]
    ms = [m for m in G.MEASURES if df[f"{m}_gap"].notna().any()]
    for i, a in enumerate(ms):
        for b in ms[i + 1:]:
            L.append(f"| {a} vs {b} | {sp(df[f'{a}_gap'], df[f'{b}_gap'])} | {sp(df[f'{a}_excess'], df[f'{b}_excess'])} |")
    L.append("")
    if info.get("gt1_path"):
        g1 = pd.read_csv(ROOT / info["gt1_path"], usecols=["week_start", "gt1_excess"])
        g1["week_start"] = g1["week_start"].astype(str).str[:10]
        mg = df.merge(g1, on="week_start", how="left")
        L += [f"With ground truth #1 (`gt1_excess` from `{info['gt1_path']}`; aligned on week_start, "
              f"{int(mg['gt1_excess'].notna().sum())} weeks with a GT1 value):", "",
              "| measure | gap vs gt1_excess | excess vs gt1_excess |", "|---|---|---|"]
        for m in ms:
            L.append(f"| {m} | {sp(mg[f'{m}_gap'], mg['gt1_excess'])} | {sp(mg[f'{m}_excess'], mg['gt1_excess'])} |")
        if info["gt1_path"] != "results/ground_truth/ground_truth_weekly.csv":
            L.append("")
            L.append("Note: `results/ground_truth/ground_truth_weekly.csv` does not exist on this machine; the archived copy "
                     "above (same file name and column) was used instead. Re-check once the canonical file is back.")
    else:
        L.append("Ground truth #1 file not found (results/ground_truth/ground_truth_weekly.csv): no GT1 correlations.")
    for tag in ("s05", "s20"):
        if tag in dfs:
            d2 = dfs[tag]
            L += ["", f"Sample {tag} vs full (same week, Spearman across weeks):", "", "| measure | gap | excess |", "|---|---|---|"]
            for m in ms:
                L.append(f"| {m} | {sp(df[f'{m}_gap'], d2[f'{m}_gap'])} | {sp(df[f'{m}_excess'], d2[f'{m}_excess'])} |")
    return L


def write_report(info: dict, dfs: dict, skipped: dict, pilot_checks: dict, sample_note: str, run_started: float) -> None:
    import numpy as np
    df = dfs["full"]
    tim = S.timings
    L = ["# Ground truth #2 (v3): report", "",
         f"Generated by `scripts/gt2_v3/run.py` at {dt.datetime.now().isoformat(timespec='seconds')} (local time). "
         f"Total wall time of this invocation {(time.time() - run_started) / 60:.0f} min.", "",
         "## 1. What was run", "",
         "- Unit: replies in the shared venue (r/politics + r/PoliticalDiscussion, names as stored) where both the author "
         "(`source`) and the person replied to (`target`) carry a side; four direction types L->L, L->R, R->L, R->R "
         "(L = dem, R = rep).",
         "- Inputs: edges `data/processed/edges_clean/week=*/part.parquet` (53 weeks, 2015-12-28 .. 2016-12-26); samples "
         "`data/processed/edges_sampled/rate=0.05|0.2`; raw `data/raw/comments_2015-12 .. 2016-12.bz2`; labels "
         f"`{info['labels_path']}`; heavy posters `{info['heavy_path']}`; dictionary `{info.get('dict_file', 'none')}`.",
         "- Code: `scripts/gt2_v3/inspect_inputs.py` (step 0), `scripts/gt2_v3/gt2lib.py` (workers, statistics), "
         "`scripts/gt2_v3/run.py` (orchestration, outputs), `scripts/gt2_v3/launch.py` (detached start).",
         "- Working files: `runs/gt2_v3/` (shards, per-week checkpoints, status.json, vllm_readings.json); log `logs/gt2_v3.log`.",
         "- Outputs: `results/gt2_v3/weekly.csv`, `permutations.csv`, `gap_*.png`, `summary.md`, `pilot_report.md`, "
         "`tokenisation_examples.md`, this file; samples in `s05/` and `s20/`.",
         "- Stage runtimes (min): " + ", ".join(f"{k} {v / 60:.1f}" for k, v in tim.items()), ""]
    if skipped:
        L += ["Skipped:"] + [f"- {MEASURE_NAMES[m]}: {why}" for m, why in skipped.items()]
    L.append(f"- Samples: {sample_note}")
    if S.failed:
        L.append(f"- FAILED / skipped units (flagged, run continued): {', '.join(S.failed)}")
    L += ["", "## 2. Pilot checks", "", f"See `pilot_report.md`. Null near zero in every pilot cell: {pilot_checks.get('null_ok')}; "
          f"pilot weeks outside the null per measure (of 3): {pilot_checks.get('outside')}.", ""]
    for w in info.get("pilot_weeks", []):
        r = df[df["week_start"] == w].iloc[0]
        L.append(f"- {w}: n LL/LR/RL/RR = {r['n_LL']}/{r['n_LR']}/{r['n_RL']}/{r['n_RR']}; raw id match "
                 f"{fmt(100 * (r['raw_match_share'] or np.nan), 2)}%; " +
                 "; ".join(f"{m} gap {fmt(r[f'{m}_gap'])} (null {fmt(r[f'{m}_null_mean'])} ± {fmt(r[f'{m}_null_sd'])})"
                           for m in G.MEASURES if m not in skipped))
    L += ["", "## 3. Per measure (full data, 53 weeks)", ""]
    for m in G.MEASURES:
        L.append(f"### {MEASURE_NAMES[m]}")
        if m in skipped:
            L += [f"Skipped: {skipped[m]}", ""]
            continue
        s = measure_stats(df, m)
        if not s:
            L += ["No values.", ""]
            continue
        L += [f"- mean gap {fmt(s['mean'])}, median {fmt(s['median'])}, range {fmt(s['min'])} ({s['week_min']}) to {fmt(s['max'])} ({s['week_max']})",
              f"- same-side mean {fmt(s['same_side_mean'])} vs cross-side mean {fmt(s['cross_side_mean'])}; label-free venue mean {fmt(s['overall_mean'])}",
              f"- outside the shuffled-label null (|excess| > 2 sd): {s['outside_null']} of {s['n']} weeks ({s['pos_outside']} above, {s['neg_outside']} below); "
              f"outside the 2.5-97.5% permutation range: {s['outside_pct']}; bootstrap band excludes 0: {s['boot_excl_zero']}",
              f"- mean excess {fmt(s['mean_excess'])}; mean null mean {fmt(s['mean_null_mean'])}, mean null sd {fmt(s['mean_null_sd'])}"]
        if m == "dict":
            L.append(f"- r/NeutralPolitics (replies from the edges) weekly mean rate {fmt(df['dict_neutralpolitics'].astype(float).mean())} "
                     f"vs shared venue {fmt(s['overall_mean'])}")
        if m == "vote":
            L.append("- sign kept as computed: negative = replies to the other side are voted lower (per active author) than replies to one's own side")
        L.append("")
    for tag in ("s05", "s20"):
        if tag in dfs:
            d2 = dfs[tag]
            L.append(f"Sample {tag}: " + "; ".join(
                f"{m} mean gap {fmt(measure_stats(d2, m).get('mean'))}, outside null {measure_stats(d2, m).get('outside_null')}/{measure_stats(d2, m).get('n')}, "
                f"low-count weeks {int(d2['low_count_flag'].sum())}"
                for m in G.MEASURES if m not in skipped and measure_stats(d2, m)))
    L += ["", "## 4. Correlations (Spearman)", ""] + spearman_block(dfs, info)
    low = df[df["low_count_flag"].astype(bool)]["week_start"].tolist()
    L += ["", "## 5. Judgement calls and surprises", "",
          f"- **Labels.** As ground truth #1: `load_side_map(data/processed/labels, 'shared', 'main')`, i.e. the leave-the-venue-out "
          f"posting labels for the shared venue (rule `main`: score>=1 comments, >= 10 comments, share 0.75). {info['n_labelled']:,} "
          f"labelled users ({info['n_dem']:,} dem = L, {info['n_rep']:,} rep = R). The brief expected about 107,705; the file has "
          f"{info['n_labelled']:,} rows (no duplicates), which is what was used.",
          f"- **Heavy posters.** `exclude_heavy_posters: true`: as in GT1 (`heavy_set(root, week)`, users with > 500 replies that week, "
          f"`heavy_posters.parquet`, {info['n_heavy_rows']} user-weeks over {info['n_heavy_weeks']} weeks), a heavy poster counts as "
          f"unlabelled in that week, both as author and as target, so their replies leave the labelled unit. Replies removed by this: "
          f"{int(df['n_heavy_removed'].fillna(0).sum()):,} over the year. The label-free overall values keep all replies.",
          "- **Self-replies** (author = target) are kept when labelled (they count as same-side); total "
          f"{int(df['n_self_replies'].fillna(0).sum()):,}.",
          "- **Bootstrap.** Users (the repliers in the labelled unit) are resampled with replacement, 200 draws; each reply is weighted by "
          "the number of times its author was drawn; band = 2.5th-97.5th percentile of the weighted gap. Targets are not resampled.",
          "- **Shuffled-label null.** Within each week, the sides of the labelled users who appear (as author or target) in that week's "
          "labelled replies are permuted (group sizes kept), 100 permutations, seeds fixed per week (crc32 of the week); the same "
          "permutations serve all three measures. Outside the null = |real - null mean| > 2 null sd; the percentile rule is stored as "
          "`*_outside_pct`.",
          "- **Tokenisation.** body_clean (HTML entities already decoded; body as fallback, unescaped), lowercased; quote lines "
          "('>'), URLs and [removed]/[deleted] removed; tokens = letters and apostrophes, apostrophes at token edges stripped. "
          "Possessives stay one token (\"gop's\" does not match \"gop\"). Replies with 0 tokens are skipped for this measure.",
          ("- **Dictionary.** " + (f"`{info.get('dict_file')}` from OSF project bm8uy (root file `final_dict.csv`, {info.get('dict_n')} entries, "
                                   f"column `word`); identified as the published polarization dictionary because it is the only "
                                   f"final word list in the project root and has the expected ~205 entries (`dict_hclust.csv` holds the "
                                   f"same words with cluster labels). No wildcard entries. {len(info.get('dict_unmatchable') or [])} entries "
                                   f"cannot match single letter tokens and therefore never count: {', '.join(info.get('dict_unmatchable') or [])}."
                                   if "dict" not in skipped else skipped["dict"])),
          "- **Controversy and score** come from the raw dumps joined on comment id (raw `id` = edge `comment_id`, no `t1_` prefix; "
          f"weekly match share min {fmt(100 * df['raw_match_share'].astype(float).min(), 2)}%, mean "
          f"{fmt(100 * df['raw_match_share'].astype(float).mean(), 2)}%). Both are the values at archive time (`retrieved_on`), "
          "not at posting time. Unmatched replies are left out of these two measures only.",
          "- **Active authors** (vote denominator, following Cirulli et al. 2025): distinct authors other than `[deleted]` with at "
          "least one comment in that subreddit in that week (Monday 00:00 UTC start, the same week definition as the edges, checked "
          "on 4,000 ids), counted from all raw comments of the venue subreddits, merged across the two raw months a week can span. "
          "Bots (e.g. AutoModerator) are not removed. The samples use these full-week counts.",
          "- **Partial weeks.** 2015-12-28 and 2016-12-26 are kept and marked `partial`. The edges of the first week start on "
          "2016-01-01; its active-author count includes 2015-12-28..31 from the 2015-12 dump. For the last week only the 2016-12 dump "
          "was read (2017-01-01 comments, if any, are not in the active-author count or the join).",
          f"- **Low counts.** Weeks with a direction count under 200 (full data): {', '.join(low) if low else 'none'}.",
          "- **r/NeutralPolitics** is present in the edges, so its dictionary baseline uses its replies from the edges (all replies, no labels).",
          f"- **vLLM proxy.** The vLLM log has no pairs/s rate; the proxy is the mean of the logged prompt + generation throughput "
          f"(tokens/s) over the last 10 minutes of the newest `serve_*.log`, read read-only via \\\\wsl.localhost every 10 minutes. "
          f"Readings: {len(S.vllm_readings)}. Baseline: "
          f"{next((r['total'] for r in S.vllm_readings if r.get('role') == 'baseline'), 'n/a')} tok/s. Worker cuts: "
          f"{'; '.join(S.cuts) if S.cuts else 'none'}. {S.vllm_note}",
          f"- **Compute.** Up to {MAXW} worker processes at idle priority, limited live by `runs/gt2_v3/workers.txt`, the prep-jobs "
          f"Governor (`allowed()`), `runs/PAUSE_ALL` (checked before each task) and a 14 GB total-RSS stop; week analyses ran at most "
          f"{analysis_cap(info)} at a time (pilot peak {info.get('pilot_peak_gb', float('nan')):.2f} GB per week task). Largest task "
          f"peak memory {S.peak_task_gb:.2f} GB.",
          "- **Windows.** Started with `launch.py` (DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | "
          "IDLE_PRIORITY_CLASS, plus CREATE_BREAKAWAY_FROM_JOB when allowed, as `scripts/launch_job.py` does). `launch_job.py` itself was "
          "not reused because it only starts registered prep jobs from `config/prep_jobs.yaml`. A first launch with `pythonw.exe` "
          "workers failed at once (the venv pythonw redirector breaks the spawn pipes); the run was restarted with normal `python.exe` "
          "workers and one hidden console in the detached parent, so no windows open; one task per worker process (memory returned after each task). "
          "Everything runs with `python -I` because it reads a downloaded file.",
          "- **Ground truth #1 file.** " + ("found at the canonical path." if info.get("gt1_path") == "results/ground_truth/ground_truth_weekly.csv"
                                            else f"canonical path missing; used `{info.get('gt1_path')}`."),
          ]
    for n in S.notes:
        L.append(f"- Note: {n}")
    L += ["", "## 6. Draft paper section: Ground truth #2: method", "", method_text(info, df, skipped), ""]
    (RES / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    log("REPORT.md written")


def method_text(info: dict, df, skipped: dict) -> str:
    dict_part = ("(i) the rate of polarized language, measured with the polarization dictionary of Simchon et al. (2022) "
                 f"({info.get('dict_n', 205)} words): after lowercasing and removing quoted lines, URLs and deleted-text markers, each "
                 "reply was split into word tokens (letters and apostrophes) and scored as the share of its tokens that appear in the "
                 "dictionary; replies without tokens were dropped;"
                 if "dict" not in skipped else
                 "(i) the rate of polarized language from the dictionary of Simchon et al. (2022) was planned but not computed in this "
                 "version because the dictionary file was not available;")
    return (
        "Ground truth #2 measures whether replies that cross the partisan divide differ in tone and reception from replies within "
        "a side. We use the shared venue (r/politics and r/PoliticalDiscussion) and weekly windows (Monday start, UTC) from 28 December "
        "2015 to 26 December 2016; the first and last weeks are incomplete and are marked as partial. A reply enters the analysis when "
        f"both its author and the user it answers carry a posting-based side ({info['n_labelled']:,} labelled users; labels computed "
        "without the venue's own comments, users posting more than 500 replies in a week treated as unlabelled that week). Each reply "
        "has one of four direction types (left to left, left to right, right to left, right to right). Three reply-level measures are "
        f"kept separate: {dict_part} (ii) Reddit's controversiality flag; and (iii) the reply's score divided by the number of distinct "
        "active authors in its subreddit that week, a visibility correction following Cirulli et al. (2025). Flag and score were "
        "taken from the archived comment dumps and joined on comment id. For each week and measure we average replies within each "
        "direction type and define the gap as the cross-side minus same-side difference computed within each side and then averaged, "
        "((L->R - L->L) + (R->L - R->R)) / 2. To separate partisanship from composition, we permute the side labels among the users "
        "active in that week's labelled replies (100 permutations, group sizes fixed) and report the excess of the real gap over the "
        "permutation mean; a week is outside the null when the excess exceeds two permutation standard deviations. Uncertainty comes "
        "from a bootstrap over users (200 draws, each reply weighted by how often its author is drawn; 95% percentile band). As "
        "label-free references we report each measure over all venue replies and, for the dictionary, the rate in r/NeutralPolitics. "
        "The same procedure was repeated on 5% and 20% thread samples."
        + (" (The samples were not run in this version.)" if "s05" not in info.get("samples_done", []) else ""))


# ============================================================================ main
def acquire_lock() -> bool:
    import psutil
    lock = RUN / "lock"
    if lock.exists():
        try:
            pid = int(lock.read_text().strip() or 0)
        except Exception:
            pid = 0
        if pid and pid != os.getpid() and psutil.pid_exists(pid):
            try:
                if "python" in psutil.Process(pid).name().lower():
                    log(f"another run.py is active (pid {pid}); exiting")
                    return False
            except Exception:
                pass
    lock.write_text(str(os.getpid()))
    return True


def main() -> int:
    import argparse
    global GOV
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["dict"])
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        print(G.selftest())
        print(pool_test())
        return 0
    t_start = time.time()
    for d in (RES, RUN, SHARDS, WEEKDIR):
        d.mkdir(parents=True, exist_ok=True)
    if not acquire_lock():
        return 3
    G.lowprio()
    if not (RUN / "workers.txt").exists():
        (RUN / "workers.txt").write_text(str(MAXW))
    log(f"gt2_v3 run.py start pid={os.getpid()} args={vars(args)} python={sys.executable}")
    try:
        import yaml
        from src.prep_jobs.governor import Governor
        guard = yaml.safe_load((ROOT / "config/prep_jobs.yaml").read_text(encoding="utf-8"))["load_guard"]
        GOV = Governor(guard, RUN, RUNS, RUN)
        GOV.start()
        log(f"Governor loaded (reserved_cores {guard.get('reserved_cores')}; worker cap {MAXW} = min(12, cpus - reserved))")
    except Exception as e:
        note(f"Governor could not be loaded ({type(e).__name__}: {e}); using workers.txt, PAUSE_ALL and the RSS stop only")
    stop = threading.Event()
    threading.Thread(target=status_loop, args=(stop,), daemon=True).start()
    threading.Thread(target=vllm_loop, args=(stop,), daemon=True).start()
    heartbeat()
    try:
        return pipeline(args, t_start)
    except Exception as e:
        S.state = "failed"
        S.last_error = f"{type(e).__name__}: {e}"
        log("FATAL " + "".join(traceback.format_exception(e)))
        return 1
    finally:
        if S.state == "running":
            S.state = "done"
        try:
            G.write_json_atomic(build_status(), RUN / "status.json")
            G.write_json_atomic({"timings": S.timings, "notes": S.notes, "cuts": S.cuts, "failed": S.failed},
                                RUN / "run_meta.json")
        except Exception:
            pass
        stop.set()
        log(f"run.py exit state={S.state}")


def pipeline(args, t_start: float) -> int:
    S.stage = "inputs"
    try:
        info = stage0()
    except Exception as e:
        S.state = "stopped"
        stop_run(f"edges or labels could not be read: {type(e).__name__}: {e}")
        return 2
    skipped: dict[str, str] = {}
    if not info.get("dict_words"):
        skipped["dict"] = ("the polarization dictionary could not be downloaded or identified "
                           f"({info.get('dict_download_error', 'no word list found')}). In the morning: download `final_dict.csv` "
                           "from the root of OSF project https://osf.io/bm8uy/ (Files > OSF Storage > final_dict.csv), put it in "
                           "`data/external/simchon_dictionary/`, and run `.venv/Scripts/python.exe scripts/gt2_v3/run.py --only dict` "
                           "(adds the dictionary columns without redoing the others).")
        note("dictionary missing: measure 1 skipped")
    log(f"inputs ok: {info['n_labelled']:,} labelled users, {len(info['weeks'])} weeks, dictionary "
        f"{info.get('dict_file', 'MISSING')} ({info.get('dict_n', 0)} entries), GT1 {info.get('gt1_path')}")

    if args.only == "dict":
        if "dict" in skipped:
            log("--only dict: no dictionary found; nothing to do")
            return 2
        dfs = {}
        for tag in ("full", "s05", "s20"):
            have = [w for w in info["weeks"] if (WEEKDIR / tag / f"{w}.base.json").exists()]
            if not have:
                continue
            res = run_tasks(f"dict-only-{tag}", [week_task(info, tag, w, measures=("dict",), examples=(tag == "full"),
                                                           dict_only=True) for w in have])
            dfs[tag] = assemble(info, tag, {})
        info["pilot_weeks"] = pilot_weeks(info)
        write_examples(info, info["pilot_weeks"])
        meta = json.loads((RUN / "run_meta.json").read_text()) if (RUN / "run_meta.json").exists() else {}
        S.timings = {**meta.get("timings", {}), **S.timings}
        info["samples_done"] = [t for t in ("s05", "s20") if t in dfs]
        pilot_checks = json.loads((RUN / "pilot_checks.json").read_text()) if (RUN / "pilot_checks.json").exists() else {}
        info["pilot_peak_gb"] = pilot_checks.get("peak_gb", 3.0)
        write_report(info, dfs, {}, pilot_checks, "re-assembled after --only dict", t_start)
        return 0

    # ---------------------------------------------------------------- pilot
    pw = pilot_weeks(info)
    info["pilot_weeks"] = pw
    log(f"pilot weeks: {pw} (median venue count {info['pilot_median']:,.0f})")
    pm = sorted({m for w in pw for m in week_months(w)})
    ext = run_tasks("pilot-extract", [month_task(m) for m in pm])
    ext = {m: json.loads((SHARDS / "done" / f"{m}.json").read_text()) for m in pm if month_done(m)}
    run_tasks("pilot-analyse", [week_task(info, "full", w, examples=True) for w in pw
                                if not week_done("full", w, [m for m in G.MEASURES if m not in skipped])], analysis_cap=3)
    if not all((WEEKDIR / "full" / f"{w}.base.json").exists() for w in pw):
        note("some pilot weeks failed; pilot report is incomplete")
    try:
        pilot_checks = write_pilot_report(info, pw, ext, {}, skipped)
        write_examples(info, pw)
    except Exception as e:
        pilot_checks = {"error": f"{type(e).__name__}: {e}"}
        note(f"pilot report failed: {e}")
        info.setdefault("pilot_peak_gb", 3.0)
    G.write_json_atomic({**pilot_checks, "peak_gb": info.get("pilot_peak_gb")}, RUN / "pilot_checks.json")
    for m in ("contro",):
        vals = [(load_week("full", w)[m] or {}).get("overall") for w in pw]
        if all(not v for v in vals):
            skipped["contro"] = "controversiality was always 0 (or missing) in the pilot weeks"
            note(skipped["contro"])

    # ---------------------------------------------------------------- full run
    meas = [m for m in G.MEASURES if m not in skipped]
    tasks = [month_task(m) for m in MONTHS if not month_done(m)]
    tasks.sort(key=lambda t: -t["weight"])
    tasks += [week_task(info, "full", w) for w in info["weeks"] if not week_done("full", w, meas)]
    cap = analysis_cap(info)
    log(f"full run: {len(tasks)} tasks; week analyses at most {cap} at a time")
    run_tasks("full", tasks, analysis_cap=cap)
    dfs = {"full": assemble(info, "full", skipped)}

    # ---------------------------------------------------------------- samples
    now = dt.datetime.now(dt.timezone.utc)
    info["samples_done"] = []
    if now < SAMPLE_DEADLINE:
        for tag in ("s05", "s20"):
            ts = [week_task(info, tag, w) for w in info["weeks"] if not week_done(tag, w, meas)]
            run_tasks(f"sample-{tag}", ts, analysis_cap=min(MAXW, cap * 2))
            dfs[tag] = assemble(info, tag, skipped)
            info["samples_done"].append(tag)
        sample_note = "5% then 20% samples run (1% skipped as instructed); edges from edges_sampled, full-week active-author counts."
    else:
        sample_note = (f"skipped: the full run finished at {now.isoformat(timespec='minutes')}, after the Wednesday 10:00 UTC cut-off.")
        note(sample_note)
    write_report(info, dfs, skipped, pilot_checks, sample_note, t_start)
    S.stage = "done"
    log("ALL DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
