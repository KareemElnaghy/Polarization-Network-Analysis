"""Step 0 for ground truth #2 v3: read-only look at every input (run with -I from the repo root).

Only writes: data/external/simchon_osf/ (new folder; OSF candidate dictionary files, treated as untrusted data).
"""
import bz2
import datetime as dt
import json
import os
import re
import shutil
import sys
import time
import urllib.request
from pathlib import Path

import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path.cwd()
E = ROOT / "data/processed/edges_clean"
S = ROOT / "data/processed/edges_sampled"
RAW = ROOT / "data/raw"
LAB = ROOT / "data/processed/labels"
VENUE_GUESS = {"politics", "politicaldiscussion", "neutralpolitics"}


def h(t):
    print(f"\n===== {t}", flush=True)


h("edges schema")
weeks = sorted(p.name[5:] for p in E.glob("week=*"))
print(len(weeks), weeks[0], weeks[-1])
pf = pq.ParquetFile(E / f"week={weeks[1]}/part.parquet")
print(pf.schema_arrow)

h("venue subreddit names as stored, per-week counts (all 53 weeks)")
t0 = time.time()
names_seen = {}
counts = {}
for w in weeks:
    col = pq.read_table(E / f"week={w}/part.parquet", columns=["subreddit"]).column(0)
    vc = pc.value_counts(col).to_pylist()
    row = {}
    for d in vc:
        nm = d["values"]
        if nm is not None and nm.lower() in VENUE_GUESS:
            names_seen[nm] = names_seen.get(nm, 0) + d["counts"]
            row[nm] = d["counts"]
    counts[w] = row
print("names seen:", names_seen, f"({time.time() - t0:.0f}s)")
for w in weeks:
    print(w, counts[w])

h("edge sample rows, body_clean vs body, week_start vs created_utc")
t = pq.read_table(E / f"week=2016-10-03/part.parquet",
                  columns=["comment_id", "parent_comment_id", "source", "target", "subreddit", "body", "body_clean",
                           "created_utc", "week_start"]).to_pandas()
v = t[t["subreddit"] == "politics"]
print("politics rows", len(v), "body_clean null", int(v["body_clean"].isna().sum()), "body null", int(v["body"].isna().sum()),
      "body_clean != body", int((v["body_clean"] != v["body"]).sum()))
diff = v[v["body_clean"] != v["body"]].head(4)
for _, r in diff.iterrows():
    print("  BODY      :", repr(r["body"][:200]))
    print("  BODY_CLEAN:", repr(str(r["body_clean"])[:200]))
print("contraction fragments in body_clean (\" n't\"):", int(v["body_clean"].fillna("").str.contains(" n't", regex=False).sum()))
print("ids:", v["comment_id"].head(3).tolist(), v["parent_comment_id"].head(3).tolist())
print("source deleted:", int((v["source"] == "[deleted]").sum()), "target deleted:", int((v["target"] == "[deleted]").sum()))
print("week_start values:", v["week_start"].unique()[:3], "created range", v["created_utc"].min(), v["created_utc"].max())
del t, v

h("samples subset check")
for rate in ("rate=0.05", "rate=0.2", "rate=0.01"):
    sw = sorted(p.name for p in (S / rate).glob("week=*"))
    print(rate, len(sw), sw[0] if sw else None, sw[-1] if sw else None, "files:", [p.name for p in (S / rate / sw[0]).iterdir()] if sw else None)
for rate in ("rate=0.05", "rate=0.2"):
    for w in ("2016-03-07", "2016-11-07"):
        f = next((S / rate / f"week={w}").glob("*.parquet"))
        sids = set(pq.read_table(f, columns=["comment_id"]).column(0).to_pylist())
        full = set(pq.read_table(E / f"week={w}/part.parquet", columns=["comment_id"]).column(0).to_pylist())
        print(rate, w, "sample", len(sids), "full", len(full), "subset:", sids <= full, "missing", len(sids - full),
              "columns same:", pq.ParquetFile(f).schema_arrow.names == pf.schema_arrow.names)
print("sampled_threads.parquet:", pq.ParquetFile(S / "sampled_threads.parquet").schema_arrow)

