"""Run the four labelling calls (A1, A2, A3, B) on the frozen eval set against one vLLM OpenAI-compatible server. Prompts are read verbatim from
results/llm/prompt_drafts/PROMPTS_IN_USE.md (A1, A2, A3) and src/algorithms/llm/schema.py (B: PROMPTS['v2'], SCHEMA, user_message); temperature 0, seed 0.
usage: .venv/Scripts/python.exe -I scripts/quant_check/run_calls.py --url http://127.0.0.1:8000 --out results/quant_check/ref_fp16_3090.jsonl --tag fp16 [--repeat 300] [--conc 8]
Writes one JSON line per item and run ('run' = main | repeat), plus speed rows (calls/s per call type) to <out>.speed.json, and polls GPU memory."""
import os
for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "2"
import argparse, ctypes, json, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

try:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)  # below normal
except Exception:
    pass
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.algorithms.llm.schema import PROMPTS, SCHEMA, user_message  # noqa: E402  (read-only use)

ap = argparse.ArgumentParser()
ap.add_argument("--url", required=True); ap.add_argument("--out", required=True); ap.add_argument("--tag", required=True)
ap.add_argument("--repeat", type=int, default=0); ap.add_argument("--conc", type=int, default=8); ap.add_argument("--model", default="qwen3.5-9b")
ap.add_argument("--limit", type=int, default=0, help="speed check only: first N random items per call type")
a = ap.parse_args()

md = (ROOT / "results/llm/prompt_drafts/PROMPTS_IN_USE.md").read_text(encoding="utf-8")


def fence(section):
    body = md.split(f"## {section}", 1)[1]
    return body.split("```", 2)[1].strip("\n")


P_A1, P_A2, P_A3 = fence("A1: stance + affect"), fence("A2: stance second look"), fence("A3: agreement")
P_B = PROMPTS["v2"]
assert P_B.strip() == fence("B: Guo v2").strip(), "B prompt in PROMPTS_IN_USE.md differs from schema.PROMPTS['v2']"
Q = '"'
BACK = {"democratic": "democratic", "republican": "republican", "dont_know": "none"}
STANCE_SCHEMA = {"type": "object", "properties": {"stance": {"type": "string", "enum": ["democratic", "republican", "dont_know"]}},
                 "required": ["stance"], "additionalProperties": False}
YN = "(yes|no|dont_know)"
um = lambda c1, c2: f"Comment1: {c1[:1200]}\nComment2: {c2[:1200] or Q * 2}"
S = requests.Session()


def post(req):
    r = S.post(f"{a.url}/v1/chat/completions", json=req | {"model": a.model, "temperature": 0, "seed": 0}, timeout=900)
    r.raise_for_status()
    return r.json()


def kv(txt):
    return dict(x.split("=", 1) for x in (txt or "").split() if "=" in x)


def call_A1(it):
    j = post({"messages": [{"role": "system", "content": P_A1}, {"role": "user", "content": um(it["comment1"], it["comment2"])}], "max_tokens": 30,
              "chat_template_kwargs": {"enable_thinking": False}, "structured_outputs": {"regex": f"stance=(democratic|republican|dont_know) affect={YN}"}})
    txt = j["choices"][0]["message"]["content"]; d = kv(txt)
    return {"raw": txt, "stance": BACK.get(d.get("stance")), "affect": d.get("affect"), "tokens": j["usage"]["completion_tokens"]}


def call_A2(it, budget=256):
    m = [{"role": "system", "content": P_A2}, {"role": "user", "content": um(it["comment1"], it["comment2"])}]
    base = {"chat_template_kwargs": {"enable_thinking": True}, "continue_final_message": True, "add_generation_prompt": False}
    pre = "<think>\nThe author of Comment1"
    j1 = post(base | {"messages": m + [{"role": "assistant", "content": pre}], "max_tokens": budget, "stop": ["</think>"]})
    th = (j1["choices"][0]["message"]["content"] or "").split("</think>")[0]
    j2 = post(base | {"messages": m + [{"role": "assistant", "content": pre + th.rstrip() + "\n</think>\n\n"}], "max_tokens": 40,
                      "response_format": {"type": "json_schema", "json_schema": {"name": "x", "strict": True, "schema": STANCE_SCHEMA}}})
    txt = j2["choices"][0]["message"]["content"]
    try:
        st = BACK.get(json.loads(txt)["stance"])
    except Exception:
        st = None
    return {"raw": txt, "stance": st, "thinking_tokens": j1["usage"]["completion_tokens"], "tokens": j1["usage"]["completion_tokens"] + j2["usage"]["completion_tokens"]}


