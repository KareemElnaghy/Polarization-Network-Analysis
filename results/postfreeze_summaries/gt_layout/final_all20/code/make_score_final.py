"""Builds code/score_layout_final.py from the repo's gt_layout/code/score_layout.py with 5 documented edits (nothing else changes)."""
import sys
src = open(r"C:/Users/admin/Desktop/SNA/Polarization-Network-Analysis/results/postfreeze_summaries/gt_layout/code/score_layout.py", encoding="utf-8").read()
def rep(a, b):
    global src
    assert src.count(a) == 1, a
    src = src.replace(a, b)
rep('ROOT = Path(__file__).resolve().parents[4]', 'ROOT = Path(r"C:/Users/admin/Desktop/SNA/Polarization-Network-Analysis")')
rep('exploratory = lambda name: (name.startswith("C2 ") or "A3" in name) and name not in MAIN_EXTRA',
    'exploratory = lambda name: ((name.startswith("C2 ") or "A3" in name) and name not in MAIN_EXTRA) or name.startswith("B toxicity") or (name.endswith(" 20%") and not name.startswith(("B LLM", "B VADER signs")))  # FINAL: new 20% arms (RoBERTa, VADER soft, toxicity) (and all toxicity series) go to the exploratory family, so the main family keeps its 12 scores')
rep('F = sb.weeks_full()', '''F = sb.weeks_full()
# FINAL edit: 20% sentiment-B series are read fresh from a snapshot of the chain's weekly_scores_20pct.csv (READ ONLY on the chain's file; snapshot copy kept in OUT)
import hashlib, shutil
OUT.mkdir(parents=True, exist_ok=True)
_SRC = Path(r"D:/sentiment_B_e298552ea126/results_mirror/weekly_scores_20pct.csv"); _SNAP = OUT / "sentiment_weekly_scores_20pct.snapshot.csv"
shutil.copyfile(_SRC, _SNAP)
SENT20 = pd.read_csv(_SNAP, dtype={"week": str}).set_index("week")
SNAPINFO = f"{_SRC} copied {time.strftime('%F %T')}, source mtime {time.strftime('%F %T', time.localtime(_SRC.stat().st_mtime))}, sha256 {hashlib.sha256(_SNAP.read_bytes()).hexdigest()[:16]}"
_orig_rp = E.read_point
def _rp(size, arm):
    if size == "20pct":
        col = f"P_B[{arm}]"
        if col not in SENT20.columns:
            return pd.DataFrame()
        d = SENT20[[col]].rename(columns={col: "P_B"}).dropna()
        d.index = d.index.astype(str)
        return d
    return _orig_rp(size, arm)
E.read_point = _rp''')
rep('"rob_hard": "B RoBERTa hard", "vader_soft": "B VADER soft"}', '"rob_hard": "B RoBERTa hard", "vader_soft": "B VADER soft", "tox_soft": "B toxicity soft", "tox_hard": "B toxicity hard"}')
rep('''    main()''', '''    main()
    # FINAL: weeks used per series (the chain may still be updating the sentiment series; every series is named with its weeks)
    wk = pd.DataFrame([{"series": k, "n_weeks": int(v.notna().sum()), "first": v.dropna().index.min() if v.notna().any() else "", "last": v.dropna().index.max() if v.notna().any() else "",
                        "weeks": ";".join(v.dropna().index)} for k, v in SC.items()])
    wk.to_csv(OUT / "weeks_used_per_series.csv", index=False)
    L = ["", "## Weeks used per series (final run)", "", f"Sentiment-B 20% source: {SNAPINFO}.", "",
         "Series with fewer than 51 weeks are scored on their available weeks only (rho rows) and are excluded from the event tests (complete series only). Full week lists: weeks_used_per_series.csv.", "",
         "| series | weeks | first | last |", "|---|---|---|---|"] + [f"| {r.series} | {r.n_weeks} | {r['first']} | {r['last']} |" for _, r in wk.iterrows()]
    with open(OUT / "LAYOUT.md", "a", encoding="utf-8") as fh:
        fh.write(chr(10).join(L) + chr(10))''')
open(r"D:/SNA_final/layout_all20/code/score_layout_final.py", "w", encoding="utf-8", newline="\n").write(src)
print("ok")
