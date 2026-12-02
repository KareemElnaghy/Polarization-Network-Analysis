"""Incremental 5% vs 20% / full-data updater (user request 2026-11-29: "every time an additional percentage for any of the weeks is ready, add
that"). One detached below-normal process on Windows; a cheap check every 10 min; heartbeat watch/incwatch_status.json; log watch/incwatch.log.
  A 20%: new A 20% week markers on the 4080 -> bash compare20.sh (fresh backup-API A snapshot + rq124.eval20, mirrors, NOTES_FOR_USER.md)
  B full: a full-data week passes the next 10% of its pairs (status_B_full.json) -> backup-API snapshot of pipelineB_v2_full.sqlite (source
          read-only) -> label export -> rq124.density_b on the 4080 (checkpoint; + the subsample curve once the week is complete)
          -> rq124.eval20 --notes-only -> mirror -> NOTES_FOR_USER.md
  split20: results/split20/split20_reliability.csv changed -> notes refresh
Stop: create watch/STOP_INC. Deadline 2026-12-05."""
import contextlib, datetime as dt, hashlib, json, os, sqlite3, subprocess, sys, time
from pathlib import Path

import pandas as pd

W = Path(r"D:\analysis_v3\rq124_5pct")
REPO = Path(r"C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis")
ST = W / "watch/incwatch_status.json"
LOG = W / "watch/incwatch.log"
STOP = W / "watch/STOP_INC"
DEADLINE = dt.datetime(2026, 12, 14)
BSTORE = REPO / "data/llm_v3/pipelineB_v2_full.sqlite"
BSTATUS = REPO / "results/labelling_v3/status_B_full.json"
SIZES = pd.read_csv(W / "b20/tier1_full_sizes.csv", dtype={"week": str}).set_index("week").uniq.to_dict()
BASH = r"C:\Program Files\Git\bin\bash.exe"
R4 = "~/analysis_v3/rq124_5pct"
ENV = "source ~/analysis_v3/rq124_5pct/env.sh; cd ~/analysis_v3/repo; "


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%F %T')} {m}\n")


def state():
    return json.loads(ST.read_text()) if ST.exists() else {"a_marks": 6, "b_ckpt": {}, "split_mtime": "", "events": []}


def save(s):
    s["heartbeat"], s["pid"] = time.strftime("%F %T"), os.getpid()
    ST.write_text(json.dumps(s, indent=1))


def run(cmd, timeout=6 * 3600):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=0x4000)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def ssh(c, timeout=6 * 3600):
    return run(["ssh", "-o", "BatchMode=yes", "sna-ubuntu", c], timeout)


def gt12():
    h = hashlib.sha256(open(r"D:\SNA_gt\final\ground_truth_final_weekly.csv", "rb").read()).hexdigest()
    return h[:12]


def mirror_and_notes():
    run(["scp", "-q", "-r", "-o", "BatchMode=yes", "sna-ubuntu:analysis_v3/rq124_5pct/results/compare_5v20", "sna-ubuntu:analysis_v3/rq124_5pct/results/bfull",
         "sna-ubuntu:analysis_v3/rq124_5pct/results/split20", "sna-ubuntu:analysis_v3/rq124_5pct/results/all20_e298552ea126", "sna-ubuntu:analysis_v3/rq124_5pct/results/pipeline_c_e298552ea126", "sna-ubuntu:analysis_v3/rq124_5pct/LOG.md", str(W / "results") + "\\"])
    sys.path.insert(0, str(W / "watch"))
    import gtwatch
    gtwatch.notes(gtwatch.state())


def notes_only():
    rc, out = ssh(ENV + f"nice -n 19 $PY -m rq124.density_b --render; nice -n 19 $PY -m rq124.eval20 --notes-only --gt-dir {R4}/inputs/gt_final/{gt12()} "
                  f"--a5-sha x --a20-snap x > {R4}/logs/notes_only.log 2>&1; echo rc=$?")
    mirror_and_notes()
    return out.strip()


def b_export():
    snap = W / "snap/pipelineB_v2_full_latest.sqlite"
    tmp = snap.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    wsl = lambda q: "/mnt/" + q.drive[0].lower() + q.as_posix()[2:]
    rc, o = run(["wsl", "-d", "Ubuntu-24.04", "-e", "/home/ubuntu/pna-env/bin/python", wsl(W / "watch/wsl_backup.py"), wsl(BSTORE), wsl(tmp)])
    if rc != 0:
        raise RuntimeError(f"B store backup failed: {o.strip()[-300:]}")
    os.replace(tmp, snap)
    # incremental: only rows after the last exported rowid, read in chunks; the old export is extended (memory-light)
    stf = W / "bfull/export_state.json"
    prev = sorted((W / "bfull").glob("b_full_labels_*.parquet"))
    last = json.loads(stf.read_text())["rowid"] if (stf.exists() and prev) else 0
    old_df = pd.read_parquet(prev[-1]) if (last and prev) else None
    parts, maxid = [], last
    with contextlib.closing(sqlite3.connect(f"file:{snap}?mode=ro&immutable=1", uri=True)) as db:
        q = ("SELECT rowid AS rid, pair_hash, fields, p_agree, p_neutral, p_disagree FROM extractions WHERE rowid > ? AND model='qwen3.5-9b@vllm' "
             "AND quant='bf16' AND prompt_version='v2' AND temperature=0.0 AND seed=0 ORDER BY rowid")
        for ch in pd.read_sql(q, db, params=(last,), chunksize=300000):
            maxid = max(maxid, int(ch.rid.max()))
            ch["f_agreement"] = ch.pop("fields").map(lambda s: json.loads(s).get("agreement"))
            parts.append(ch.drop(columns="rid"))
    df = pd.concat(([old_df] if old_df is not None else []) + parts, ignore_index=True)
    df = df.drop_duplicates("pair_hash", keep="last")
    stf.write_text(json.dumps({"rowid": maxid}))
    ts = time.strftime("%Y%m%d_%H%M%S")
    out = W / f"bfull/b_full_labels_{ts}.parquet"
    df.to_parquet(out, index=False)
    for old in (W / "bfull").glob("b_full_labels_*.parquet"):
        if old != out:
            old.unlink()
    rc, o = run(["scp", "-q", "-o", "BatchMode=yes", str(out), f"sna-ubuntu:analysis_v3/rq124_5pct/inputs/bfull/{out.name}"])
    ssh(f"cd {R4}/inputs/bfull && ls b_full_labels_*.parquet | grep -v {out.name} | xargs -r rm -f")
    return out.name, len(df)