def call_A3(it):
    j = post({"messages": [{"role": "system", "content": P_A3}, {"role": "user", "content": f"Comment1: {it['comment1'][:1200]}\nComment2: {it['comment2'][:1200]}"}],
              "max_tokens": 10, "chat_template_kwargs": {"enable_thinking": False}, "structured_outputs": {"regex": f"agreement={YN}"}})
    txt = j["choices"][0]["message"]["content"]
    return {"raw": txt, "agreement": kv(txt).get("agreement"), "tokens": j["usage"]["completion_tokens"]}


def call_B(it):
    j = post({"messages": [{"role": "system", "content": P_B}, {"role": "user", "content": user_message(it["comment2"], it["comment1"], {"parent": 1200, "body": 1200})}],
              "max_tokens": 60, "logprobs": True, "top_logprobs": 10, "chat_template_kwargs": {"enable_thinking": False},
              "response_format": {"type": "json_schema", "json_schema": {"name": "extraction", "strict": True, "schema": SCHEMA}}})
    txt = j["choices"][0]["message"]["content"]
    try:
        d = json.loads(txt)
    except Exception:
        d = {}
    return {"raw": txt, **{k: d.get(k) for k in ("agreement", "emotional_charge", "hostility", "personal_attack")}, "tokens": j["usage"]["completion_tokens"]}


CALLS = {"A1": call_A1, "A2": call_A2, "A3": call_A3, "B": call_B}
peak = {"mib": 0}
stop = threading.Event()


def poll_gpu():
    while not stop.is_set():
        try:
            v = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10).stdout.split()[0])
            peak["mib"] = max(peak["mib"], v)
        except Exception:
            pass
        stop.wait(5)


items = [json.loads(l) for l in open(ROOT / "results/quant_check/eval_set.jsonl", encoding="utf-8")]
threading.Thread(target=poll_gpu, daemon=True).start()
out = open(ROOT / a.out, "w", encoding="utf-8")
speed = []


def one(it, run):
    try:
        res = CALLS[it["call"]](it); err = None
    except Exception as ex:
        res, err = {}, repr(ex)[:300]
    return {"id": it["id"], "call": it["call"], "set": it["set"], "run": run, "tag": a.tag, "error": err, **res}


for run, limit in (("main", None), ("repeat", a.repeat)):
    if run == "repeat" and not limit:
        continue
    for call in ("A1", "A2", "A3", "B"):
        todo = [it for it in items if it["call"] == call]
        if a.limit:
            todo = [it for it in todo if it["set"] == "random"][:a.limit]
        if run == "repeat":
            todo = [it for it in todo if it["set"] == "random"][:limit]
        t0 = time.time()
        with ThreadPoolExecutor(a.conc) as ex:
            res = list(ex.map(lambda it: one(it, run), todo))
        el = time.time() - t0
        for r in res:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
        out.flush()
        nerr = sum(r["error"] is not None for r in res)
        speed.append({"tag": a.tag, "run": run, "call": call, "n": len(todo), "seconds": round(el, 1), "calls_per_s": round(len(todo) / el, 2),
                      "concurrency": a.conc, "errors": nerr})
        print(f"[{a.tag}] {run} {call}: {len(todo)} items in {el:.0f}s = {len(todo) / el:.2f} calls/s, errors {nerr}", flush=True)
stop.set()
out.close()
json.dump({"speed": speed, "peak_gpu_mib": peak["mib"], "url": a.url, "concurrency": a.conc}, open(ROOT / (a.out + ".speed.json"), "w"), indent=1)
print(f"[{a.tag}] peak GPU memory {peak['mib']} MiB")
