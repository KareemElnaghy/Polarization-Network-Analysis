"""Step 0: wait for the final ground-truth package (cheap file checks only)."""
import json, os, sys, time, datetime as dt

REPO = r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis"
FINAL = r"D:\SNA_gt\final"
STATUS = os.path.join(REPO, "runs", "final", "status.json")
OVERRIDE = r"D:\SNA_gt\START_SUITE_NOW"
LOG = r"D:\SNA_gt\logs\sentiment_suite.log"
OUT = os.path.join(REPO, "runs", "sentiment_suite", "wait_result.json")
CAIRO = dt.timezone(dt.timedelta(hours=2))

FIN_WORDS = ("ok", "done", "finished", "complete", "completed", "failed", "fail",
             "blocked", "error", "success")


def log(msg):
    ts = dt.datetime.now(CAIRO).strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{ts} {msg}\n")


def state():
    files = all(os.path.exists(os.path.join(FINAL, n)) for n in ("validation_report.md", "GROUND_TRUTHS.md"))
    st, fin = "absent", False
    if os.path.exists(STATUS):
        try:
            d = json.load(open(STATUS, encoding="utf-8"))
            parts = []
            for k in ("state", "status", "result", "phase", "current", "finished", "done"):
                if k in d:
                    v = d[k]
                    parts.append(f"{k}={v!r}")
                    if k in ("finished", "done") and v is True:
                        fin = True
                    if isinstance(v, str) and v.strip().lower() in FIN_WORDS:
                        fin = True
            st = ", ".join(parts) or "no state key"
        except Exception as e:  # being written
            st = f"unreadable ({e.__class__.__name__})"
    return files, fin, st


def main():
    start = time.time()
    now_c = dt.datetime.now(CAIRO)
    limit_14 = now_c.replace(hour=14, minute=0, second=0, microsecond=0)
    deadline = min(start + 180 * 60, limit_14.timestamp())
    log(f"Step 0: waiting for final package; deadline {dt.datetime.fromtimestamp(deadline, CAIRO):%H:%M} Cairo")
    last_log = 0
    while True:
        files, fin, st = state()
        if os.path.exists(OVERRIDE):
            res = {"reason": "override START_SUITE_NOW", "state": st, "workers_cap": None}
            break
        if files and fin:
            res = {"reason": "final package finished", "state": st, "workers_cap": None}
            break
        if time.time() >= deadline:
            res = {"reason": "wait limit reached, final still running", "state": st, "workers_cap": 1}
            break
        if time.time() - last_log >= 600:
            log(f"waiting for final package: files={'yes' if files else 'no'}; status: {st}")
            last_log = time.time()
        time.sleep(120)
    res["ended"] = dt.datetime.now(CAIRO).isoformat()
    res["waited_min"] = round((time.time() - start) / 60, 1)
    log(f"Step 0 done: {res}")
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
