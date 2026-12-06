import sqlite3, json, glob, os, pandas as pd, numpy as np
os.chdir(os.path.expanduser('~/sna_final/misc_join'))
wl=pd.read_parquet('a20_worklist_index.parquet')
c=sqlite3.connect('file:pipelineA_20pct_partial_20261203_173503.sqlite?mode=ro',uri=True)
lab={}
for call in ['A1','A2','A3']:
    q=c.execute("select h,fields from labels where call=? and ok=1",(call,)).fetchall()
    lab[call]=pd.DataFrame(q,columns=['h','f'])
    print(call,len(q),flush=True)
for k in ['A1','A2']:
    lab[k]['stance']=[json.loads(f).get('stance') for f in lab[k].f]
a1=lab['A1'].drop_duplicates('h').set_index('h').stance
a2=lab['A2'].drop_duplicates('h').set_index('h').stance
a3h=set(lab['A3'].h)
wl['has_a1']=wl.h.isin(a1.index); wl['has_a2']=wl.h.isin(a2.index); wl['has_a3']=wl.h.isin(a3h)
wl['a2side']=wl.h.map(a2).isin(['democratic','republican'])
rows=[]; ures=[]
for f in sorted(glob.glob('full_replies_*.parquet')):
    wk=f[13:23]
    b=pd.read_parquet(f); w=wl[wl.week==wk]
    bc=set(b.comment_id); edge=w[w.role=='edge']
    # A-labelled comments (A1 ok) whose id is in B full week
    a_lab=w[w.has_a1]
    inb=a_lab.comment_id.isin(bc)
    a2l=w[w.has_a2]
    # users
    src=b.set_index('comment_id').source
    a2s=a2l[a2l.comment_id.isin(bc)].assign(user=lambda d:d.comment_id.map(src))
    a2s=a2s[a2s.a2side]
    a2s['st']=a2s.h.map(a2)
    a1s=a_lab[inb].assign(user=lambda d:d.comment_id.map(src))
    users_b=set(b.source)|set(b.target); srcs=set(b.source)
    rows.append(dict(week=wk,b_replies=len(b),b_users=len(users_b),b_sources=len(srcs),
      a20_wl=len(w),a20_edge=len(edge),a20_labelled_A1=len(a_lab),
      a20_edge_in_B=int(edge.comment_id.isin(bc).sum()),a20_lab_in_B=int(inb.sum()),
      b_replies_in_a20_wl=int(b.comment_id.isin(set(w.comment_id)).sum()),
      b_replies_with_A1=int(b.comment_id.isin(set(a_lab.comment_id)).sum()),
      b_replies_with_A3=int(b.comment_id.isin(set(w[w.has_a3].comment_id)).sum()),
      a2_comments=len(a2l),a2_side_in_B=len(a2s),
      users_with_a1=a1s.user.nunique(),users_with_a2side=a2s.user.nunique(),
      a_users_in_B_graph=a1s.user.isin(users_b).sum()))
r=pd.DataFrame(rows); r.to_csv('join_by_week.csv',index=False)
print(r.to_string())
s=r.drop(columns='week').sum()
print(s.to_string())
