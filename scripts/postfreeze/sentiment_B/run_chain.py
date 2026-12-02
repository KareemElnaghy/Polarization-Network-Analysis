"""Sentiment-B detached chain (post-freeze, exploratory, not part of the frozen results; GT package sha256 e298552ea126...).
Windows/3090 host CPU only. One detached pythonw process (BELOW_NORMAL) running resumable stages in order; every output is written
atomically and skipped when it exists. Heartbeat: D:\\sentiment_B_e298552ea126\\heartbeat.json (every 60 s). Log: ...\\logs\\chain.log.
Stop: create D:\\sentiment_B_e298552ea126\\STOP (clean exit). Pause: create ...\\PAUSE (resumes when removed).
Hard stop for CPU work: Fri 2026-12-04 05:00 Cairo (no new work after 04:55; running subprocesses killed at 05:00), then final evaluation.
Thread budget <= 6 (2 inference processes x 3 torch threads, or <= 6 single-thread scoring workers), lowered when other processes use the CPU.
Guards every 10 min: B full labelling calls_per_s_10min and 4080 A 20% rate (pause 15 min if > 5% below baseline; if the rate is still low
while paused, the drop is not ours: rebaseline and resume), other users' python/R CPU, C: free > 25 GB, own RSS < 7.5 GB."""
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path

for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[k] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import psutil  # noqa: E402
import sb  # noqa: E402
from sb import W, WK, OUT, log  # noqa: E402

BSTATUS = sb.REPO / "results/labelling_v3/status_B_full.json"
NO_WINDOW, BELOW = 0x08000000, 0x4000
INF_PROCS, INF_THREADS = 2, 3
CHUNK = 4000
MAXLEN = 128
STAGE_LIMIT_H = {"inf_roberta_5pct": 8, "score_5pct_a": 10, "inf_toxicity_5pct": 9, "score_5pct_b": 6, "full_weeks": 6, "score_20pct_vader": 4,
                 "inf_toxicity_20pct": 40, "score_20pct_tox": 12, "rob_20pct": 60, "leftovers": 60}