SHIPPED = set()


def week_size(w):
    """Unique pairs of a week; builds its full-reply table and ships it to the 4080 the first time (a known size is not enough)."""
    f = W / f"bfull/full_replies_{w}.parquet"
    if w not in SHIPPED:
        if not f.exists():
            rc, o = run([str(REPO / ".venv/Scripts/python.exe"), str(W / "bfull/prep_full.py"), w])
            if rc != 0:
                raise RuntimeError(f"prep_full {w} failed: {o.strip()[-300:]}")
        rc, o = ssh(f"test -f {R4}/inputs/bfull/{f.name}", 120)
        if rc != 0:
            rc, o = run(["scp", "-q", "-o", "BatchMode=yes", str(f), f"sna-ubuntu:analysis_v3/rq124_5pct/inputs/bfull/{f.name}"])
            if rc != 0:
                raise RuntimeError(f"scp {f.name} failed: {o.strip()[-300:]}")
        SHIPPED.add(w)
    if w not in SIZES:
        SIZES[w] = pd.read_parquet(f, columns=["h"]).h.nunique()
    return SIZES[w]


def main():
    s = state()
    s["events"].append(f"{time.strftime('%F %T')} started"); save(s); log("started")
    while True:
        if STOP.exists():
            log("STOP_INC: exit"); s["events"].append(f"{time.strftime('%F %T')} stopped"); save(s); return
        if dt.datetime.now() > DEADLINE:
            log("deadline: exit"); save(s); return
        try:
            # ---- A 20% weeks
            rc, out = ssh("ls ~/labelling_v3/markers | grep -c __A_full__20pct", 120)
            n = int(out.strip().splitlines()[-1]) if rc == 0 else s["a_marks"]
            if n > s["a_marks"]:
                log(f"A 20% markers {s['a_marks']} -> {n}: compare20.sh")
                rc, o = run([BASH, str(W / "compare20.sh")])
                log(f"compare20.sh rc={rc}: {o.strip().splitlines()[-1] if o.strip() else ''}")
                if rc == 0:
                    s["a_marks"] = n
                s["events"].append(f"{time.strftime('%F %T')} A 20% weeks {n}: compare20 rc={rc}")
            # ---- B full-data weeks
            if BSTATUS.exists() and not (REPO / "results/labelling_v3/STOP_B_full").exists():  # B stopped: skip the memory-heavy export
                b = json.loads(BSTATUS.read_text())
                due = []
                done_weeks = {f.name.split("__")[0]: 0 for f in (REPO / "results/labelling_v3/markers").glob("*__B__full.json")}
                for w, left in (done_weeks | (b.get("left_by_week") or {})).items():
                    frac = 1 - left / week_size(w)
                    step = 100 if left == 0 else max([s_ for s_ in (30, 40, 50, 60, 70, 75, 80, 90) if frac * 100 >= s_], default=0)
                    if step > s["b_ckpt"].get(w, 0) and step >= 30:
                        due.append((w, step))
                if due and ssh('pgrep -f "[r]q124.density_b" >/dev/null', 120)[0] == 0:
                    log("density job still running on the 4080 (dropped connection?): waiting")
                    due = []
                if due:
                    name, nrows = b_export()
                    log(f"B full export {name} ({nrows} rows) for {due}")
                    for w, step in due:
                        curve = "--curve" if step == 100 else ""
                        rc, o = ssh(ENV + f"nice -n 19 $PY -m rq124.density_b --week {w} --labels {R4}/inputs/b20_labels_union_e46dca3b3130.parquet,"
                                    f"{R4}/inputs/bfull/{name} {curve} --workers 3 > {R4}/logs/density_{w}_{step}.log 2>&1; echo rc=$?")
                        log(f"density {w} {step}%: {o.strip()}")
                        if o.strip().endswith("rc=0"):
                            s["b_ckpt"][w] = step
                            s["events"].append(f"{time.strftime('%F %T')} B full {w}: {step}% scored")
                            ssh(f"echo \"- $(date '+%F %T') B full-data {w}: {step}% of pairs labelled; density checkpoint scored ({name})\" >> {R4}/LOG.md")
                    log(f"notes: {notes_only()}")
            # ---- split20 reliability updates
            rc, out = ssh(f"stat -c %Y {R4}/results/split20/split20_reliability.csv 2>/dev/null || echo none", 120)
            m = out.strip()
            if m and m != "none" and m != s.get("split_mtime"):
                s["split_mtime"] = m
                log(f"split20 updated: notes {notes_only()}")
                s["events"].append(f"{time.strftime('%F %T')} split20 reliability updated")
        except Exception as ex:
            log(f"error: {ex!r}")
        s["events"] = s["events"][-200:]
        save(s)
        time.sleep(600)


if __name__ == "__main__":
    main()
