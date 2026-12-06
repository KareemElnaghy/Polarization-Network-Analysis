# post-freeze, exploratory. Export per-reply A edge scores of the newest A 20% snapshot (same recipe as the weekly 20% A series: build_sel_rate + edges_scored 'final'), full selection, full weeks with A20 marker.
import sys, os, glob
sys.path.insert(0, os.path.expanduser('~/analysis_v3/repo'))
os.chdir(os.path.expanduser('~/analysis_v3/rq124_5pct'))
import pandas as pd
from rq124 import a_adapter as AD, common as K, compare_5v20 as CM
snap = sorted(glob.glob(os.path.expanduser("~/analysis_v3/snap/pipelineA_20pct_*.sqlite")))[-1]
sha = AD.sha256(snap); cache = K.WORK / 'cache'
wk = CM.a20_weeks(snap)
lab = AD.extract_labels(snap, cache, sha)
sel = AD.build_sel_rate(0.2, str(CM.SAMPLED), str(CM.LAB / "data/worklist_A_20pct.jsonl.gz"), cache)
e = AD.edges_scored(sel, lab, 'final'); e['week'] = e.week.astype(str); e = e[e.week.isin(wk)]
out = os.path.expanduser('~/sna_final/timescale'); os.makedirs(out, exist_ok=True)
e.to_parquet(out + '/A_edges_20pct.parquet', index=False)
print(snap, sha[:12], len(wk), "weeks", len(e), list(e.columns), e.score.notna().sum())
