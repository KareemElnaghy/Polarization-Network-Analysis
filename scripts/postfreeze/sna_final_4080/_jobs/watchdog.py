#!/usr/bin/env python3
# post-freeze, exploratory. 4080 watchdog: logs health every 5 min, SIGSTOPs the newest registered SNA_final job on a limit breach,
# resumes 15 min after all limits are back. Touches only pids registered in ~/sna_final/_jobs/<name>.pid. Never labelling/vLLM/sentiment-B.
import os, time, json, glob, signal, subprocess, statistics, shutil, datetime, sys
H=os.path.expanduser('~/sna_final'); J=H+'/_jobs'; ST=J+'/state.json'; CSV=H+'/reports/health_4080.csv'; LOG=H+'/reports/scheduler_4080.log'
NC=os.cpu_count(); PERIOD=300
def now(): return datetime.datetime.now().strftime('%F %T')
def log(m):
    open(LOG,'a').write(f'{now()} {m}\n')
def rd(p):
    try: return open(p).read()
    except Exception: return ''
def temps():
    cpu=None
    for h in glob.glob('/sys/class/hwmon/hwmon*'):
        if rd(h+'/name').strip()=='coretemp':
            v=[int(rd(f))/1000 for f in glob.glob(h+'/temp*_input') if rd(f).strip()]
            if v: cpu=max(v)
    try: gpu=float(subprocess.run(['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader'],capture_output=True,text=True,timeout=20).stdout.split()[0])
    except Exception: gpu=None
    return cpu,gpu
def a_rate():
    try:
        d=json.load(open(os.path.expanduser('~/labelling_v3/status_A_full_20pct.json')))
        c=d.get('calls_per_s_10min'); return sum(c.values()) if isinstance(c,dict) else float(c)
    except Exception: return None
def children(pid):
    kids={}
    for p in glob.glob('/proc/[0-9]*/stat'):
        try:
            s=rd(p); pp=int(s.rsplit(')',1)[1].split()[1]); kids.setdefault(pp,[]).append(int(p.split('/')[2]))
        except Exception: pass
    out=[pid]; i=0
    while i<len(out): out+=kids.get(out[i],[]); i+=1
    return out
def alive(pid): return os.path.exists(f'/proc/{pid}')
def jobs():
    r=[]
    for f in glob.glob(J+'/*.pid'):
        try:
            pid=int(rd(f).split()[0])
            if alive(pid): r.append((os.path.getmtime(f),os.path.basename(f)[:-4],pid))
        except Exception: pass
    return sorted(r)
def load_state():
    try: return json.load(open(ST))
    except Exception: return {'paused':[], 'ok_since':None, 'low':0}
def sig(pid,s):
    for p in children(pid):
        try: os.kill(p,s)
        except Exception: pass
hist=[]
state=load_state()
log(f'watchdog start, nproc={NC}')
while True:
    la=float(rd('/proc/loadavg').split()[1])  # 5-min load average
    mem={l.split(':')[0]:int(l.split()[1]) for l in rd('/proc/meminfo').splitlines() if l.split()[0].rstrip(':') in('MemTotal:','MemAvailable:')} if False else None
    mi=dict((l.split(':')[0],int(l.split()[1])) for l in rd('/proc/meminfo').splitlines())
    freepct=100*mi['MemAvailable']/mi['MemTotal']
    dfree=shutil.disk_usage('/').free/2**30
    cpu,gpu=temps(); ar=a_rate()
    base=statistics.median(hist[-36:]) if len(hist)>=12 else None
    low = (ar is not None and base and ar<0.95*base)
    state['low']=state.get('low',0)+1 if low else 0
    if ar is not None: hist.append(ar)
    reasons=[]
    if la>0.75*NC: reasons.append(f'load {la:.1f}>{0.75*NC:.0f}')
    if freepct<20: reasons.append(f'ram free {freepct:.0f}%')
    if cpu and cpu>85: reasons.append(f'cpu {cpu}C')
    if gpu and gpu>83: reasons.append(f'gpu {gpu}C')
    if dfree<50: reasons.append(f'disk {dfree:.0f}GB')
    if state['low']>=2: reasons.append(f'A throughput {ar:.1f} < 95% of {base:.1f}')
    js=jobs(); paused=[p for p in state['paused'] if alive(p[1])]
    state['paused']=paused
    if reasons:
        state['ok_since']=None
        running=[j for j in js if j[2] not in [p[1] for p in paused]]
        if running:
            t,n,pid=running[-1]; sig(pid,signal.SIGSTOP); paused.append([n,pid]); log(f'PAUSED {n} pid {pid}: {"; ".join(reasons)}')
    else:
        if state.get('ok_since') is None: state['ok_since']=time.time()
        elif paused and time.time()-state['ok_since']>=900:
            n,pid=paused.pop(); sig(pid,signal.SIGCONT); state['ok_since']=time.time(); log(f'RESUMED {n} pid {pid}')
    state['paused']=paused
    json.dump(state,open(ST,'w'))
    new=not os.path.exists(CSV)
    with open(CSV,'a') as f:
        if new: f.write('time,machine,load5,ncpu,ram_free_pct,disk_free_gb,cpu_temp,gpu_temp,lab_calls_per_s,jobs_running,jobs_paused,reasons\n')
        f.write(f'{now()},4080,{la:.1f},{NC},{freepct:.0f},{dfree:.0f},{cpu},{gpu},{ar},{len(js)},{len(paused)},"{"; ".join(reasons)}"\n')
    time.sleep(PERIOD)
