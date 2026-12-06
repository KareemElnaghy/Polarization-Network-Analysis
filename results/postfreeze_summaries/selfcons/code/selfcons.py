"""Self-consistency harness (RULES.md). One process per pipeline/machine; results in a sqlite table rows(pid, arm, rep, call, fields, raw, ok, ...), resume-safe.
A (4080, stdlib + requests):   python3 selfcons.py --pipeline A --arm P --reps 1,2,3 --sample sample.jsonl --db rows_A.sqlite
B (WSL, ~/pna-env python):     python selfcons.py --pipeline B --arm P --reps 1,2,3 --sample /mnt/d/.../sample.jsonl --db /mnt/d/.../rows_B.sqlite
Arms: P temp 0 seed 0 (shuffled order, concurrency 64/48/32 by rep) | S temp 0.7 seeds 100+rep | Q paraphrased prompts temp 0 seed 1.
Exit: 0 done, 3 server down."""
import argparse, json, os, queue, random, sqlite3, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

ap = argparse.ArgumentParser()
ap.add_argument("--pipeline", choices=["A", "B"], required=True)
ap.add_argument("--arm", choices=["P", "S", "Q"], required=True)
ap.add_argument("--reps", default="1,2,3")
ap.add_argument("--sample", required=True)
ap.add_argument("--db", required=True)
ap.add_argument("--url", default=None)
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--status", default=None)
a = ap.parse_args()
HERE = Path(__file__).resolve().parent
url = a.url or ("http://127.0.0.1:8100" if a.pipeline == "A" else "http://127.0.0.1:8000")
CONC = {1: 64, 2: 48, 3: 32}
ARM = {"P": lambda r: (0.0, 0), "S": lambda r: (0.7, 100 + r), "Q": lambda r: (0.0, 1)}[a.arm]
sample = [json.loads(l) for l in open(a.sample, encoding="utf-8")]
if a.limit:
    sample = sample[:a.limit]
reps = [int(x) for x in a.reps.split(",")]
if a.arm == "Q":
    reps = [1]
tls = threading.local()


class Down(Exception):
    pass


class TooLong(Exception):
    pass


def post(req):
    deadline, wait = time.time() + 300, 2
    s = getattr(tls, "s", None) or requests.Session(); tls.s = s
    while True:
        try:
            r = s.post(f"{url}/v1/chat/completions", json=req, timeout=900)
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


db = sqlite3.connect(a.db, check_same_thread=False)
db.execute("PRAGMA journal_mode=WAL")
db.execute("""CREATE TABLE IF NOT EXISTS rows(pid INTEGER, arm TEXT, rep INTEGER, call TEXT, fields TEXT, raw TEXT, ok INTEGER, n_tokens INTEGER,
              latency REAL, temperature REAL, seed INTEGER, created REAL, PRIMARY KEY(pid, arm, rep, call))""")
dblock = threading.Lock()
pending = []


def save(row):
    with dblock:
        pending.append(row)
        if len(pending) >= 100:
            flush()


def flush():
    if pending:
        with db:
            db.executemany("INSERT OR REPLACE INTO rows VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", pending)
        pending.clear()


def kv(txt):
    return dict(x.split("=", 1) for x in (txt or "").split() if "=" in x)


if a.pipeline == "A":
    md = (HERE / "PROMPTS_IN_USE.md").read_text(encoding="utf-8")
    fence = lambda sec: md.split(f"## {sec}", 1)[1].split("```", 2)[1].strip("\n")
    if a.arm == "Q":
        sys.path.insert(0, str(HERE)); import paraphrase as pp
        P1, P2, P3 = pp.Q_A1, pp.Q_A2, pp.Q_A3
    else:
        P1, P2, P3 = fence("A1: stance + affect"), fence("A2: stance second look"), fence("A3: agreement")
    Q = '"'; YN = "(yes|no|dont_know)"
    LAB = {"stance": ["democratic", "republican", "dont_know"], "affect": ["yes", "no", "dont_know"], "agreement": ["yes", "no", "dont_know"]}
    SCHEMA = {"type": "object", "properties": {"stance": {"type": "string", "enum": LAB["stance"]}}, "required": ["stance"], "additionalProperties": False}
    um = lambda c1, c2: f"Comment1: {c1[:1200]}\nComment2: {c2[:1200] or Q * 2}"

    def call_a1(it, t, sd):
        j = post({"messages": [{"role": "system", "content": P1}, {"role": "user", "content": um(it["comment1"], it["comment2"])}], "max_tokens": 30,
                  "logprobs": True, "top_logprobs": 10, "chat_template_kwargs": {"enable_thinking": False},
                  "structured_outputs": {"regex": f"stance=(democratic|republican|dont_know) affect={YN}"}, "model": "qwen3.5-9b", "temperature": t, "seed": sd})
        txt = j["choices"][0]["message"]["content"]; d = kv(txt)
        return d.get("stance") in LAB["stance"] and d.get("affect") in LAB["affect"], {"stance": d.get("stance"), "affect": d.get("affect")}, txt, j["usage"]["completion_tokens"]

    def call_a3(it, t, sd):
        j = post({"messages": [{"role": "system", "content": P3}, {"role": "user", "content": f"Comment1: {it['comment1'][:1200]}\nComment2: {it['comment2'][:1200]}"}],
                  "max_tokens": 10, "logprobs": True, "top_logprobs": 10, "chat_template_kwargs": {"enable_thinking": False},
                  "structured_outputs": {"regex": f"agreement={YN}"}, "model": "qwen3.5-9b", "temperature": t, "seed": sd})
        txt = j["choices"][0]["message"]["content"]; d = kv(txt)
        return d.get("agreement") in LAB["agreement"], {"agreement": d.get("agreement")}, txt, j["usage"]["completion_tokens"]

    def call_a2(it, t, sd, budget=256):
        m = [{"role": "system", "content": P2}, {"role": "user", "content": um(it["comment1"], it["comment2"])}]
        base = {"chat_template_kwargs": {"enable_thinking": True}, "continue_final_message": True, "add_generation_prompt": False,
                "model": "qwen3.5-9b", "temperature": t, "seed": sd}
        pre = "<think>\nThe author of Comment1"
        j1 = post(base | {"messages": m + [{"role": "assistant", "content": pre}], "max_tokens": budget, "stop": ["</think>"]})
        th = (j1["choices"][0]["message"]["content"] or "").split("</think>")[0]
        j2 = post(base | {"messages": m + [{"role": "assistant", "content": pre + th.rstrip() + "\n</think>\n\n"}], "max_tokens": 40,
                          "response_format": {"type": "json_schema", "json_schema": {"name": "x", "strict": True, "schema": SCHEMA}}})
        txt = j2["choices"][0]["message"]["content"]
        try:
            st = json.loads(txt)["stance"]
        except Exception:
            st = None
        return st in LAB["stance"], {"stance": st, "thinking": th}, txt, j1["usage"]["completion_tokens"] + j2["usage"]["completion_tokens"]
    CALLS = {"A1": call_a1, "A2": call_a2, "A3": call_a3}
