"""Pipeline A (Chowdhury, fp8 on the RTX 4080) in WEEK ORDER with per-week completion markers (decision 2026-11-26, Option 2).
Stage full with --order events (decision 2026-11-27, used for 20%): each week is completed (one-shot, then thinking) before the next.
Stages: oneshot (A1 stance+affect on every work-list item, A3 agreement on reply pairs) and think (A2 stance thinking pass on items whose A1 stance
is a side). Prompts are read verbatim from results/llm/prompt_drafts/PROMPTS_IN_USE.md. Temperature 0, seed 0. For one-shot calls the raw output
and the top-10 token probabilities at each answer's first token are saved (confidence scores, kept for later; not used to choose items).
Standard library + requests only (the 4080's Python has no pandas). Store: SQLite table labels(call, h, ...), one row per (call, pair hash).
usage: ~/vllm-env/bin/python run_a.py --stage oneshot --tier 5pct     (from ~/labelling_v3)
Exit codes: 0 done / STOP file, 3 server down, 4 slowdown or repeated errors (stop and report, do not retry blindly)."""
import argparse, csv, gzip, json, math, os, queue, signal, sqlite3, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

ap = argparse.ArgumentParser()
ap.add_argument("--stage", choices=["oneshot", "think", "full"], required=True,
                help="full = week by week: one-shot, then the thinking pass on that week's side comments; a week is marked when both are done")
ap.add_argument("--order", choices=["calendar", "events"], default="calendar", help="events: tier-1 event weeks, then tier-2, then the rest")
ap.add_argument("--tier", choices=["5pct", "20pct"], required=True)
ap.add_argument("--url", default="http://127.0.0.1:8100")
ap.add_argument("--conc", type=int, default=64)
ap.add_argument("--limit", type=int, default=0, help="smoke test: only the first N items")
ap.add_argument("--db", default="data/pipelineA_fp8.sqlite")
a = ap.parse_args()
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
MARK = ROOT / "markers"; MARK.mkdir(exist_ok=True)
STATUS = ROOT / f"status_A_{a.stage}_{a.tier}.json"
STOP = ROOT / "STOP_A"
EXPECTED = {"A1": 27.5, "A2": 3.05, "A3": 67.7}  # quant check, 4080 fp8, concurrency 64, one call type at a time

md = (ROOT / "PROMPTS_IN_USE.md").read_text(encoding="utf-8")


def fence(section):
    return md.split(f"## {section}", 1)[1].split("```", 2)[1].strip("\n")


P_A1, P_A2, P_A3 = fence("A1: stance + affect"), fence("A2: stance second look"), fence("A3: agreement")
Q = '"'
YN = "(yes|no|dont_know)"
LAB = {"stance": ["democratic", "republican", "dont_know"], "affect": ["yes", "no", "dont_know"], "agreement": ["yes", "no", "dont_know"]}
STANCE_SCHEMA = {"type": "object", "properties": {"stance": {"type": "string", "enum": LAB["stance"]}}, "required": ["stance"], "additionalProperties": False}
um = lambda c1, c2: f"Comment1: {c1[:1200]}\nComment2: {c2[:1200] or Q * 2}"
tls = threading.local()


def sess():
    s = getattr(tls, "s", None)
    if s is None:
        s = tls.s = requests.Session()
    return s


class Down(Exception):
    pass


class TooLong(Exception):
    """the prompt exceeds the server's 4096-token limit (e.g. 'zalgo' text, many tokens per character): recorded as unlabelled, not retried"""


def post(req):
    deadline, wait = time.time() + 300, 2
    while True:
        try:
            r = sess().post(f"{a.url}/v1/chat/completions", json=req | {"model": "qwen3.5-9b", "temperature": 0, "seed": 0}, timeout=900)
            if r.status_code == 400 and "maximum context length" in r.text:
                raise TooLong()
            if r.status_code < 500:
                r.raise_for_status()
                return r.json()
            err = f"HTTP {r.status_code}"
        except (requests.ConnectionError, requests.Timeout) as ex:
            err = repr(ex)
        if time.time() > deadline:
            raise Down(err)
        time.sleep(wait); wait = min(wait * 2, 30)


