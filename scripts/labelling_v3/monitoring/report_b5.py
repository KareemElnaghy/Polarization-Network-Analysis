"""Read-only: coverage and label mix of Pipeline B (v2, bf16) on the 5% shared-venue pairs."""
import collections, json, os, sqlite3, sys, datetime as dt
sys.path.insert(0, os.getcwd())
from src.algorithms.llm.backends import load_config
from src.algorithms.llm.data import load_shared
from src.algorithms.llm.schema import pair_hash
cfg = load_config("configs/llm/llm.yaml", "vllm")
key = (cfg["model"], cfg.get("quant_label", "bf16"), "v2", cfg["temperature"], cfg["seed"])
e = load_shared(0.05)
rows = len(e)
e["h"] = [pair_hash(p, b, cfg["max_chars"]) for p, b in zip(e.parent, e.body)]
u = e.drop_duplicates("h")
want = set(u.h)
got = {}
for name, path in (("main", os.path.expanduser("~/pna/data/llm/extractions.sqlite")), ("new", "data/llm_v3/pipelineB_v2_20pct.sqlite")):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    n = 0
    for h, f, retries, created in db.execute("SELECT pair_hash, fields, retries, created FROM extractions WHERE model=? AND quant=? AND prompt_version=? AND temperature=? AND seed=?", key):
        if h in want and h not in got:
            got[h] = (json.loads(f), retries, created); n += 1
    print(name, "rows used", n)
print("key", key)
print("rows", rows, "unique pairs", len(u), "weeks", u.week.nunique(), "labelled", len(got), "missing", len(want) - len(got))
print("missing by week", collections.Counter(u[~u.h.isin(got)].week.astype(str)).most_common(8))
print("retried", sum(v[1] > 0 for v in got.values()))
ts = [v[2] for v in got.values()]
print("created", dt.datetime.fromtimestamp(min(ts)), dt.datetime.fromtimestamp(max(ts)))
keys = list(next(iter(got.values()))[0])
for k in keys:
    c = collections.Counter(str(v[0].get(k)) for v in got.values())
    if len(c) < 30:
        print(k, {a: (b, round(100 * b / len(got), 1)) for a, b in c.most_common()})
    else:
        print(k, "distinct", len(c), c.most_common(5))
