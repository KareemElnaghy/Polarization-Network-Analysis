# Josh 2026-12-02: salvage rows from the corrupt B full store into a new file (read-only on the old one). Run in WSL, nice 19.
import sqlite3, sys, time, json
SRC='/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/data/llm_v3/pipelineB_v2_full.sqlite'
DST='/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/data/llm_v3/pipelineB_v2_full_recovered.sqlite'
LOG='/mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/logs/salvage_b_full.log'
def say(m):
    open(LOG,'a').write(time.strftime('%F %T ')+m+'\n')
s=sqlite3.connect(f'file:{SRC}?mode=ro',uri=True,timeout=60)
d=sqlite3.connect(DST); d.execute('pragma journal_mode=WAL')
ddl=[r for r in s.execute("select type,name,sql from sqlite_master where sql is not null")]
for t,n,sql in ddl:
    if not n.startswith('sqlite_'): d.execute(sql)
d.commit()
d.execute(f"attach database 'file:{SRC}?mode=ro' as o")
lost={}
def copy(tab,a,b,depth=0):
    try:
        d.execute(f'insert or ignore into main.{tab} select * from o.{tab} where rowid between ? and ?',(a,b)); d.commit(); return
    except sqlite3.DatabaseError as e:
        d.rollback()
        if a==b: lost.setdefault(tab,[]).append(a); return
        m=(a+b)//2; copy(tab,a,m,depth+1); copy(tab,m+1,b,depth+1)
for tab in ('extractions','extraction_probs'):
    mx=s.execute(f'select max(rowid) from {tab}').fetchone()[0]; say(f'{tab} max rowid {mx}')
    step=200000
    for a in range(1,mx+1,step):
        copy(tab,a,min(a+step-1,mx)); say(f'{tab} up to {min(a+step-1,mx)} lost so far {len(lost.get(tab,[]))}')
n1=d.execute('select count(*) from main.extractions').fetchone()[0]; n2=d.execute('select count(*) from main.extraction_probs').fetchone()[0]
say(f'DONE extractions {n1} probs {n2} lost {({k:len(v) for k,v in lost.items()})}')
json.dump({k:v[:5000] for k,v in lost.items()},open(LOG+'.lost.json','w'))
d.execute('pragma wal_checkpoint(truncate)'); d.close()
say('quick_check '+str(sqlite3.connect(DST).execute('pragma quick_check').fetchone()))
