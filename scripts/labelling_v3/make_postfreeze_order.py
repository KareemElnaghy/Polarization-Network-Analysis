# post-freeze, exploratory: tier round-robin order for remaining B full weeks (seed 20261201)
import csv, random, glob, os, json
R='results/labelling_v3/markers/'
rows={r['week']:r for r in csv.DictReader(open('results/week_selection/week_table.csv'))}
def tier(w):
    r=rows[w]
    for t,k in ((1,'n_tier1'),(2,'n_tier2'),(3,'n_tier3')):
        if int(r[k] or 0)>0: return f'T{t}'
    return 'NONEVENT'
q=[l.strip() for l in open('data/llm_v3/b_full_queue.txt') if l.strip()]
done=[w for w in q if os.path.exists(f'{R}{w}__B__full.json')]
RUNNING='2016-07-11'
PARTIAL=['2015-12-28','2016-12-26']  # partial edge weeks: scoring set is the 51 full weeks, so they go last
rest=[w for w in q if w not in done and w!=RUNNING and w not in PARTIAL]
groups={g:[] for g in ('T1','T2','T3','NONEVENT')}
for w in sorted(rest): groups[tier(w)].append(w)
rng=random.Random(20261201)
for g in groups: rng.shuffle(groups[g])
order=[]
while any(groups.values()):
    for g in groups:
        if groups[g]: order.append(groups[g].pop(0))
new=done+([RUNNING] if RUNNING not in done else [])+order+[w for w in PARTIAL if w not in done]
with open('results/postfreeze_exploratory/B_full_order.csv','w') as f:
    f.write('# post-freeze, exploratory\nposition,week,tier,status\n')
    for i,w in enumerate(new):
        f.write(f'{i+1},{w},{tier(w)},{"done" if w in done else "running" if w==RUNNING else "queued_partial_week" if w in PARTIAL else "queued"}\n')
open('data/llm_v3/b_full_queue_postfreeze.txt','w').write('\n'.join(new)+'\n')
from collections import Counter
print('done',Counter(tier(w) for w in done)); print('rem(incl running)',Counter(tier(w) for w in rest+[RUNNING]))
print([(w,tier(w)) for w in [RUNNING]+order])