class Guard:
    def __init__(self):
        self.paused_reason = None
        self.budget = 6
        self.penalty = 0
        self.stage = "start"
        self.progress = {}
        self.b = {"week": None, "base": None, "hist": [], "pause_until": None, "rate": None}
        self.a = {"base": None, "hist": [], "pause_until": None, "rate": None}
        self.events = []
        self.last_rate_check = 0
        self.lock = threading.Lock()
        threading.Thread(target=self.loop, daemon=True).start()

    def ev(self, m):
        self.events.append(f"{time.strftime('%F %T')} {m}")
        self.events = self.events[-50:]
        log("GUARD " + m)

    # ---- rates
    def b_rate(self):
        try:
            st = json.loads(BSTATUS.read_text())
            age = time.time() - pd.Timestamp(st["updated"]).timestamp()
            if st.get("state") != "running" or age > 900:
                return None, None
            return float(st["calls_per_s_10min"]), st.get("current_week")
        except Exception:
            return None, None

    def a_rate(self):
        try:
            p = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "sna-ubuntu", "cat ~/labelling_v3/status_A_full_20pct.json"],
                               capture_output=True, text=True, timeout=40, creationflags=NO_WINDOW)
            st = json.loads(p.stdout)
            age = time.time() - pd.Timestamp(st["updated"]).timestamp()
            if age > 900:
                return None
            r = st["calls_per_s_10min"]
            return float(sum(v for v in r.values() if isinstance(v, (int, float)))) if isinstance(r, dict) else float(r)
        except Exception:
            return None

    def check_rate(self, d, name, rate, key=None):
        nowt = time.time()
        if rate is None:
            d["rate"] = None
            return
        d["rate"] = rate
        if name.startswith("B"):
            # Josh 01:38: fixed baseline ~15 calls/s; pause new work 15 min when B < 14.2 on two consecutive checks
            d["base"] = 15.0
            if d["pause_until"] is not None:
                if nowt < d["pause_until"]:
                    return
                self.ev(f"{name} {rate:.2f} after the 15-min pause: resuming")
                d["pause_until"], d["low"] = None, 0
                return
            d["low"] = d.get("low", 0) + 1 if rate < 14.2 else 0
            if d["low"] >= 2:
                d["pause_until"], d["low"] = nowt + 900, 0
                self.ev(f"{name} {rate:.2f} < 14.2 on two consecutive checks: pausing new work 15 min")
            return
        if key is not None and key != d.get("week"):
            d.update(week=key, base=None, pause_until=None)
        if d["pause_until"] is not None:
            if nowt < d["pause_until"]:
                return
            # end of a 15-min test pause: did the rate recover while we were paused?
            if rate >= 0.95 * d["base"]:
                self.penalty = min(4, self.penalty + 2)
                self.budget = max(2, min(self.budget, 6 - self.penalty))
                self.ev(f"{name} recovered to {rate:.2f} while paused (baseline {d['base']:.2f}): our load may matter; resuming with budget {self.budget}")
            else:
                self.ev(f"{name} still {rate:.2f} while paused (baseline {d['base']:.2f}): drop not caused by this job; rebaseline and resume")
                d["hist"] = [rate]
                d["base"] = rate
            d["pause_until"] = None
            return
        if d["base"] is None:
            d["hist"], d["base"] = [rate], rate
            self.ev(f"{name} baseline {rate:.2f}" + (f" (week {key})" if key else ""))
            return
        if rate < 0.95 * d["base"]:
            # A runs on the 4080 and cannot be slowed by this Windows job: test-pause for A at most once per 3 h (each drop is logged)
            if name.startswith("4080") and nowt - d.get("last_test", 0) < 3 * 3600:
                self.ev(f"{name} {rate:.2f} < 95% of baseline {d['base']:.2f}: logged only (A test pause done < 3 h ago; separate machine)")
            else:
                d["pause_until"], d["last_test"] = nowt + 900, nowt
                self.ev(f"{name} {rate:.2f} < 95% of baseline {d['base']:.2f}: pausing new work 15 min")
                return
        d["hist"] = (d.get("hist") or [])[-5:] + [rate]   # baseline = median of the last 6 readings (1 h), no upward ratchet
        d["base"] = float(np.median(d["hist"]))

    # ---- other users' CPU
    def others(self):
        me = {os.getpid()} | {c.pid for c in psutil.Process().children(recursive=True)}
        procs = []
        for p in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                if p.pid in me or p.pid == 0:
                    continue
                p.cpu_percent(None)
                procs.append(p)
            except Exception:
                pass
        time.sleep(3)
        tot, heavy = 0.0, []
        for p in procs:
            try:
                c = p.cpu_percent(None) / 100
                tot += c
                nm = (p.info["name"] or "").lower()
                if c > 0.5 and any(x in nm for x in ("python", "rscript", "rterm", "r.exe")):
                    heavy.append(f"{p.pid}:{nm}:{c:.1f}:{' '.join(p.info['cmdline'] or [])[:120]}")
            except Exception:
                pass
        return tot, heavy

    def loop(self):
        while True:
            try:
                reason = None
                if sb.PAUSE.exists():
                    reason = "PAUSE file"
                if shutil.disk_usage("C:\\").free / 1e9 < 25:
                    reason = f"C: free {shutil.disk_usage('C:/').free / 1e9:.1f} GB < 25"
                if shutil.disk_usage("D:\\").free / 1e9 < 8:
                    reason = f"D: free {shutil.disk_usage('D:/').free / 1e9:.1f} GB < 8"
                due_test = any(d["pause_until"] and time.time() >= d["pause_until"] for d in (self.b, self.a))
                try:
                    cap = int((W / "THREADS").read_text().split()[0])
                    if self.budget > cap:
                        self.ev(f"THREADS file: budget {self.budget} -> {cap}")
                        self.budget = cap
                except Exception:
                    pass
                if time.time() - self.last_rate_check >= 600 or due_test:
                    self.last_rate_check = time.time()
                    br, bw = self.b_rate()
                    self.check_rate(self.b, "B full labelling", br, bw)
                    self.check_rate(self.a, "4080 A 20%", self.a_rate())
                    oth, heavy = self.others()
                    nb = int(max(0, min(6 - self.penalty, np.floor(16 * 0.85 - oth))))
                    try:   # manual cap: D:\sentiment_B_e298552ea126\THREADS holds the max thread budget (e.g. 4); delete it for the default 6
                        nb = min(nb, int((W / "THREADS").read_text().split()[0]))
                    except Exception:
                        pass
                    if heavy:
                        self.ev(f"other python/R processes using CPU: {heavy}")
                    if nb != self.budget:
                        self.ev(f"other processes use {oth:.1f} cores (penalty {self.penalty}): thread budget {self.budget} -> {nb}")
                        self.budget = nb
                    self.others_cores = oth
                for d, nm in ((self.b, "B"), (self.a, "A")):
                    if d["pause_until"] and time.time() < d["pause_until"]:
                        reason = reason or f"{nm} rate test pause"
                if self.budget == 0:
                    reason = reason or "no spare CPU (other processes)"
                if reason != self.paused_reason:
                    if reason:
                        log(f"PAUSED: {reason}")
                    elif self.paused_reason:
                        log(f"RESUMED (was: {self.paused_reason})")
                    self.paused_reason = reason
                self.heartbeat()
            except Exception as e:
                log(f"guard error {e!r}")
            time.sleep(60)

    def heartbeat(self):
        rss = sum(p.memory_info().rss for p in [psutil.Process()] + psutil.Process().children(recursive=True)) / 1e9
        hb = {"tag": sb.TAG, "time": time.strftime("%F %T"), "pid": os.getpid(), "stage": self.stage, "progress": self.progress,
              "paused": self.paused_reason, "thread_budget": self.budget, "tree_rss_gb": round(rss, 2),
              "B_rate": self.b["rate"], "B_baseline": self.b["base"], "B_week": self.b.get("week"), "A_rate": self.a["rate"], "A_baseline": self.a["base"],
              "C_free_gb": round(shutil.disk_usage("C:\\").free / 1e9, 1), "D_free_gb": round(shutil.disk_usage("D:\\").free / 1e9, 1),
              "cutoff": str(sb.CUTOFF), "recent_guard_events": self.events[-10:]}
        sb.write_json(hb, W / "heartbeat.json")

    def wait_ok(self):
        """Blocks while paused. Returns False when work must stop (STOP file or cutoff)."""
        while True:
            if sb.STOP.exists():
                return False
            if sb.now() >= sb.CUTOFF_NEW_WORK:
                return False
            if self.paused_reason is None:
                return True
            time.sleep(20)