else:
    ROOT = Path("/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis"); sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
    from src.algorithms.llm.backends import VLLMBackend, load_config, validate, value_token_probs
    from src.algorithms.llm.schema import schema_for
    cfg = load_config("configs/llm/llm.yaml", "vllm"); cfg["prompt_version"] = "v2"
    be = VLLMBackend(cfg)
    if a.arm == "Q":
        sys.path.insert(0, str(HERE)); import paraphrase as pp

    def call_b(it, t, sd):
        req = be.request(it["b_parent"], it["b_body"]); req["temperature"] = t; req["seed"] = sd
        if a.arm == "Q":
            req["messages"][0]["content"] = pp.Q_B
        j = post(req); ch = j["choices"][0]; raw = ch["message"].get("content") or ""
        try:
            f = validate(json.loads(raw), schema_for("v2", root=False)); ok = True
        except Exception:
            f, ok = {}, False
        lp = (ch.get("logprobs") or {}).get("content") or []
        try:
            p = value_token_probs(lp)
        except Exception:
            p = None
        return ok, f | ({"p": p} if p else {}), raw, j["usage"]["completion_tokens"]
    CALLS = {"B": call_b}

errs = []; n_done = [0]; total_n = [0]; t0 = time.time()
slock = threading.Lock()


def one(call, it, rep):
    t, sd = ARM(rep); ts = time.time()
    ok, fields, raw, ntok = False, {}, None, 0
    for attempt in range(2):
        try:
            ok, fields, raw, ntok = CALLS[call](it, t, sd)
        except TooLong:
            ok, fields, raw, ntok = False, {"error": "too_long"}, "too_long", 0
            break
        if ok:
            break
    save((it["pid"], a.arm, rep, call, json.dumps(fields), raw, int(ok), ntok, time.time() - ts, t, sd, time.time()))
    with slock:
        n_done[0] += 1
        if not ok:
            errs.append(call)
    return ok, fields


def status(state, rep=None):
    if a.status:
        Path(a.status).write_text(json.dumps({"pipeline": a.pipeline, "arm": a.arm, "rep": rep, "state": state, "done_calls": n_done[0], "of": total_n[0],
                                              "invalid": len(errs), "elapsed_s": round(time.time() - t0), "updated": time.strftime("%F %T")}))


def have(rep):
    return {(p, c) for p, c, ok in db.execute("SELECT pid, call, ok FROM rows WHERE arm=? AND rep=?", (a.arm, rep)) if ok is not None}


def run(tasks, conc):
    with ThreadPoolExecutor(conc) as ex:
        futs = [ex.submit(one, *x) for x in tasks]
        res = [f.result() for f in futs]
    flush()
    return res


rc = 0
try:
    for rep in reps:
        conc = CONC.get(rep, 64)
        order = list(sample); random.Random(7919 * rep + ord(a.arm)).shuffle(order)
        done = have(rep)
        if a.pipeline == "A":
            t1 = [(c, it, rep) for it in order for c in ("A1", "A3") if (it["pid"], c) not in done]
            total_n[0] = len(t1); status("running A1/A3", rep)
            run(t1, conc)
            side = {p for p, f, ok in db.execute("SELECT pid, fields, ok FROM rows WHERE arm=? AND rep=? AND call='A1'", (a.arm, rep))
                    if ok and json.loads(f)["stance"] in ("democratic", "republican")}
            t2 = [("A2", it, rep) for it in order if it["pid"] in side and (it["pid"], "A2") not in done]
            total_n[0] += len(t2); status("running A2", rep)
            run(t2, conc)
        else:
            t1 = [("B", it, rep) for it in order if (it["pid"], "B") not in done]
            total_n[0] = len(t1); status("running B", rep)
            run(t1, conc)
        print(f"[{a.pipeline} {a.arm}] rep {rep} done, invalid so far {len(errs)}, {time.time() - t0:.0f}s", flush=True)
except Down as e:
    flush(); print(f"[{a.pipeline}] server down: {e}", flush=True); rc = 3
flush(); status("done" if rc == 0 else "server_down")
sys.exit(rc)
