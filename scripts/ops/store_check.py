# run inside WSL. "full": checkpoint + quick_check (a few minutes). "rows": newest rowid plus a read of the newest pages (cheap).
import sqlite3, sys
P = "/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/data/llm_v3/pipelineB_v2_full.sqlite"
try:
    if sys.argv[1] == "full":
        c = sqlite3.connect(P, timeout=60)
        c.execute("pragma wal_checkpoint(truncate)")
        print("quick_check=" + c.execute("pragma quick_check(1)").fetchone()[0][:80])
    else:
        c = sqlite3.connect(f"file:{P}?mode=ro", uri=True, timeout=60)
        a = c.execute("select max(rowid) from extractions").fetchone()[0]
        c.execute("select * from extractions order by rowid desc limit 50").fetchall()
        c.execute("select * from extraction_probs order by rowid desc limit 50").fetchall()
        print(f"rows={a}")
except Exception as e:
    print(f"ERROR {e}")