G = None


def stopping():
    return sb.STOP.exists() or sb.now() >= sb.CUTOFF_NEW_WORK


# ------------------------------------------------------------------------------------------------ text chunks for inference
def suite_ids():
    ids = set()
    for f in glob.glob(str(sb.SUITE / "roberta/chunk_*.csv")):
        ids |= set(pd.read_csv(f, usecols=["comment_id"]).comment_id)
    return ids


def suite_scores(model):
    return pd.concat([pd.read_csv(f) for f in glob.glob(str(sb.SUITE / f"{model}/chunk_*.csv"))]).drop_duplicates("comment_id")


def write_chunks(size, week, tx):
    d = WK / f"in/{size}/{week}"
    if (d / "DONE").exists():
        return
    d.mkdir(parents=True, exist_ok=True)
    tx = tx.sort_values("comment_id").reset_index(drop=True)
    for k, i in enumerate(range(0, len(tx), CHUNK)):
        p = d / f"c{k:03d}.jsonl"
        tx.iloc[i:i + CHUNK][["comment_id", "text"]].to_json(p.with_suffix(".tmp"), orient="records", lines=True, force_ascii=False)
        os.replace(p.with_suffix(".tmp"), p)
    (d / "DONE").write_text(str(len(tx)))


def prep_5pct():
    if (WK / "in/5pct/ALLDONE").exists():
        return
    have = suite_ids()
    tx = pd.read_parquet(r"D:\SNA_gt\tmp\sentiment_suite\text.parquet", columns=["comment_id", "week", "text"])
    ids = set(pd.read_parquet(sb.REPLIES["5pct"], columns=["comment_id"]).comment_id)
    tx = tx[tx.comment_id.isin(ids) & ~tx.comment_id.isin(have)]
    tx["week"] = tx.week.astype(str)
    for w, g in tx.groupby("week"):
        write_chunks("5pct", w, g)
    (WK / "in/5pct/ALLDONE").write_text(str(len(tx)))
    log(f"prep 5pct: {len(tx)} replies need scores (suite covers the rest)")


