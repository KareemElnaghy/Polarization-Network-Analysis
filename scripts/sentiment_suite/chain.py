"""Detached end-to-end chain (main .venv), so the job finishes even if the chat session ends.

    .venv/Scripts/python.exe -I scripts/sentiment_suite/launch.py chain.py

Steps (each resumable; a step whose output exists is skipped):
  0 wait for the final GT package (rules of wait_final.py; absolute limit 03:55 Cairo, never past 14:00)
  A run.py partA
  B0 tox_venv + pip (official PyPI only, the six named packages) + pip_freeze.txt + selftests (downloads) + downloads.md
  B1 scoring.py bench -> fraction
  B2 scoring.py score <frac> --deadline 15:45
  B3-6 run.py partB
  auto summary AUTO_SUMMARY.md
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import ROOT, OUT, TMP, D_ROOT, log, write_json  # noqa: E402

import datetime as dt
import hashlib
import json
import math
import os
import subprocess
import time

from launch import child_env  # noqa: E402

CAIRO = dt.timezone(dt.timedelta(hours=2))
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
BASE_PY = r"C:\Users\admin\AppData\Local\Programs\Python\Python312\python.exe"   # .venv/pyvenv.cfg 'executable'
VENV = D_ROOT / "tox_venv"
TOX_PY = VENV / "Scripts" / "python.exe"
HF = D_ROOT / "hf_cache"
SS = ROOT / "scripts" / "sentiment_suite"
PKGS = ["torch", "transformers", "detoxify", "sentencepiece", "numpy", "protobuf"]
WAIT_LIMIT = dt.datetime(2026, 11, 28, 3, 55, tzinfo=CAIRO)
SCORE_DEADLINE = "15:45"
ANALYSIS_RESERVE_H = 0.5
CK = TMP / "ck"


def now():
    return dt.datetime.now(CAIRO)


def note(msg):
    """One-line user notes (also in the log)."""
    log(f"NOTE: {msg}")
    with open(OUT / "NOTES_FOR_USER.md", "a", encoding="utf-8") as fh:
        fh.write(f"- {now():%H:%M} {msg}\n")


def run(cmd, env=None, timeout=None, logname=None):
    lf = open(D_ROOT / "logs" / (logname or "sentiment_suite.stdout.log"), "ab")
    p = subprocess.run(cmd, cwd=str(ROOT), env=env or child_env(), stdout=lf, stderr=lf, timeout=timeout,
                       creationflags=0x08000000 | 0x00004000)
    return p.returncode


def done(n):
    return (CK / f"chain_{n}.done").exists()


def mark(n, info=""):
    CK.mkdir(parents=True, exist_ok=True)
    (CK / f"chain_{n}.done").write_text(f"{now():%Y-%m-%d %H:%M:%S} {info}")


# ---------------------------------------------------------------- step 0
def step0():
    if done("0"):
        return json.loads((CK / "chain_0.json").read_text())
    import wait_final as W
    log("chain: Step 0 waiting for the final package")
    last = 0
    while True:
        files, fin, st = W.state()
        if os.path.exists(W.OVERRIDE):
            res = {"reason": "override START_SUITE_NOW", "state": st, "cap": None}
            break
        if files and fin:
            res = {"reason": "final package finished", "state": st, "cap": None}
            break
        if now() >= WAIT_LIMIT:
            res = {"reason": "wait limit reached (03:55 Cairo); final still running", "state": st, "cap": 1}
            break
        if time.time() - last >= 600:
            log(f"waiting for final package: files={'yes' if files else 'no'}; status: {st}")
            last = time.time()
        time.sleep(120)
    res["ended"] = now().isoformat()
    (CK).mkdir(parents=True, exist_ok=True)
    (CK / "chain_0.json").write_text(json.dumps(res))
    mark("0", res["reason"])
    note(f"Step 0 over ({res['reason']}; final status: {res['state']}); starting work"
         + (" with 1 worker" if res["cap"] else ""))
    return res


# ---------------------------------------------------------------- B0
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def b0():
    if done("B0"):
        return True
    env = child_env()
    env.pop("HF_HUB_OFFLINE", None)
    env.pop("TRANSFORMERS_OFFLINE", None)
    if not TOX_PY.exists():
        log("B0: creating venv D:\\SNA_gt\\tox_venv")
        if run([BASE_PY, "-m", "venv", str(VENV)], env=env, logname="sentiment_suite.pip.log") != 0:
            note("B0: venv creation failed; Part B blocked")
            return False
    if not (OUT / "pip_freeze.txt").exists():
        log(f"B0: pip install {PKGS} from https://pypi.org/simple only")
        cmd = [str(TOX_PY), "-I", "-m", "pip", "install", "--no-input", "--disable-pip-version-check",
               "--index-url", "https://pypi.org/simple", "--only-binary", ":all:"] + PKGS
        rc = run(cmd, env=env, timeout=3600, logname="sentiment_suite.pip.log")
        txt = (D_ROOT / "logs" / "sentiment_suite.pip.log").read_text(encoding="utf-8", errors="replace")
        import re
        hosts = set(re.findall(r"https?://([^/\s]+)/", txt))
        bad = hosts - {"pypi.org", "files.pythonhosted.org"}
        if bad:
            note(f"B0: pip contacted unexpected hosts {sorted(bad)}; stopping Part B")
            return False
        if rc != 0:
            note(f"B0: pip install failed (rc {rc}); see D:\\SNA_gt\\logs\\sentiment_suite.pip.log; Part B blocked")
            return False
        fr = subprocess.run([str(TOX_PY), "-I", "-m", "pip", "freeze"], capture_output=True, text=True, env=env,
                            creationflags=0x08000000).stdout
        (OUT / "pip_freeze.txt").write_text(fr, encoding="utf-8")
        log("B0: pip_freeze.txt written")
    # selftests = downloads (twice at most per model)
    st = {}
    for model in ("toxicity", "roberta"):
        for attempt in (1, 2):
            p = subprocess.run([str(TOX_PY), "-I", str(SS / "tox_worker.py"), model, "selftest"], capture_output=True,
                               text=True, env=env, timeout=1800, creationflags=0x08000000 | 0x00004000)
            with open(D_ROOT / "logs" / f"sentiment_suite.selftest_{model}.log", "a", encoding="utf-8") as fh:
                fh.write(p.stdout + "\n" + p.stderr + "\n")
            if p.returncode == 0:
                st[model] = json.loads(p.stdout.strip().splitlines()[-1])
                log(f"B0: selftest {model} ok: {st[model]}")
                break
            log(f"B0: selftest/download {model} attempt {attempt} failed (rc {p.returncode})")
        else:
            st[model] = {"failed": True}
            note(f"B0: download of {model} failed twice; continuing with the other model")
    write_json(st, OUT / "selftest.json")
    downloads_md(st)
    mark("B0")
    return True


def downloads_md(st):
    L = ["# Downloads (Part B)", "",
         "Everything was fetched by the libraries themselves into D:\\SNA_gt\\hf_cache\\ (HF_HOME; TORCH_HOME = hf_cache\\torch).",
         "Hugging Face stores large (LFS) files under blobs/<sha256>, so for those files the published hash is the blob name and is compared below. Small git files are named by their git sha1 and cannot be compared that way.",
         "The Detoxify checkpoint name carries the first 8 hex characters of its published sha256 (torch.hub convention); that prefix is compared too.", "",
         "| file | bytes | sha256 | published hash check |", "|---|---|---|---|"]
    tot = 0
    for f in sorted(HF.rglob("*")):
        if not f.is_file() or f.is_symlink():
            continue
        if any(part in (".locks",) for part in f.parts):
            continue
        h = sha256(f)
        sz = f.stat().st_size
        tot += sz
        chk = ""
        if f.parent.name == "blobs":
            chk = ("match (blob name)" if f.name == h else ("git sha1 name (small file)" if len(f.name) == 40 else "MISMATCH"))
        elif f.suffix == ".ckpt" and "-" in f.stem:
            pre = f.stem.rsplit("-", 1)[-1]
            chk = "match (name prefix)" if h.startswith(pre) else f"prefix {pre} does not match"
        L.append(f"| {f.relative_to(HF)} | {sz:,} | {h} | {chk} |")
    L += ["", f"Total downloaded model files: {tot / 1e9:.2f} GB.", "",
          f"Selftests (one tiny forward pass each, CPU): ```{json.dumps(st)}```"]
    (OUT / "downloads.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    log(f"B0: downloads.md written ({tot / 1e9:.2f} GB)")


# ---------------------------------------------------------------- B1 / B2
def b1():
    if not (OUT / "benchmark.json").exists():
        rc = run([PY, "-I", str(SS / "scoring.py"), "bench"])
        if rc != 0:
            note("B1: benchmark failed; see logs")
            return None
    bm = json.loads((OUT / "benchmark.json").read_text())
    dl = now().replace(hour=int(SCORE_DEADLINE[:2]), minute=int(SCORE_DEADLINE[3:]), second=0, microsecond=0)
    avail_h = (dl - now()).total_seconds() / 3600
    need = sum(617567 / bm[m]["replies_per_s_2_workers"] / 3600 for m in ("toxicity", "roberta") if m in bm)
    margin = 1.35   # load-guard holds, chunk-boundary pauses
    frac = 100
    while frac > 10 and frac / 100 * need * margin > avail_h:
        frac -= 10
    if frac / 100 * need * margin > avail_h:
        frac = 10
    info = {"available_h_until_deadline": avail_h, "hours_both_models_all_replies": need, "margin": margin,
            "fraction_pct": frac, "deadline": SCORE_DEADLINE}
    write_json(info, OUT / "benchmark_plan.json")
    L = ["# Benchmark (B1)", "", f"Run {now():%Y-%m-%d %H:%M} Cairo. 2,000 randomly drawn replies (seed 20161108), split over 2 workers x 1,000, "
         "each worker 2 torch threads, BELOW_NORMAL, CPU only, batches formed by token length (<= 8,192 padded tokens, <= 64 replies), "
         "truncation to the first 512 tokens. Each worker stops after 75 s of scoring and the rate is taken from what it did.", "",
         "| model | scored | ms per reply per worker | replies/s with 2 workers | hours for all 617,567 | share > 512 tokens | median tokens |",
         "|---|---|---|---|---|---|---|"]
    for m, r in bm.items():
        L.append(f"| {m} | {r['n_scored']} | {r['ms_per_reply_per_worker']:.1f} | {r['replies_per_s_2_workers']:.1f} | "
                 f"{r['hours_all_617567_at_2_workers']:.2f} | {r['share_truncated_512']:.4f} | {r['median_tokens']:.0f} |")
    L += ["", f"Time left until the scoring deadline ({SCORE_DEADLINE} Cairo, which leaves time for the analysis before the 17:00 hard stop): "
          f"{avail_h:.2f} h. Both models on all replies: {need:.2f} h; with a {margin}x margin for load-guard pauses: {need * margin:.2f} h.",
          f"**Decision: score {frac}% of replies** ({'all replies' if frac == 100 else f'deterministic hash subsample: hash deciles 0..{frac // 10 - 1}, the same fraction in every week; all 53 weeks covered'})."]
    (OUT / "benchmark.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    for m, r in bm.items():
        note(f"benchmark {m}: {r['replies_per_s_2_workers']:.1f} replies/s; plan {frac}% of replies")
    return frac


def b2(frac, cap):
    if all((OUT / "scores" / m / "COMPLETE").exists() for m in ("toxicity", "roberta")):
        return
    cmd = [PY, "-I", str(SS / "scoring.py"), "score", str(frac), "--deadline", SCORE_DEADLINE]
    if cap:
        cmd += ["--workers-cap", str(cap)]
    rc = run(cmd)
    for m in ("toxicity", "roberta"):
        c = OUT / "scores" / m / "COMPLETE"
        note(f"scoring {m}: {'finished' if c.exists() else 'NOT complete'} (rc {rc})")


# ---------------------------------------------------------------- auto summary
def auto_summary():
    import pandas as pd
    L = ["# AUTO_SUMMARY (machine-written by chain.py; REPORT.md is the human-readable report)", ""]
    try:
        rel = pd.read_csv(OUT / "relationships.csv")
        key = ["GT2 vote (gap excess)", "GT2 dictionary (abs gap excess)", "GT2 dictionary (signed gap excess)",
               "GT2 controversy (abs gap excess)", "GT1 (variant b) excess"]
        t = rel[rel["reference"].isin(key)].pivot_table(index="series", columns="reference", values="spearman")
        L += ["## Spearman with ground-truth series (51 full weeks)", "", t.round(3).to_string(), ""]
        et = pd.read_csv(OUT / "event_tests.csv")
        e = et[et["variant"] == "all"].pivot_table(index="series", columns="test", values="p_main")
        L += ["## Event tests, tier-1 weeks, p values (all weeks)", "", e.round(3).to_string(), ""]
        rb = pd.read_csv(OUT / "reliability.csv")
        r = rb[rb["smoothing_weeks"] == 1].pivot_table(index="series", columns="kind", values="sb_spearman")
        L += ["## Split-half reliability (Spearman-Brown, unsmoothed)", "", r.round(3).to_string(), ""]
    except Exception as ex:
        L.append(f"(summary incomplete: {ex!r})")
    (OUT / "AUTO_SUMMARY.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    log(f"chain.py started pid {os.getpid()}")
    write_json({"state": "chain running", "pid": os.getpid(), "started": time.strftime("%Y-%m-%d %H:%M:%S")},
               ROOT / "runs" / "sentiment_suite" / "chain.json")
    r0 = step0()
    cap = r0.get("cap")
    if not done("A"):
        rc = run([PY, "-I", str(SS / "run.py"), "partA"] + (["--workers-cap", str(cap)] if cap else []))
        if rc != 0:
            note(f"Part A failed (rc {rc}); see D:\\SNA_gt\\logs\\sentiment_suite.log")
        else:
            mark("A")
            note("Part A finished (weekly_levels_vader.csv, weekly_gap_vader.csv, relationships/event_tests/reliability, PNGs)")
    if b0():
        frac = b1()
        if frac:
            b2(frac, cap)
    if (OUT / "scores" / "toxicity" / "COMPLETE").exists() or (OUT / "scores" / "roberta" / "COMPLETE").exists():
        rc = run([PY, "-I", str(SS / "run.py"), "partB"] + (["--workers-cap", str(cap)] if cap else []))
        note(f"Part B analysis {'finished' if rc == 0 else f'failed (rc {rc})'}")
    auto_summary()
    write_json({"state": "chain finished", "finished": time.strftime("%Y-%m-%d %H:%M:%S")},
               ROOT / "runs" / "sentiment_suite" / "chain.json")
    log("chain.py finished")


if __name__ == "__main__":
    main()
