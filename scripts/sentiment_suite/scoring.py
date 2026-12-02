"""B1 benchmark + B2 scoring orchestrator (main .venv; inference happens only in tox_venv worker processes).

    scoring.py bench                 -> benchmark.md / benchmark.json (2,000 random replies per model, 2 workers x 1,000)
    scoring.py score <frac_pct> [--deadline HH:MM] [--workers-cap N]

Work order: replies are put in hash deciles, bucket = crc32(comment_id) % 100; decile d = bucket // 10. Chunks
(<= 2,500 replies) are cut inside deciles, deciles processed in order 0..9, so the replies scored at any moment form
a deterministic hash subsample that is the same fraction in every week. Detoxify first, then RoBERTa, each up to
<frac_pct> (a multiple of 10). Scores: D:\\SNA_gt\\sentiment_suite\\scores\\<model>\\chunk_<decile>_<k>.csv.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard  # noqa: E402
from guard import OUT, TMP, STATUS_C, log, write_json, MAX_WORKERS  # noqa: E402

import datetime as dt
import json
import os
import subprocess
import threading
import time
import zlib

import numpy as np
import pandas as pd

TOX_PY = Path(r"D:\SNA_gt\tox_venv\Scripts\python.exe")
WORKER = Path(__file__).resolve().parent / "tox_worker.py"
CHUNK = 2500
CAIRO = dt.timezone(dt.timedelta(hours=2))
MODELS = ("toxicity", "roberta")


def env():
    from launch import child_env
    e = child_env()
    e.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1"})
    return e


def plan():
    tx = pd.read_parquet(TMP / "text.parquet", columns=["comment_id", "week", "text"])
    b = np.fromiter((zlib.crc32(c.encode()) % 100 for c in tx["comment_id"]), np.int16, len(tx))
    tx["bucket"] = b
    tx["decile"] = b // 10
    tx = tx.sort_values(["decile", "week", "comment_id"]).reset_index(drop=True)
    return tx


def chunk_list(tx, frac_pct):
    cdir = TMP / "chunks_in"
    cdir.mkdir(parents=True, exist_ok=True)
    out = []
    for d in range(frac_pct // 10):
        sub = tx[tx["decile"] == d]
        for k, s in enumerate(range(0, len(sub), CHUNK)):
            name = f"chunk_{d}_{k:03d}"
            p = cdir / f"{name}.jsonl"
            out.append((name, p, sub.iloc[s:s + CHUNK]))
    return out


def write_chunk(p, part):
    if p.exists():
        return
    tmp = p.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        for c, t in zip(part["comment_id"], part["text"]):
            fh.write(json.dumps({"comment_id": c, "text": t}) + "\n")
    os.replace(tmp, p)


class Worker:
    def __init__(self, model, i):
        self.model, self.i = model, i
        self.errf = open(guard.D_ROOT / "logs" / f"sentiment_suite.worker_{model}_{i}.log", "ab")
        self.p = subprocess.Popen([str(TOX_PY), "-I", str(WORKER), model, "serve"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=self.errf, env=env(), text=True, bufsize=1,
                                  creationflags=0x08000000 | 0x00004000)   # no window, BELOW_NORMAL
        ready = self.p.stdout.readline().strip()
        if not ready.startswith("READY"):
            raise RuntimeError(f"worker {model}/{i} failed to start: {ready!r}")
        log(f"worker {model}/{i} pid {self.p.pid}: {ready}")
        self.busy = None
        self.res = None
        self.suspended = False

    def give(self, name, inp, outp):
        self.busy = (name, time.time())
        self.res = None
        self.p.stdin.write(f"{inp}\t{outp}\n")
        self.p.stdin.flush()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        self.res = self.p.stdout.readline().strip()

    def suspend(self, on):
        import psutil
        if on != self.suspended:
            (psutil.Process(self.p.pid).suspend if on else psutil.Process(self.p.pid).resume)()
            self.suspended = on

    def close(self):
        try:
            self.suspend(False)
            self.p.stdin.write("QUIT\n")
            self.p.stdin.flush()
            self.p.wait(60)
        except Exception:
            self.p.kill()


def bench():
    tx = plan()
    rng = np.random.default_rng(20161108)
    sel = tx.iloc[np.sort(rng.choice(len(tx), 2000, replace=False))]
    bdir = TMP / "bench"
    bdir.mkdir(parents=True, exist_ok=True)
    halves = [sel.iloc[:1000], sel.iloc[1000:]]
    for i, h in enumerate(halves):
        write_chunk(bdir / f"bench_{i}.jsonl", h)
    res = {}
    for model in MODELS:
        t0 = time.time()
        ps = [subprocess.Popen([str(TOX_PY), "-I", str(WORKER), model, "bench", str(bdir / f"bench_{i}.jsonl"),
                                str(bdir / f"bench_{model}_{i}.csv"), "75"], stdout=subprocess.PIPE,
                               stderr=open(guard.D_ROOT / "logs" / f"sentiment_suite.bench_{model}_{i}.log", "ab"),
                               env=env(), text=True, creationflags=0x08000000 | 0x00004000) for i in range(2)]
        outs = [json.loads(p.communicate(timeout=400)[0].strip().splitlines()[-1]) for p in ps]
        wall = time.time() - t0
        n = sum(o["n"] for o in outs)
        sec = max(o["seconds"] for o in outs)
        rate = n / sec
        nt = pd.concat([pd.read_csv(bdir / f"bench_{model}_{i}.csv") for i in range(2)])
        res[model] = {"n_scored": n, "scoring_seconds_max_worker": sec, "wall_seconds_incl_load": wall,
                      "ms_per_reply_per_worker": float(np.mean([o["ms_per_reply"] for o in outs])),
                      "replies_per_s_2_workers": rate, "load_s": [o["load_s"] for o in outs], "cols": outs[0]["cols"],
                      "hours_all_617567_at_2_workers": 617567 / rate / 3600,
                      "share_truncated_512": float(nt["truncated"].mean()), "median_tokens": float(nt["ntok"].median())}
        log(f"benchmark {model}: {rate:.1f} replies/s with 2 workers; all replies would take "
            f"{res[model]['hours_all_617567_at_2_workers']:.2f} h")
    write_json(res, OUT / "benchmark.json")
    return res


def score(frac_pct, deadline, cap):
    safety = guard.Safety()
    tx = plan()
    log(f"scoring: {len(tx)} texts; fraction {frac_pct}% (deciles 0..{frac_pct // 10 - 1}); deadline {deadline:%H:%M} Cairo")
    chunks = chunk_list(tx, frac_pct)
    total_replies = sum(len(c[2]) for c in chunks)
    for model in MODELS:
        sdir = OUT / "scores" / model
        sdir.mkdir(parents=True, exist_ok=True)
        if (sdir / "COMPLETE").exists():
            log(f"scoring {model}: already complete")
            continue
        todo = [c for c in chunks if not (sdir / f"{c[0]}.csv").exists()]
        done_r = total_replies - sum(len(c[2]) for c in todo)
        log(f"scoring {model}: {len(chunks)} chunks, {len(todo)} to do")
        workers, t0, r0, last_hb = [], time.time(), done_r, 0
        stopped = False
        try:
            while todo or any(w.busy for w in workers):
                # collect finished
                for w in workers:
                    if w.busy and w.res is not None:
                        if not w.res.startswith("DONE"):
                            raise RuntimeError(f"worker {model}/{w.i}: {w.res!r} (see worker log)")
                        n = int(w.res.split()[2])
                        done_r += n
                        w.busy = None
                pause, mw = safety.brakes()
                cut, vpause = safety.vllm.poll()
                ls, cpu = safety.load()
                allowed = min(mw, 1 if cut else mw, cap or mw)
                hard_pause = pause or vpause or ls == "pause"
                for w in workers:     # >75% CPU or hand brake or vLLM pause: suspend running workers
                    w.suspend(bool(w.busy) and (ls == "pause" or vpause))
                now = dt.datetime.now(CAIRO)
                if now >= deadline and todo and not stopped:
                    log(f"scoring {model}: deadline {deadline:%H:%M} reached; no new chunks ({len(todo)} left); clean pause")
                    stopped = True
                if stopped:
                    todo = []
                can_give = todo and not hard_pause and ls == "ok"
                if can_give:
                    s = safety.status()
                    if s["hard"]:
                        log(f"STOP: {'; '.join(s['hard'])}")
                        raise SystemExit(1)
                    if not s["ok"]:
                        can_give = False
                        if not hasattr(score, "_fail_t"):
                            score._fail_t = time.time()
                            log(f"scoring: checks fail, waiting: {'; '.join(s['fails'])}")
                        elif time.time() - score._fail_t > 600:
                            log(f"scoring: checks still failing after 10 min, task paused: {'; '.join(s['fails'])}")
                            score._fail_t = time.time()
                    elif hasattr(score, "_fail_t"):
                        del score._fail_t
                        log("scoring: checks pass again")
                if can_give:
                    busy = sum(1 for w in workers if w.busy)
                    idle = [w for w in workers if not w.busy]
                    if busy < allowed:
                        if not idle and len(workers) < allowed:
                            workers.append(Worker(model, len(workers)))
                            idle = [workers[-1]]
                        if idle:
                            name, p, part = todo.pop(0)
                            write_chunk(p, part)
                            idle[0].give(name, str(p), str(sdir / f"{name}.csv"))
                            continue
                if time.time() - last_hb > 60:
                    last_hb = time.time()
                    el = time.time() - t0
                    rate = (done_r - r0) / el if el > 0 else 0
                    left = total_replies - done_r
                    eta = (dt.datetime.now(CAIRO) + dt.timedelta(seconds=left / rate)).strftime("%H:%M") if rate > 0 else "?"
                    st = json.loads(STATUS_C.read_text()) if STATUS_C.exists() else {}
                    st.update({"heartbeat": time.strftime("%Y-%m-%d %H:%M:%S"), "stage": f"B2 scoring {model}",
                               "replies_done": done_r, "replies_total": total_replies, "replies_per_s": round(rate, 1),
                               "eta_cairo": eta, "workers_busy": sum(1 for w in workers if w.busy), "allowed": allowed,
                               "load_state": ls, "cpu1": round(cpu), "vllm_cut": cut, "vllm_paused": vpause,
                               "hand_brake": pause, "pid": os.getpid(), "frac_pct": frac_pct})
                    write_json(st, STATUS_C)
                    if int(el) // 300 != int(el - 60) // 300:
                        log(f"scoring {model}: {done_r}/{total_replies} replies, {rate:.1f}/s, ETA {eta} Cairo, "
                            f"CPU {cpu:.0f}% ({ls}), workers {allowed}")
                time.sleep(2)
        finally:
            for w in workers:
                w.close()
        if not stopped:
            (sdir / "COMPLETE").write_text(json.dumps({"frac_pct": frac_pct, "replies": total_replies,
                                                       "finished": time.strftime("%Y-%m-%d %H:%M:%S")}))
            log(f"scoring {model}: COMPLETE ({total_replies} replies, {frac_pct}%)")
        else:
            break
    st = json.loads(STATUS_C.read_text()) if STATUS_C.exists() else {}
    st.update({"state": "scoring finished" if not stopped else "scoring paused at deadline",
               "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    write_json(st, STATUS_C)


if __name__ == "__main__":
    if sys.argv[1] == "bench":
        bench()
    else:
        frac = int(sys.argv[2])
        assert frac % 10 == 0 and 10 <= frac <= 100
        dl = "15:45"
        if "--deadline" in sys.argv:
            dl = sys.argv[sys.argv.index("--deadline") + 1]
        h, m = map(int, dl.split(":"))
        deadline = dt.datetime.now(CAIRO).replace(hour=h, minute=m, second=0, microsecond=0)
        cap = int(sys.argv[sys.argv.index("--workers-cap") + 1]) if "--workers-cap" in sys.argv else None
        score(frac, deadline, cap)