h("raw: first line, id format, id match vs edges, week alignment")
print([p.name for p in sorted(RAW.glob("comments_2015-1*.bz2"))], [p.name for p in sorted(RAW.glob("comments_2016-*.bz2"))][:2])
t0 = time.time()
raw = {}
n = 0
with bz2.open(RAW / "comments_2016-01.bz2", "rb") as fh:
    for i, line in enumerate(fh):
        if i == 0:
            print("first line bytes:", line[:400])
        n += 1
        if b'"politics"' in line or b'"PoliticalDiscussion"' in line:
            d = json.loads(line)
            if d["subreddit"] in ("politics", "PoliticalDiscussion"):
                raw[d["id"]] = (int(d["created_utc"]), d["score"], d["controversiality"], d["author"])
        if n >= 1_500_000:
            break
print(f"read {n} lines in {time.time() - t0:.0f}s, venue comments {len(raw)}, example ids {list(raw)[:3]}")
print("created_utc type example:", type(d["created_utc"]), d["created_utc"], "score", d["score"], "edited", d.get("edited"))
ts = [v[0] for v in raw.values()]
lo, hi = min(ts), max(ts)
print("raw venue time range", dt.datetime.utcfromtimestamp(lo), dt.datetime.utcfromtimestamp(hi))
for w in ("2015-12-28", "2016-01-04"):
    e = pq.read_table(E / f"week={w}/part.parquet", columns=["comment_id", "subreddit", "created_utc", "week_start"]).to_pandas()
    e = e[e["subreddit"].isin(["politics", "PoliticalDiscussion"])]
    sec = e["created_utc"].astype("int64") // 1000 if str(e["created_utc"].dtype).startswith("datetime64[ms") else e["created_utc"].astype("int64") // 10**9
    inwin = e[(sec >= lo) & (sec <= hi)]
    m = inwin["comment_id"].isin(raw.keys())
    print(w, "venue edges in raw window", len(inwin), "matched", int(m.sum()), f"({100 * m.mean() if len(inwin) else 0:.2f}%)")
    if len(inwin):
        r = inwin[m].head(2000)
        wk = [(dt.datetime.utcfromtimestamp(raw[c][0]).date() - dt.timedelta(days=dt.datetime.utcfromtimestamp(raw[c][0]).weekday())) for c in r["comment_id"]]
        same = sum(str(a) == str(b)[:10] for a, b in zip(wk, r["week_start"]))
        print("   raw Monday-floor week == edge week_start:", same, "/", len(r))
ctr = sum(1 for v in raw.values() if v[2] == 1)
print("controversiality==1 among venue raw sample:", ctr, "/", len(raw), "; deleted authors:", sum(1 for v in raw.values() if v[3] == "[deleted]"))
print("NeutralPolitics in 2016-01 first 1.5M lines? checked via edges counts above; raw sample next")
npc = 0
with bz2.open(RAW / "comments_2016-01.bz2", "rb") as fh:
    for i, line in enumerate(fh):
        if b'"NeutralPolitics"' in line:
            npc += 1
        if i >= 300_000:
            break
print("raw NeutralPolitics in first 300k lines of 2016-01:", npc)

h("labels")
print(sorted(p.name for p in LAB.iterdir()))
lab = pq.read_table(LAB / "venue=shared/set=main.parquet").to_pandas()
print(lab.dtypes.to_dict(), len(lab), lab["side"].value_counts().to_dict(), "dup authors", int(lab["author"].duplicated().sum()))
hv = pq.read_table(LAB / "heavy_posters.parquet")
print("heavy_posters:", hv.schema, hv.num_rows)
hvd = hv.to_pandas()
print(hvd.head(3).assign(author=lambda x: x["author"].str[:3] + ".."), "weeks", hvd["week_start"].nunique())
print("heavy rows for '2016-10-03' via string filter:",
      pq.read_table(LAB / "heavy_posters.parquet", filters=[("week_start", "==", "2016-10-03")]).num_rows
      if str(hv.schema.field("week_start").type) == "string" else "week_start not string")
print("labels.yaml:\n" + (ROOT / "config/labels.yaml").read_text())

h("ground truth #1 file")
g1 = ROOT / "results/ground_truth/ground_truth_weekly.csv"
if g1.exists():
    lines = g1.read_text().splitlines()
    print(lines[0]); print(lines[1][:300]); print(len(lines) - 1, "rows")
else:
    print("MISSING", g1)