def conf(lp, field):
    """Confidence of the written value of `field`. Qwen merges '=' with the value's first characters ('=d', '=no', or a bare '='), and 'd' starts
    both democratic and dont_know, so per-label probabilities are not available from one token. Saved instead: p_chosen = probability of the
    tokens that spell the chosen value (product over those tokens), and the top-10 alternatives at each of those tokens."""
    if not lp:
        return None
    full = "".join(t["token"] for t in lp)
    pos = full.find(f"{field}=")
    if pos < 0:
        return None
    vs = pos + len(field) + 1                      # value start (character index)
    ve = full.find(" ", vs)                        # value end: next space, else end of the answer
    ve = len(full) if ve < 0 else ve
    toks, off = [], 0
    for t in lp:                                    # tokens whose characters overlap the value span
        a0, a1 = off, off + len(t["token"])
        off = a1
        if a1 > vs and a0 < ve and not t["token"].startswith("<|"):
            toks.append(t)
    if not toks:
        return None
    lg = sum(t["logprob"] for t in toks)
    return {"p_chosen": round(math.exp(lg), 6), "n_tok": len(toks),
            "tops": [[[c["token"], round(c["logprob"], 4)] for c in t.get("top_logprobs", [])] for t in toks]}


def kv(txt):
    return dict(x.split("=", 1) for x in (txt or "").split() if "=" in x)


def call_a1(it):
    j = post({"messages": [{"role": "system", "content": P_A1}, {"role": "user", "content": um(it["comment1"], it["comment2"])}], "max_tokens": 30,
              "logprobs": True, "top_logprobs": 10, "chat_template_kwargs": {"enable_thinking": False},
              "structured_outputs": {"regex": f"stance=(democratic|republican|dont_know) affect={YN}"}})
    ch = j["choices"][0]; txt = ch["message"]["content"]; d = kv(txt); lp = (ch.get("logprobs") or {}).get("content")
    ok = d.get("stance") in LAB["stance"] and d.get("affect") in LAB["affect"]
    return ok, {"stance": d.get("stance"), "affect": d.get("affect")}, txt, {"stance": conf(lp, "stance"), "affect": conf(lp, "affect")}, j["usage"]["completion_tokens"]


def call_a3(it):
    j = post({"messages": [{"role": "system", "content": P_A3}, {"role": "user", "content": f"Comment1: {it['comment1'][:1200]}\nComment2: {it['comment2'][:1200]}"}],
              "max_tokens": 10, "logprobs": True, "top_logprobs": 10, "chat_template_kwargs": {"enable_thinking": False},
              "structured_outputs": {"regex": f"agreement={YN}"}})
    ch = j["choices"][0]; txt = ch["message"]["content"]; d = kv(txt); lp = (ch.get("logprobs") or {}).get("content")
    return d.get("agreement") in LAB["agreement"], {"agreement": d.get("agreement")}, txt, {"agreement": conf(lp, "agreement")}, j["usage"]["completion_tokens"]


def call_a2(it, budget=256):
    m = [{"role": "system", "content": P_A2}, {"role": "user", "content": um(it["comment1"], it["comment2"])}]
    base = {"chat_template_kwargs": {"enable_thinking": True}, "continue_final_message": True, "add_generation_prompt": False}
    pre = "<think>\nThe author of Comment1"
    j1 = post(base | {"messages": m + [{"role": "assistant", "content": pre}], "max_tokens": budget, "stop": ["</think>"]})
    th = (j1["choices"][0]["message"]["content"] or "").split("</think>")[0]
    j2 = post(base | {"messages": m + [{"role": "assistant", "content": pre + th.rstrip() + "\n</think>\n\n"}], "max_tokens": 40,
                      "response_format": {"type": "json_schema", "json_schema": {"name": "x", "strict": True, "schema": STANCE_SCHEMA}}})
    txt = j2["choices"][0]["message"]["content"]
    try:
        st = json.loads(txt)["stance"]
    except Exception:
        st = None
    return st in LAB["stance"], {"stance": st, "thinking": th}, txt, None, j1["usage"]["completion_tokens"] + j2["usage"]["completion_tokens"]


CALLS = {"A1": call_a1, "A2": call_a2, "A3": call_a3}

db = sqlite3.connect(a.db, check_same_thread=False)
db.execute("PRAGMA journal_mode=WAL")
db.execute("""CREATE TABLE IF NOT EXISTS labels(call TEXT, h TEXT, fields TEXT, raw TEXT, conf TEXT, ok INTEGER, n_tokens INTEGER, latency REAL,
              model TEXT, quant TEXT, machine TEXT, created REAL, PRIMARY KEY(call, h))""")
done = {(c, h) for c, h, ok in db.execute("SELECT call, h, ok FROM labels") if ok}

items = [json.loads(l) for l in gzip.open(ROOT / f"data/worklist_A_{a.tier}.jsonl.gz", "rt", encoding="utf-8")]
if a.limit:
    items = items[:a.limit]
