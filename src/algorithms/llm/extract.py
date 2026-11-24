"""Shared extraction pass: dedup -> skip cached -> call backend (threaded, retried) -> write store incrementally."""
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from .backends import BackendDown, InvalidOutput
from .schema import pair_hash, was_truncated


def context(cfg: dict, backend) -> dict:
    info = backend.info()
    return {"model": cfg["model"], "quant": info["quantization"], "prompt_version": cfg["prompt_version"],
            "temperature": cfg["temperature"], "seed": cfg["seed"], "prob_method": cfg["prob_method"], **info}


def interleave(df: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Shuffle within week, then round-robin across weeks so a stopped run still covers the whole year."""
    df = df.sample(frac=1, random_state=seed)
    return df.assign(_r=df.groupby("week").cumcount()).sort_values("_r", kind="stable").drop(columns="_r")


def run(edges: pd.DataFrame, backend, store, cfg: dict, stop=lambda: False, progress=None, order_col: str | None = None) -> dict:
    """edges needs columns: week, parent (text), body (text). Returns counters. Safe to kill and rerun.
    order_col: process in ascending order of this column (e.g. thread-prefix fraction) instead of random interleaving."""
    ctx, mc = context(cfg, backend), cfg["max_chars"]
    edges = edges.assign(h=[pair_hash(p, b, mc) for p, b in zip(edges.parent, edges.body)])
    trunc = float(np.mean([was_truncated(p, b, mc) for p, b in zip(edges.parent, edges.body)]))
    uniq = edges.drop_duplicates("h") if order_col is None else edges.sort_values(order_col, kind="stable").drop_duplicates("h")
    todo = interleave(uniq, cfg["seed"]) if order_col is None else uniq
    todo = todo[~todo.h.isin(store.have(ctx))]
    c = {"edges": len(edges), "unique": int(edges.h.nunique()), "to_run": len(todo), "done": 0, "failed": 0, "no_probs": 0,
         "backend_down": 0, "truncation_rate": trunc}
    lock = threading.Lock()
    abort = threading.Event()  # set when the backend is down for good; in-flight work finishes, nothing new is submitted
    if progress:
        progress(c)  # lets a progress bar show the total before the first result
    n_workers = int(cfg.get("concurrency") or cfg["parallel"])
    commit_every = int(cfg.get("commit_every", 1))
    results: queue.Queue = queue.Queue()
    _END = object()

    def writer():
        """The only thread that touches SQLite: batched inserts, one commit per batch (and on idle / shutdown)."""
        buf = []
        while True:
            try:
                item = results.get(timeout=2.0)
            except queue.Empty:
                item = None
            if item is not None and item is not _END:
                buf.append(item)
            if buf and (item is None or item is _END or len(buf) >= commit_every):
                store.put_many([(h, ctx, res, att) for h, res, att in buf])
                with lock:
                    c["done"] += len(buf)
                    c["no_probs"] += sum(r.probs is None for _, r, _ in buf) if cfg.get("prob_method") == "logprobs" else 0
                buf = []
                if progress:
                    progress(c)
            if item is _END:
                return

    def one(row):
        if stop() or abort.is_set():
            return
        try:
            for attempt in range(cfg["max_retries"] + 1):
                try:
                    res = backend.extract(row.parent, row.body)
                    break
                except InvalidOutput:
                    continue
            else:
                with lock:
                    c["failed"] += 1
                return
        except BackendDown:
            with lock:
                c["backend_down"] += 1
            abort.set()
            return
        except Exception as e:  # one bad pair (e.g. HTTP 400) must not kill a long run; it is not cached, so a rerun retries it
            with lock:
                c["failed"] += 1
                c["errors"] = c.get("errors", 0) + 1
                c["last_error"] = repr(e)[:300]
            return
        results.put((row.h, res, attempt))

    wt = threading.Thread(target=writer, name="sqlite-writer", daemon=True)
    wt.start()
    slots = threading.BoundedSemaphore(2 * n_workers)  # bounded submission: never more than 2x workers queued
    try:
        with ThreadPoolExecutor(n_workers) as ex:
            for row in todo.itertuples():
                if stop() or abort.is_set():
                    break
                slots.acquire()
                ex.submit(one, row).add_done_callback(lambda _f: slots.release())
    finally:  # leaving the executor waits for in-flight requests; then the writer drains the queue and commits
        results.put(_END)
        wt.join()
    c["aborted"] = abort.is_set()
    return c


def bar_progress(on_update=None):
    """tqdm progress callback for run(): bar, elapsed, ETA, pairs/s, failures and the wall-clock finish time."""
    from tqdm import tqdm
    st = {}

    def cb(c):
        if "bar" not in st:
            st["bar"] = tqdm(total=c["to_run"], unit="pair", smoothing=0.02, dynamic_ncols=True, mininterval=1.0,
                             bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}] {postfix}")
        b = st["bar"]
        b.update(c["done"] - b.n)
        rate = b.format_dict.get("rate")
        eta = time.strftime("%a %d %b %H:%M", time.localtime(time.time() + (c["to_run"] - c["done"]) / rate)) if rate else "?"
        b.set_postfix_str(f"failed {c['failed']}, finishes ~{eta}", refresh=False)
        if on_update:
            on_update(c)
    return cb
