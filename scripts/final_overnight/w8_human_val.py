# W8: human-validation sheets. post-freeze, exploratory. Read-only on all inputs. seed 20261202
import gzip, json, sqlite3, random, csv, os, collections, datetime
W='C:/Users/admin/AppData/Local/Temp/claude/b713b7c13737e2f0/dda86f4f-e526-4453-b6fe-5f39da2cb94b/scratchpad'
OUT='D:/SNA_final/human_val/'; SEED=20261202
rng=random.Random(SEED)
A={}
for l in open(W+'/a5.jsonl'):
    d=json.loads(l); s=d.get('A2') or d.get('A1')
    A[d['h']]={'side':{'democratic':'Dem','republican':'Rep'}.get(s,'none'),'a_agree':d.get('A3')}
B={}
c=sqlite3.connect('file:data/llm/extractions.sqlite?mode=ro',uri=True)
for h,f in c.execute("select pair_hash,fields from extractions"):
    if h in A:
        try: B[h]=json.loads(f).get('agreement')
        except Exception: pass
meta={}
for l in gzip.open('data/llm_v3/worklist_A_5pct.jsonl.gz','rt',encoding='utf8'):
    if '"edge"' not in l[:120]: continue
    d=json.loads(l); h=d['h']
    if h in A and h in B and B[h] in('agree','neutral','disagree') and len(d['comment1'].strip())>=15 and len(d['comment2'].strip())>=15:
        meta[h]=(d['week'],d['comment_id'])
cells=collections.defaultdict(list)
for h,(wk,cid) in meta.items(): cells[(A[h]['side'],B[h])].append(h)
sizes={k:len(v) for k,v in sorted(cells.items())}
# per cell: 30 items, spread over months (round robin over months, random within)
PER=30; chosen=[]
for k in sorted(cells):
    bymonth=collections.defaultdict(list)
    for h in cells[k]: bymonth[meta[h][0][:7]].append(h)
    for v in bymonth.values(): rng.shuffle(v)
    months=sorted(bymonth); rng.shuffle(months); got=[]
    while len(got)<PER and any(bymonth.values()):
        for m in months:
            if bymonth[m] and len(got)<PER: got.append(bymonth[m].pop())
    chosen+= [(k,h) for h in got]
rng.shuffle(chosen)
# 270 = 30 shared + 120 + 120 ; assign
need=set(h for _,h in chosen)
txt={}
for l in gzip.open('data/llm_v3/worklist_A_5pct.jsonl.gz','rt',encoding='utf8'):
    if '"edge"' not in l[:120]: continue
    d=json.loads(l)
    if d['h'] in need: txt[d['h']]=(d['comment2'],d['comment1'])
def cut(s): s=s.strip(); return s if len(s)<=1200 else s[:1200]+' […]'
items=[]
for i,(k,h) in enumerate(chosen): items.append(('I%03d'%(i+1),h,k))
# shared = 30 items: 10 from each of 3 side groups, stratified by B label where possible
shared=[]; byside=collections.defaultdict(list)
for it in items: byside[it[2][0]].append(it)
for s in ('Dem','Rep','none'):
    L=byside[s]; rng.shuffle(L); shared+=L[:10]
sh_ids={x[0] for x in shared}
rest=[x for x in items if x[0] not in sh_ids]; rng.shuffle(rest)
half=len(rest)//2
sheets={'Yasmina':shared+rest[:half],'Kareem':shared+rest[half:half*2]}
cols=['item_id','parent_text','comment_text','side','agreement_with_parent','confidence','note']
os.makedirs(OUT,exist_ok=True)
for who,L in sheets.items():
    L=list(L); rng.shuffle(L)
    with open(f'{OUT}sheet_{who}.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f); w.writerow(cols)
        for iid,h,k in L: w.writerow([iid,cut(txt[h][0]),cut(txt[h][1]),'','','',''])
    try:
        import openpyxl
        wb=openpyxl.Workbook(); ws=wb.active; ws.append(cols)
        for iid,h,k in L: ws.append([iid,cut(txt[h][0]),cut(txt[h][1]),'','','',''])
        wb.save(f'{OUT}sheet_{who}.xlsx')
    except ImportError: pass
with open(OUT+'key.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['item_id','pair_hash','week','comment_id','A_side(thinking pass A2, else A1)','A_agreement_A3','B_agreement','shared','in_Yasmina','in_Kareem'])
    ys={x[0] for x in sheets['Yasmina']}; ks={x[0] for x in sheets['Kareem']}
    for iid,h,k in items: w.writerow([iid,h,meta[h][0],meta[h][1],A[h]['side'],A[h]['a_agree'],B[h],int(iid in sh_ids),int(iid in ys),int(iid in ks)])
json.dump({'cell_sizes':{f'{a}|{b}':n for (a,b),n in sizes.items()},'n_items':len(items),'n_shared':len(shared),'rows_each':{k:len(v) for k,v in sheets.items()},'seed':SEED,'time':datetime.datetime.now().isoformat(timespec='minutes')},open(OUT+'sampling_summary.json','w'),indent=1)
print(sizes, len(items), {k:len(v) for k,v in sheets.items()})
