# post-freeze, exploratory. Choose A full weeks: one T2 and one T3-or-non-event week among weeks with B full finished,
# in each group the one with the fewest A full calls. Partial edge weeks excluded. Writes the rule + choice, then sets a_full_queue.txt on the 4080.
import csv, os, subprocess, json, sys, datetime
os.chdir('/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis') if os.path.isdir('/c/Users') else os.chdir(r'C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis')
OUT='results/postfreeze_exploratory/'
rows={r['week']:r for r in csv.DictReader(open('results/week_selection/week_table.csv'))}
def tier(w):
    for t,k in ((1,'n_tier1'),(2,'n_tier2'),(3,'n_tier3')):
        if int(rows[w][k] or 0)>0: return f'T{t}'
    return 'NONEVENT'
calls={l.split()[0]:int(l.split()[1]) for l in open(OUT+'A_full_calls_per_week.txt') if l.strip()}
bdone=sorted(f.split('__')[0] for f in os.listdir('results/labelling_v3/markers') if f.endswith('__B__full.json'))
cand=[w for w in bdone if rows[w]['partial']!='True']
t2=[w for w in cand if tier(w)=='T2']
t3ne=[w for w in cand if tier(w) in('T3','NONEVENT')]
rule=("Post-freeze, exploratory. A full weeks: one T2 week and one T3-or-non-event week among weeks with B full finished "
      "(partial edge weeks excluded); in each group the week with the fewest A full calls.\n")
pick=[]
for name,g in (('T2',t2),('T3/NONEVENT',t3ne)):
    if g: w=min(g,key=lambda x:calls[x]); pick.append((name,w,tier(w),calls[w]))
now=datetime.datetime.now().isoformat(timespec='minutes')
with open(OUT+'A_full_order.csv','w') as f:
    f.write(f'# post-freeze, exploratory; chosen {now}\n# {rule}position,week,tier,A_full_calls,B_full_finished_candidates_in_group\n')
    for i,(n,w,t,c) in enumerate(pick): f.write(f'{i+1},{w},{t},{c},{len(t2) if n=="T2" else len(t3ne)}\n')
if pick:
    q='\n'.join(w for _,w,_,_ in pick)+'\n'
    subprocess.run(['ssh','sna-ubuntu','[ -f ~/labelling_v3/a_full_queue.txt.bak_prechoice ] || cp ~/labelling_v3/a_full_queue.txt ~/labelling_v3/a_full_queue.txt.bak_prechoice; cat > ~/labelling_v3/a_full_queue.txt'],input=q,text=True)
# A 20% slip flag
st=subprocess.run(['ssh','sna-ubuntu','cat ~/labelling_v3/status_A_full_20pct.json'],capture_output=True,text=True).stdout
try:
    eta=json.loads(st)['eta_h']; fin=datetime.datetime.now()+datetime.timedelta(hours=eta)
    note=f'A 20% projected finish {fin:%a %d %b %H:%M} (weeks marked {json.loads(st)["weeks_marked"]}/53)'
    if fin>datetime.datetime(2026,12,3,20,0): note+=' : PAST Thu 20:00, remaining 20% weeks should be reordered round-robin by tier (not automated)'
except Exception as e: note=f'could not read A 20% status: {e}'
open(OUT+'A_full_plan.md','a').write(f'\n## Checkpoint {now}\n{rule}Chosen: {pick}\n{note}\n')
print(pick, note)
