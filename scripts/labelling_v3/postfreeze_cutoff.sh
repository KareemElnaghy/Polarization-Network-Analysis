#!/bin/sh
# post-freeze, exploratory. Cutoff Fri 4 Dec 05:00 Cairo: stop B and A full runs, list completed weeks with tiers.
cd /c/Users/admin/Desktop/SNA/Polarization-Network-Analysis || exit 1
touch results/labelling_v3/STOP_B_full
ssh sna-ubuntu 'touch ~/labelling_v3/STOP_A'
sleep 90
python - <<'PY'
import csv, os, subprocess
rows={r['week']:r for r in csv.DictReader(open('results/week_selection/week_table.csv'))}
def tier(w):
    for t,k in ((1,'n_tier1'),(2,'n_tier2'),(3,'n_tier3')):
        if int(rows[w][k] or 0)>0: return f'T{t}'
    return 'NONEVENT'
b=sorted(f.split('__')[0] for f in os.listdir('results/labelling_v3/markers') if f.endswith('__B__full.json'))
a=subprocess.run(['ssh','sna-ubuntu','ls ~/labelling_v3/markers'],capture_output=True,text=True).stdout.split()
a20=sorted(f.split('__')[0] for f in a if '__A_full__20pct' in f)
af=sorted(f.split('__')[0] for f in a if '__A_full__full_' in f)
with open('results/postfreeze_exploratory/completed_at_cutoff.csv','w') as f:
    f.write('# post-freeze, exploratory; cutoff Fri 2026-12-04 05:00 Cairo; unfinished weeks dropped\nrun,week,tier\n')
    for name,l in (('B_full',b),('A_20pct',a20),('A_full',af)):
        for w in l: f.write(f'{name},{w},{tier(w)}\n')
PY
