"""Append-only SQLite extraction store. One row per (text pair, model, quantization, prompt version, temperature, seed).
Per-field probabilities (all fields, label mass, labels missing from the top-k) go to a side table `extraction_probs` with the same key, so
the `extractions` layout stays exactly what older writers insert positionally (adding columns there would break a running old client)."""
import json
import sqlite3
import time
from pathlib import Path

KEY = ("pair_hash", "model", "quant", "prompt_version", "temperature", "seed")
SQL = """CREATE TABLE IF NOT EXISTS extractions(
 pair_hash TEXT, model TEXT, quant TEXT, prompt_version TEXT, temperature REAL, seed INTEGER,
 fields TEXT, p_agree REAL, p_neutral REAL, p_disagree REAL, latency REAL, retries INTEGER, n_tokens INTEGER,
 prob_method TEXT, created REAL, PRIMARY KEY(pair_hash, model, quant, prompt_version, temperature, seed))"""
SQL_PROBS = """CREATE TABLE IF NOT EXISTS extraction_probs(
 pair_hash TEXT, model TEXT, quant TEXT, prompt_version TEXT, temperature REAL, seed INTEGER,
 field_probs TEXT, label_mass_min REAL, any_missing INTEGER, PRIMARY KEY(pair_hash, model, quant, prompt_version, temperature, seed))"""


class Store:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute(SQL)
        self.db.execute(SQL_PROBS)

    def have(self, ctx: dict) -> set[str]:
        q = "SELECT pair_hash FROM extractions WHERE model=? AND quant=? AND prompt_version=? AND temperature=? AND seed=?"
        return {r[0] for r in self.db.execute(q, (ctx["model"], ctx["quant"], ctx["prompt_version"], ctx["temperature"], ctx["seed"]))}

    @staticmethod
    def _row(h: str, ctx: dict, res, retries: int) -> tuple:
        p = res.probs or {}
        return (h, ctx["model"], ctx["quant"], ctx["prompt_version"], ctx["temperature"], ctx["seed"],
                json.dumps(res.fields), p.get("agree"), p.get("neutral"), p.get("disagree"),
                res.latency, retries, res.n_tokens, ctx["prob_method"], time.time())

    @staticmethod
    def _prob_row(h: str, ctx: dict, res) -> tuple | None:
        fp = getattr(res, "field_probs", None)
        if not fp:
            return None
        found = [v for v in fp.values() if v]
        return (h, ctx["model"], ctx["quant"], ctx["prompt_version"], ctx["temperature"], ctx["seed"], json.dumps(fp),
                min((v["mass"] for v in found), default=None), int(len(found) < len(fp) or any(v["missing"] for v in found)))

    def put(self, h: str, ctx: dict, res, retries: int) -> None:
        self.put_many([(h, ctx, res, retries)])

    def put_many(self, rows: list) -> None:
        """rows: [(pair_hash, ctx, result, retries)]; one transaction. Call from a single writer thread."""
        probs = [pr for pr in (self._prob_row(r[0], r[1], r[2]) for r in rows) if pr]
        with self.db:
            self.db.executemany("INSERT OR IGNORE INTO extractions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                [self._row(*r) for r in rows])
            if probs:
                self.db.executemany("INSERT OR IGNORE INTO extraction_probs VALUES(?,?,?,?,?,?,?,?,?)", probs)

    def table(self, ctx: dict, with_probs: bool = False):
        """Rows for one cache key with the fields JSON expanded; with_probs adds field_probs / label_mass_min / any_missing (NULL for rows
        written before the side table existed)."""
        import pandas as pd
        k = "e.model=? AND e.quant=? AND e.prompt_version=? AND e.temperature=? AND e.seed=?"
        if with_probs:
            q = ("SELECT e.*, p.field_probs, p.label_mass_min, p.any_missing FROM extractions e LEFT JOIN extraction_probs p USING"
                 " (pair_hash, model, quant, prompt_version, temperature, seed) WHERE " + k)
        else:
            q = "SELECT e.* FROM extractions e WHERE " + k
        df = pd.read_sql(q, self.db, params=(ctx["model"], ctx["quant"], ctx["prompt_version"], ctx["temperature"], ctx["seed"]))
        return df.join(pd.json_normalize(df.pop("fields").map(json.loads)))

    def export_parquet(self, out_dir: str) -> str:
        """Dump all rows to a Parquet shard with a sha256 manifest line. Never deletes anything."""
        import hashlib
        import pandas as pd
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        df = pd.read_sql("SELECT * FROM extractions", self.db)
        f = out / f"extractions_{time.strftime('%Y%m%dT%H%M%S')}.parquet"
        df.to_parquet(f)
        with open(out / "MANIFEST.tsv", "a") as m:
            m.write(f"{f.name}\t{len(df)}\t{hashlib.sha256(f.read_bytes()).hexdigest()}\n")
        return str(f)