h("disk, cpu, optional libs")
u = shutil.disk_usage(ROOT)
print(f"free {u.free / 1e9:.1f} GB of {u.total / 1e9:.1f}", "cpus", os.cpu_count())
for mod in ("openpyxl", "psutil", "pyreadr", "xlrd"):
    try:
        __import__(mod); print(mod, "ok")
    except Exception as ex:
        print(mod, "missing", type(ex).__name__)
print("runs/ exists:", (ROOT / "runs").exists(), "PAUSE_ALL:", (ROOT / "runs/PAUSE_ALL").exists())
print((ROOT / "config/prep_jobs.yaml").read_text().split("load_guard:")[0][-600:])

h("vLLM log (read-only over \\\\wsl.localhost)")
try:
    d = Path(r"\\wsl.localhost\Ubuntu-24.04\home\ubuntu\vllm_logs")
    logs = sorted(d.glob("serve_*.log"))
    print([p.name for p in logs])
    f = max(logs, key=lambda p: p.stat().st_mtime)
    print("newest by mtime:", f.name, "size", f.stat().st_size, "age s", round(time.time() - f.stat().st_mtime))
    with open(f, "rb") as fh:
        fh.seek(max(0, f.stat().st_size - 400_000))
        tail = fh.read().decode("utf-8", "replace").splitlines()
    tl = [x for x in tail if "throughput" in x]
    print(len(tl), "throughput lines in last 400 KB; last:", tl[-1][:260] if tl else None)
except Exception as ex:
    print("vLLM log not readable:", ex)

h("OSF project bm8uy file tree (names only; candidate dictionary files downloaded as data)")
UA = {"User-Agent": "python-urllib research-script"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def pages(url):
    while url:
        j = get(url)
        yield from j.get("data", [])
        url = (j.get("links") or {}).get("next")


found = []


def walk(url, prefix, depth):
    if depth > 5:
        return
    for it in pages(url):
        a = it.get("attributes", {})
        if a.get("kind") == "folder":
            print(f"{prefix}{a.get('name')}/")
            walk(it["relationships"]["files"]["links"]["related"]["href"], prefix + "  ", depth + 1)
        elif a.get("kind") == "file":
            print(f"{prefix}{a.get('name')}  {a.get('size')} B")
            found.append((a.get("materialized_path") or a.get("name"), a.get("name"), a.get("size") or 0, it["links"].get("download")))
        else:  # storage provider
            print(f"{prefix}[{a.get('provider') or a.get('name')}]")
            walk(it["relationships"]["files"]["links"]["related"]["href"], prefix + "  ", depth + 1)


nodes = ["bm8uy"]
try:
    for ch in pages("https://api.osf.io/v2/nodes/bm8uy/children/"):
        nodes.append(ch["id"]); print("child component:", ch["id"], ch["attributes"].get("title"))
except Exception as ex:
    print("children listing failed:", ex)
for nd in nodes:
    print(f"--- node {nd}")
    try:
        walk(f"https://api.osf.io/v2/nodes/{nd}/files/", "", 0)
    except Exception as ex:
        print("listing failed:", ex)

out = ROOT / "data/external/simchon_osf"
pat = re.compile(r"dict|lexic|polari|word|lex", re.I)
cands = [f for f in found if pat.search(f[1]) and f[2] < 15_000_000 and f[3]]
print("candidates:", [(c[0], c[2]) for c in cands])
if cands:
    if out.exists() and any(out.iterdir()):
        print("simchon_osf already has files; not downloading again:", [p.name for p in out.iterdir()])
    else:
        out.mkdir(parents=True, exist_ok=True)
        for path, name, size, url in cands[:12]:
            safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
            dest = out / safe
            urllib.request.urlretrieve(url, dest)
            print("downloaded", path, "->", dest.name, dest.stat().st_size, "B")
    for p in sorted(out.iterdir()):
        if p.suffix.lower() in (".csv", ".txt", ".dic", ".tsv", ".json", ".r", ".rmd", ".md"):
            txt = p.read_text(encoding="utf-8", errors="replace").splitlines()
            print(f"--- {p.name}: {len(txt)} lines"); print("\n".join(x[:200] for x in txt[:25]))
        elif p.suffix.lower() == ".zip":
            import zipfile
            with zipfile.ZipFile(p) as z:
                print(f"--- {p.name} (zip):", [(i.filename, i.file_size) for i in z.infolist()][:50])
        else:
            print(f"--- {p.name}: binary/other, first bytes", p.read_bytes()[:16])
print("\nINSPECT DONE")
