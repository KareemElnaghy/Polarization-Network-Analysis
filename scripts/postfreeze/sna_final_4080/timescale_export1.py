# post-freeze, exploratory (W6). Export the per-reply A edge scores of the FINAL 5% snapshot, using rq124's own adapter UNCHANGED.
import sys, os
sys.path.insert(0, os.path.expanduser('~/analysis_v3/repo'))
os.chdir(os.path.expanduser('~/analysis_v3/rq124_5pct'))
from pathlib import Path
import pandas as pd
from rq124 import a_adapter as AD, common as K
c = K.cfg()
SNAP = os.path.expanduser('~/analysis_v3/snap/pipelineA_5pct_final_20261128_024702.sqlite'); SHA = 'af90107326d8398ad1ef352de5710bbcc4a6c19686952766b2936329f2f0e43c'
cache = K.WORK / 'cache'
lab = AD.extract_labels(SNAP, cache, SHA)
sel = AD.build_sel(str(K.ex(c['paths']['edges'])), str(K.ex(c['paths']['edges_sampled_parent'])), str(K.ex(c['paths']['worklist_a'])), cache)
lab = lab.assign(a2_stance=None); e = AD.edges_scored(sel, lab, 'oneshot'); e['week'] = e.week.astype(str)
out = os.path.expanduser('~/sna_final/timescale'); os.makedirs(out, exist_ok=True)
e.to_parquet(out + '/A_edges_oneshot_5pct.parquet', index=False)
print(len(e), list(e.columns), e.score.notna().sum())
