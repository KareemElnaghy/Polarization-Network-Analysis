"""Run inside WSL: consistent backup of a live SQLite store (same-OS locking), verified before it replaces the target."""
import contextlib
import sqlite3
import sys

src, dst = sys.argv[1], sys.argv[2]
try:
    with contextlib.closing(sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=60)) as s, contextlib.closing(sqlite3.connect(dst)) as d:
        s.backup(d, pages=-1)  # one step: a live writer cannot restart it
        d.execute("PRAGMA journal_mode=DELETE")
        ok = d.execute("PRAGMA quick_check").fetchone()[0]
    if ok != "ok":
        sys.exit(f"backup failed quick_check: {ok}")
    print("ok")
except sqlite3.Error as e:
    sys.exit(f"backup failed: {e}")