tasks = []
SIDES = ("democratic", "republican")
side = {h for h, f in db.execute("SELECT h, fields FROM labels WHERE call='A1' AND ok=1") if json.loads(f)["stance"] in SIDES}
if a.stage in ("oneshot", "full"):
    for it in items:
        tasks.append(("A1", it))
        if it["role"] == "edge":
            tasks.append(("A3", it))
else:
    tasks = [("A2", it) for it in items if it["h"] in side]
weeks = sorted({it["week"] for it in items})
if a.order == "events":
    ev = list(csv.DictReader(open(ROOT / "events_2016.csv", encoding="utf-8-sig")))
    t1 = {r["week_start"][:10] for r in ev if int(float(r["tier"])) == 1}
    t2 = {r["week_start"][:10] for r in ev if int(float(r["tier"])) == 2} - t1
    print(f"[A] week order: {len(t1 & set(weeks))} tier-1, {len(t2 & set(weeks))} tier-2, then the rest", flush=True)
    weeks = [w for w in weeks if w in t1] + [w for w in weeks if w in t2] + [w for w in weeks if w not in t1 | t2]
    ff = ROOT / "first_weeks.txt"                  # optional: week start dates to label before everything else, in the listed order
    if ff.exists():
        first = [w for w in ff.read_text().split() if w in weeks]
        weeks = first + [w for w in weeks if w not in first]
        print(f"[A] moved to the front: {first}", flush=True)
complete = set()  # full stage: weeks whose two phases have both ended
need = {w: 0 for w in weeks}
total = {w: {} for w in weeks}
todo = []
for c, it in tasks:
    total[it["week"]][c] = total[it["week"]].get(c, 0) + 1
    if (c, it["h"]) not in done:
        todo.append((c, it)); need[it["week"]] += 1
print(f"[A {a.stage} {a.tier}] {len(tasks):,} calls in {len(weeks)} weeks; to do {len(todo):,}", flush=True)

lock = threading.Lock()
wq = queue.Queue()
stats = {w: {"labelled": 0, "parse_fail": 0} for w in weeks}
ctr = {c: [] for c in CALLS}
cnt = {}  # full stage: (week, call) -> calls finished, including those already stored
if a.stage == "full":
    for c, it in tasks:
        if (c, it["h"]) in done:
            cnt[(it["week"], c)] = cnt.get((it["week"], c), 0) + 1
a1_items = {it["h"] for c, it in tasks if c == "A1"}
errs = []
marked = {p.name.split("__")[0] for p in MARK.glob(f"*__A_{a.stage}__{a.tier}.json")}
t0 = time.time()
stop = threading.Event()
signal.signal(signal.SIGTERM, lambda *_: stop.set())


def mark():
    for w in weeks:
        if need[w] > 0 or (a.stage == "full" and w not in complete):
            break
        if w in marked:
            continue
        rec = {"week": w, "pipeline": "A", "stage": a.stage, "tier": a.tier, "finished": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": "4080",
               "precision": "fp8", "calls": total[w], **stats[w]}
        (MARK / f"{w}__A_{a.stage}__{a.tier}.json").write_text(json.dumps(rec))
        marked.add(w)


def writer():
    buf, last = [], time.time()
    while True:
        x = wq.get()
        if x is None:
            break
        buf.append(x)
        if len(buf) >= 200 or time.time() - last > 5:
            with db:
                db.executemany("INSERT OR REPLACE INTO labels VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", buf)
            buf, last = [], time.time()
    if buf:
        with db:
            db.executemany("INSERT OR REPLACE INTO labels VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", buf)


def one(c, it):
    ts = time.time()
    ok, fields, raw, cf, ntok = False, {}, None, None, 0
    for attempt in range(2):
        try:
            ok, fields, raw, cf, ntok = CALLS[c](it)
        except TooLong:
            ok, fields, raw, cf, ntok = False, {"error": "too_long"}, "too_long", None, 0
            break
        if ok:
            break
    wq.put((c, it["h"], json.dumps(fields), raw, json.dumps(cf) if cf else None, int(ok), ntok, time.time() - ts, "qwen3.5-9b", "fp8", "4080", time.time()))
    with lock:
        ctr[c].append(time.time())
        stats[it["week"]]["labelled" if ok else "parse_fail"] += 1
        if not ok:
            errs.append(time.time())
        need[it["week"]] -= 1
        if c == "A1" and ok and fields["stance"] in SIDES:
            side.add(it["h"])
        if a.stage == "full":
            cnt[(it["week"], c)] = cnt.get((it["week"], c), 0) + 1
        if need[it["week"]] == 0:
            mark()


def gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,memory.used,utilization.gpu,power.draw,clocks.sm", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        t, m, u, p, c = [x.strip() for x in out.split(",")]
        return {"temp_c": int(t), "mem_mib": int(m), "util_pct": int(u), "power_w": float(p), "sm_clock_mhz": int(c)}
    except Exception:
        return {}


def report():
    while not stop.is_set():
        now = time.time()
        with lock:
            rates = {}
            for c, ts in ctr.items():
                ts[:] = [t for t in ts if t > now - 600]
                rates[c] = round(len(ts) / min(600, max(1, now - t0)), 2)
            left = sum(need.values())
            perr = len([t for t in errs if t > now - 600])
            cur = next((w for w in weeks if need[w] > 0), None)
        g = gpu()
        got = sum(rates.values())
        ratio = round(sum(r / EXPECTED[c] for c, r in rates.items()), 2) if got else None  # share of measured throughput, any call mix
        eta = left / got / 3600 if got else None
        if a.stage == "full" and ratio:
            with lock:
                rest = [w for w in weeks if w not in complete]
                ol = {c: sum(total[w].get(c, 0) - cnt.get((w, c), 0) for w in rest) for c in ("A1", "A3")}
                n1 = sum(v for (w, c), v in cnt.items() if c == "A1")
                share = len(side & a1_items) / n1 if n1 else 0.26
            sec = ol["A1"] / EXPECTED["A1"] + ol["A3"] / EXPECTED["A3"] + ol["A1"] * share / EXPECTED["A2"]
            eta = sec / ratio / 3600
        s = {"pipeline": "A", "stage": a.stage, "tier": a.tier, "machine": "4080", "precision": "fp8", "updated": time.strftime("%Y-%m-%d %H:%M:%S"),
             "left": left, "calls_per_s_10min": rates, "speed_vs_measured": ratio, "eta_h": round(eta, 1) if eta else None,
             "eta_h_with_margin": round(eta * 1.25, 1) if eta else None, "weeks_marked": len(marked), "weeks_total": len(weeks), "current_week": cur,
             "parse_fail_10min": perr, "gpu": g}
        STATUS.write_text(json.dumps(s, indent=1))
        with open(ROOT / "gpu_log.csv", "a") as f:
            f.write(f"{s['updated']},{a.stage},{a.tier},{g.get('temp_c')},{g.get('mem_mib')},{g.get('util_pct')},{g.get('power_w')},{g.get('sm_clock_mhz')},{got:.2f},{ratio}\n")
        stop.wait(60)


mark()
threading.Thread(target=writer, daemon=True).start()
threading.Thread(target=report, daemon=True).start()
rc = 0
try:
    with ThreadPoolExecutor(a.conc) as ex:
        def run(batch):
            futs = []
            for c, it in batch:
                if STOP.exists() or stop.is_set():
                    break
                futs.append(ex.submit(one, c, it))
                while len(futs) > a.conc * 4:
                    futs.pop(0).result()
            for f in futs:
                f.result()

        if a.stage != "full":
            run(todo)
        else:
            by_week = {w: [] for w in weeks}
            for c, it in todo:
                by_week[it["week"]].append((c, it))
            wk_items = {w: [] for w in weeks}
            for it in items:
                wk_items[it["week"]].append(it)
            for w in weeks:
                if w in marked:
                    complete.add(w)
                    continue
                run(by_week[w])                                   # phase 1: one-shot
                if STOP.exists() or stop.is_set():
                    break
                with lock:                                        # phase 2: thinking on this week's side comments
                    th = [("A2", it) for it in wk_items[w] if it["h"] in side]
                    total[w]["A2"] = len(th)
                    th = [(c, it) for c, it in th if (c, it["h"]) not in done]
                    need[w] += len(th)
                run(th)
                if STOP.exists() or stop.is_set():
                    break
                with lock:
                    complete.add(w)
                    mark()
except Down as e:
    print(f"[A] server down: {e}", flush=True); rc = 3
stop.set(); wq.put(None); time.sleep(2)
left = sum(need.values()) + (len(set(weeks) - complete) if a.stage == "full" else 0)
print(f"[A {a.stage} {a.tier}] {'done' if left == 0 else 'stopped'}: left {left:,}, weeks marked {len(marked)}/{len(weeks)}", flush=True)
sys.exit(rc if rc else (0 if left == 0 or a.limit or STOP.exists() else 1))