def prep_20pct_week(week, skip):
    d = WK / f"in/20pct/{week}"
    if (d / "DONE").exists():
        return
    import pyarrow.dataset as ds
    import pyarrow.compute as pc
    r = pd.read_parquet(sb.REPLIES["20pct"], columns=["comment_id"], filters=[("week", "==", week)])
    need = r[~r.comment_id.isin(skip)].comment_id
    t = ds.dataset(str(sb.REPO / "data/processed/edges_sampled/rate=0.2"), format="parquet", partitioning="hive").to_table(
        columns=["comment_id", "body_clean"], filter=(pc.field("week") == week) & pc.field("comment_id").isin(pa_list(need))).to_pandas()
    t = t.drop_duplicates("comment_id").rename(columns={"body_clean": "text"})
    miss = set(need) - set(t.comment_id)
    if miss:
        raise RuntimeError(f"20pct {week}: text missing for {len(miss)} replies")
    write_chunks("20pct", week, t)


def pa_list(s):
    import pyarrow as pa
    return pa.array(list(s), type=pa.string())


# ------------------------------------------------------------------------------------------------ inference
def chunks_for(size, weeks):
    out = []
    for w in weeks:
        out += sorted(glob.glob(str(WK / f"in/{size}/{w}/c*.jsonl")))
    return out


def out_for(model, chunk):
    p = Path(chunk)
    return WK / f"out/{model}/{p.parent.parent.name}/{p.parent.name}/{p.stem}.csv"


def run_inference(model, chunks, label):
    todo = [c for c in chunks if not out_for(model, c).exists()]
    n_rep = sum(1 for c in todo for _ in open(c, encoding="utf-8"))
    log(f"{label}: {len(todo)} chunks ({n_rep} replies) to score, {len(chunks) - len(todo)} done")
    t0, done_rep = time.time(), 0
    running = {}
    it = iter(todo)
    nxt = next(it, None)
    while nxt is not None or running:
        for c, (p, n) in list(running.items()):
            if p.poll() is not None:
                del running[c]
                if p.returncode == 0 and out_for(model, c).exists():
                    done_rep += n
                else:
                    log(f"{label}: chunk {c} failed rc={p.returncode} (see logs/infer_stderr.log)")
        if sb.now() >= sb.CUTOFF or sb.STOP.exists():
            for c, (p, n) in running.items():
                p.kill()
            log(f"{label}: stopped (STOP or cutoff) with {len(running)} chunks killed")
            return False
        el = time.time() - t0
        G.progress = {"stage": label, "replies_done": done_rep, "replies_todo": n_rep, "per_s": round(done_rep / el, 1) if el > 60 else None,
                      "eta_h": round((n_rep - done_rep) / (done_rep / el) / 3600, 1) if done_rep and el > 60 else None}
        procs = INF_PROCS if G.budget >= 4 else 1          # 6 -> 2 x 3 threads, 4-5 -> 2 x 2, 2-3 -> 1 x budget
        thr = max(1, min(INF_THREADS, G.budget // procs)) if G.budget else 1
        if nxt is not None and len(running) < procs and not stopping() and G.paused_reason is None:
            o = out_for(model, nxt)
            o.parent.mkdir(parents=True, exist_ok=True)
            n = sum(1 for _ in open(nxt, encoding="utf-8"))
            p = subprocess.Popen([str(sb.TOXPY), "-I", str(sb.INFER), model, str(MAXLEN), "0", str(thr), "score", nxt, str(o)],
                                 stdout=subprocess.DEVNULL, stderr=open(W / "logs/infer_stderr.log", "a"), creationflags=NO_WINDOW | BELOW)
            running[nxt] = (p, n)
            nxt = next(it, None)
            continue
        if nxt is not None and stopping() and not running:
            log(f"{label}: no new chunks after {sb.CUTOFF_NEW_WORK} / STOP")
            return False
        time.sleep(2)
    log(f"{label}: finished {done_rep} replies in {(time.time() - t0) / 3600:.2f} h")
    return True


# ------------------------------------------------------------------------------------------------ per-week sentiment tables
_SUITE = {}
_FIVE = {}


def build_sent(model, size, week):
    """All edge-set replies of the week must have a score (suite fp32/512, else this job fp32/128); otherwise the week is not built."""
    p = sb.sent_path(model, size, week)
    if p.exists():
        return True
    if model not in _SUITE:
        _SUITE[model] = suite_scores(model)
    ids = pd.read_parquet(sb.REPLIES[size], columns=["comment_id"], filters=[("week", "==", week)]).comment_id
    cols = sb.MODEL_COLS[model]
    parts = [_SUITE[model][_SUITE[model].comment_id.isin(ids)][["comment_id"] + cols].assign(src="suite_fp32_512")]
    for f in glob.glob(str(WK / f"out/{model}/{size}/{week}/c*.csv")):
        parts.append(pd.read_csv(f)[["comment_id"] + cols].assign(src="sb_fp32_128"))
    if size == "20pct":
        if (model, "5pct") not in _FIVE:
            fs = glob.glob(str(WK / f"sent/{model}/5pct/*.parquet"))
            _FIVE[model, "5pct"] = pd.concat([pd.read_parquet(f) for f in fs]) if fs else pd.DataFrame(columns=["comment_id"] + cols + ["src"])
        parts.append(_FIVE[model, "5pct"][_FIVE[model, "5pct"].comment_id.isin(ids)])
    s = pd.concat(parts).drop_duplicates("comment_id")
    s = s[s.comment_id.isin(ids)]
    cov = len(s) / len(ids)
    if cov < 1:
        log(f"sent {model} {size} {week}: coverage {cov:.4f} < 1: week not built")
        return False
    s["tag"] = sb.TAG
    sb.atomic_parquet(s, p)
    return True


# ------------------------------------------------------------------------------------------------ scoring
def run_scoring(tasks, label, limit_h):
    todo = [t for t in tasks if not sb.score_path(t["size"], t["arm"], t["stage"], t["week"], t.get("seed")).exists()]
    log(f"{label}: {len(todo)} scoring tasks to run, {len(tasks) - len(todo)} done")
    if not todo:
        return True
    t0, n = time.time(), 0
    secs = []
    with ProcessPoolExecutor(6) as ex:
        running = set()
        it = iter(todo)
        nxt = next(it, None)
        while nxt is not None or running:
            if running:
                fin, _ = wait(running, timeout=5, return_when=FIRST_COMPLETED)
                for f in fin:
                    running.discard(f)
                    try:
                        t, s = f.result()
                        n += 1
                        secs.append(s)
                    except Exception as e:
                        n += 1
                        log(f"{label}: TASK FAILED {e!r}")
            el = time.time() - t0
            G.progress = {"stage": label, "tasks_done": n, "tasks_todo": len(todo), "mean_task_s": round(float(np.mean(secs)), 1) if secs else None}
            over = el > 3600 * limit_h
            if nxt is not None and (stopping() or over):
                if over:
                    log(f"{label}: stage time limit {limit_h} h reached; no new tasks")
                nxt = None
                continue
            rss = sum(p.memory_info().rss for p in psutil.Process().children(recursive=True)) / 1e9
            if nxt is not None and len(running) < max(1, G.budget) and G.paused_reason is None and rss < 6.5:
                running.add(ex.submit(sb.score_task, nxt))
                nxt = next(it, None)
            elif not running:
                time.sleep(5)
    log(f"{label}: {n} tasks in {(time.time() - t0) / 3600:.2f} h (mean {np.mean(secs) if secs else 0:.0f} s/task)")
    return n == len(todo)


def T(size, weeks, arms, stage="point", seeds=(None,)):
    return [{"size": size, "week": w, "arm": a, "stage": stage, "seed": s} for s in seeds for a in arms for w in weeks]


# ------------------------------------------------------------------------------------------------ full weeks (VADER arms + B references)
def prep_full_week(week):
    p = WK / f"full/{week}.parquet"
    if p.exists():
        return True
    import pyarrow.dataset as ds
    import pyarrow.compute as pc
    fr = sb.BFULL / f"full_replies_{week}.parquet"
    if not fr.exists():
        log(f"full {week}: {fr.name} not prepared yet (incwatch builds it): skipped for now")
        return False
    r = pd.read_parquet(fr)
    hs = pa_list(r.h.unique())
    cols = ["pair_hash", "p_agree", "p_neutral", "p_disagree", "f_agreement"]
    labs = []
    for src in [sb.B20_UNION] + sorted(sb.BFULL.glob("b_full_labels_*.parquet"))[-1:]:
        for _ in range(5):
            try:
                labs.append(ds.dataset(str(src)).to_table(columns=cols, filter=pc.field("pair_hash").isin(hs)).to_pandas())
                break
            except Exception as e:
                log(f"full {week}: read {src.name} failed ({e!r}); retry")
                time.sleep(30)
                src = sorted(sb.BFULL.glob("b_full_labels_*.parquet"))[-1] if "b_full" in src.name else src
    lab = pd.concat(labs).drop_duplicates("pair_hash", keep="last")
    r = r.merge(lab, left_on="h", right_on="pair_hash", how="left").drop(columns="pair_hash")
    r["week"] = r.week.astype(str)
    ok = r.groupby("link_id").p_agree.apply(lambda x: x.notna().all())
    comp = set(ok[ok].index)
    cov_t, cov_p = len(comp) / len(ok), float(r.p_agree.notna().mean())
    r = r[r.link_id.isin(comp)].reset_index(drop=True)
    sys.path.insert(0, str(sb.REPO))
    from src.algorithms.llm.data import load_full
    tx = load_full(weeks=[week], root=str(sb.REPO / "data/processed/edges_clean"))[["comment_id", "body"]].drop_duplicates("comment_id")
    r = r.merge(tx, on="comment_id", how="left")
    if r.body.isna().any():
        log(f"full {week}: text missing for {int(r.body.isna().sum())} replies: BLOCKED")
        return False
    sys.path.insert(0, str(sb.RQ3REPO))
    from rq3.prep_replies import vader_chunk
    nproc = max(1, min(4, G.budget))
    with ProcessPoolExecutor(nproc) as ex:
        res = list(ex.map(vader_chunk, np.array_split(r.body.to_numpy(), 64)))
    r["vader"] = np.concatenate([np.array(x) for x in res])
    r = r.drop(columns="body")
    r["tag"] = sb.TAG
    sb.atomic_parquet(r, p)
    sb.write_json({"week": week, "coverage_threads": cov_t, "coverage_pairs": cov_p, "n_replies": len(r), "tag": sb.TAG}, WK / f"full/{week}.meta.json")
    log(f"full {week}: prepared {len(r)} replies (complete threads {cov_t:.4f}, pairs {cov_p:.4f})")
    return True


def stage_full():
    weeks = [w for w in sb.b_full_done() if w not in sb.PARTIAL]
    ready = [w for w in weeks if prep_full_week(w)]
    sb.write_json({"completed_B_full_weeks": weeks, "prepared": ready, "time": time.strftime("%F %T"), "tag": sb.TAG}, WK / "full/weeks.json")
    return run_scoring(T("full", ready, ["vader_soft", "vader3", "llm_cont", "llm_bin"]), "score_full", STAGE_LIMIT_H["full_weeks"])


# ------------------------------------------------------------------------------------------------ evaluation
def evaluate(tag):
    py = Path(sys.executable).with_name("python.exe")
    p = subprocess.run([str(py), str(Path(__file__).with_name("eval_sb.py"))], capture_output=True, text=True, creationflags=NO_WINDOW | BELOW, timeout=7200)
    log(f"eval ({tag}) rc={p.returncode} {(p.stdout or '')[-300:]} {(p.stderr or '')[-600:] if p.returncode else ''}")


def priority_20pct():
    """Weeks with the final A 20% result first (tier round-robin), then the other full weeks (tier round-robin, seed 20261201 shuffle)."""
    import random
    import csv
    rows = {r["week"]: r for r in csv.DictReader(open(sb.REPO / "results/week_selection/week_table.csv"))}

    def tier(w):
        for t, k in ((1, "n_tier1"), (2, "n_tier2"), (3, "n_tier3")):
            if int(rows[w][k] or 0) > 0:
                return f"T{t}"
        return "NONEVENT"
    a20 = []
    try:
        p = subprocess.run(["ssh", "-o", "BatchMode=yes", "sna-ubuntu",
                            "cat $(ls -t ~/analysis_v3/rq124_5pct/results/compare_5v20/A20_final_*.csv | head -1)"],
                           capture_output=True, text=True, timeout=60, creationflags=NO_WINDOW)
        a = pd.read_csv(io.StringIO(p.stdout), dtype={"week": str})
        a20 = sorted(a.week.dropna().astype(str))
    except Exception as e:
        log(f"A20 list from the 4080 failed ({e!r}); using the reference copy")
        a20 = sorted(pd.read_csv(sb.W / "ref/results/compare_5v20/A20_final_7a01687f1c16.csv", dtype={"week": str}).week)
    full = sb.weeks_full()

    def rr(ws, seed):
        g = {k: [] for k in ("T1", "T2", "T3", "NONEVENT")}
        for w in sorted(ws):
            g[tier(w)].append(w)
        rng = random.Random(seed)
        for k in g:
            rng.shuffle(g[k])
        o = []
        while any(g.values()):
            for k in g:
                if g[k]:
                    o.append(g[k].pop(0))
        return o
    first = rr([w for w in a20 if w in full], 20261202)
    rest = rr([w for w in full if w not in first], 20261201)
    order = first + rest
    pd.DataFrame({"position": range(1, len(order) + 1), "week": order, "tier": [tier(w) for w in order],
                  "has_A20": [w in a20 for w in order]}).assign(tag=sb.TAG).to_csv(W / "results_mirror_priority_20pct.csv", index=False)
    shutil.copy(W / "results_mirror_priority_20pct.csv", OUT / "priority_20pct_weeks.csv")
    return order


# ------------------------------------------------------------------------------------------------ main
def main():
    global G
    (W / "logs").mkdir(parents=True, exist_ok=True)
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    log(f"chain start pid {os.getpid()} ({sb.TAG})")
    G = Guard()
    W5, WF = sb.weeks_all(), sb.weeks_full()
    G.stage = "prep_5pct"
    prep_5pct()
    order20 = priority_20pct()
    log(f"20% priority order: {order20}")

    G.stage = "inf_roberta_5pct"
    ok = G.wait_ok() and run_inference("roberta", chunks_for("5pct", W5), "inf_roberta_5pct")
    built = [w for w in W5 if build_sent("roberta", "5pct", w)]
    G.stage = "score_5pct_a"
    if not stopping():
        run_scoring(T("5pct", [w for w in W5 if w in built], ["rob_soft", "rob_hard"]) + T("5pct", W5, ["vader_soft"])
                    + T("5pct", [w for w in WF if w in built], ["rob_soft"], "split", (0, 1, 2, 3, 4))
                    + T("5pct", [w for w in WF if w in built], ["rob_hard"], "split", (0,)) + T("5pct", WF, ["vader_soft"], "split", (0,)),
                    "score_5pct_a", STAGE_LIMIT_H["score_5pct_a"])
        evaluate("after 5% RoBERTa")

    G.stage = "inf_toxicity_5pct"
    if not stopping():
        G.wait_ok() and run_inference("toxicity", chunks_for("5pct", W5), "inf_toxicity_5pct")
    built_t = [w for w in W5 if build_sent("toxicity", "5pct", w)]
    G.stage = "score_5pct_b"
    if not stopping():
        run_scoring(T("5pct", built_t, ["tox_soft", "tox_hard"]) + T("5pct", [w for w in WF if w in built_t], ["tox_soft", "tox_hard"], "split", (0,)),
                    "score_5pct_b", STAGE_LIMIT_H["score_5pct_b"])

    G.stage = "full_weeks"
    if not stopping():
        stage_full()
        evaluate("after 5% toxicity + full weeks")

    G.stage = "score_20pct_vader"
    if not stopping():
        run_scoring(T("20pct", W5, ["vader_soft"]), "score_20pct_vader", STAGE_LIMIT_H["score_20pct_vader"])

    G.stage = "inf_toxicity_20pct"
    five = set(pd.read_parquet(sb.REPLIES["5pct"], columns=["comment_id"]).comment_id) | suite_ids()
    w20 = order20 + [w for w in W5 if w not in order20]   # partial weeks last
    for w in w20:
        if stopping():
            break
        G.progress = {"stage": "prep_20pct", "week": w}
        try:
            prep_20pct_week(w, five)
        except Exception as e:
            log(f"prep 20pct {w} failed: {e!r}")
    del five
    # week by week in priority order (inference -> 100%-coverage check -> scoring), so every finished week is scored even if the cutoff
    # arrives before all 51 weeks (changed 01:45 when the budget was cut to 4 threads; toxicity 20% no longer fits in full)
    t0 = time.time()
    for i, w in enumerate(order20):
        if stopping() or time.time() - t0 > 3600 * STAGE_LIMIT_H["inf_toxicity_20pct"]:
            break
        if not (WK / f"in/20pct/{w}/DONE").exists():
            continue
        G.stage = "tox_20pct"
        G.wait_ok() and run_inference("toxicity", chunks_for("20pct", [w]), f"inf_toxicity_20pct {w} ({i + 1}/{len(order20)})")
        if stopping() or not build_sent("toxicity", "20pct", w):
            break
        run_scoring(T("20pct", [w], ["tox_soft", "tox_hard"]) + T("20pct", [w], ["tox_soft"], "split", (0,)), f"score_tox_20pct {w}", 3)
        sb.write_json({"tox_20pct_weeks_done": [x for x in order20 if sb.score_path("20pct", "tox_soft", "point", x).exists()], "tag": sb.TAG},
                      W / "tox20_weeks_done.json")
        if (i + 1) % 6 == 0:
            stage_full()
            evaluate(f"after {i + 1} toxicity 20% weeks")
    if not stopping():
        stage_full()
        evaluate("after 20% toxicity")

    G.stage = "rob_20pct"
    t0 = time.time()
    for i, w in enumerate(order20):
        if stopping() or time.time() - t0 > 3600 * STAGE_LIMIT_H["rob_20pct"]:
            break
        if not (WK / f"in/20pct/{w}/DONE").exists():
            continue
        G.wait_ok() and run_inference("roberta", chunks_for("20pct", [w]), f"inf_roberta_20pct {w} ({i + 1}/{len(order20)})")
        if stopping() or not build_sent("roberta", "20pct", w):
            break
        run_scoring(T("20pct", [w], ["rob_soft", "rob_hard"]) + T("20pct", [w], ["rob_soft"], "split", (0,)), f"score_rob_20pct {w}", 3)
        if (i + 1) % 4 == 0:
            stage_full()
            evaluate(f"after {i + 1} RoBERTa 20% weeks")
        sb.write_json({"rob_20pct_weeks_done": [x for x in order20 if sb.score_path("20pct", "rob_soft", "point", x).exists()], "tag": sb.TAG},
                      W / "rob20_weeks_done.json")

    G.stage = "leftovers"
    if not stopping():
        rob20 = [x for x in order20 if sb.score_path("20pct", "rob_soft", "point", x).exists()]
        run_scoring(T("5pct", WF, ["rob_hard", "vader_soft", "tox_soft", "tox_hard", "vader3"], "split", (1, 2, 3, 4))
                    + T("20pct", WF, ["vader_soft", "tox_hard"], "split", (0,)) + T("20pct", rob20, ["rob_soft"], "split", (1, 2, 3, 4)),
                    "leftovers", STAGE_LIMIT_H["leftovers"])
    G.stage = "final_eval"
    stage_full() if not stopping() else None
    if not sb.STOP.exists():   # a STOP (manual restart) skips the evaluation; cutoff or normal end runs it
        evaluate("final")
    log("chain finished" + (" (cutoff/STOP reached)" if stopping() else ""))
    (W / "CHAIN_FINISHED").write_text(time.strftime("%F %T"))
    G.stage = "finished"
    G.heartbeat()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("CHAIN CRASHED:\n" + traceback.format_exc())
        raise
