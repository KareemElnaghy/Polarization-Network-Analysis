# post-freeze, exploratory. Windows (3090 host) watchdog. Logs health every 5 min to D:\SNA_final\reports\health.csv (also the 4080 row),
# suspends the newest registered job on a limit breach, resumes 15 min after all limits are back.
# Touches only pids listed in D:\SNA_final\_jobs\<name>.pid. Never labelling, vLLM or the sentiment-B job.
import os, time, json, glob, ctypes, ctypes.wintypes as W, subprocess, statistics, shutil, datetime
J=r'D:\SNA_final\_jobs'; ST=J+r'\state_win.json'; CSV=r'D:\SNA_final\reports\health.csv'; SLOG=r'D:\SNA_final\reports\SCHEDULER_LOG.md'
BST=r'C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis\results\labelling_v3\status_B_full.json'
NC=os.cpu_count(); PERIOD=300
k32=ctypes.windll.kernel32; nt=ctypes.windll.ntdll
def now(): return datetime.datetime.now().strftime('%F %T')
def slog(m): open(SLOG,'a').write(f'- {now()} watchdog(win): {m}\n')
class ST_(ctypes.Structure): _fields_=[('l',W.DWORD),('h',W.DWORD)]
def ft(s): return (s.h<<32)|s.l
def cpu_pct():
    a=[ST_(),ST_(),ST_()]; k32.GetSystemTimes(*[ctypes.byref(x) for x in a]); t0=[ft(x) for x in a]; time.sleep(5)
    b=[ST_(),ST_(),ST_()]; k32.GetSystemTimes(*[ctypes.byref(x) for x in b]); t1=[ft(x) for x in b]
    idle=t1[0]-t0[0]; tot=(t1[1]-t0[1])+(t1[2]-t0[2]); return 100*(1-idle/tot) if tot else 0
class MEM(ctypes.Structure): _fields_=[('len',W.DWORD),('load',W.DWORD),('tp',ctypes.c_uint64),('ap',ctypes.c_uint64),('tpf',ctypes.c_uint64),('apf',ctypes.c_uint64),('tv',ctypes.c_uint64),('av',ctypes.c_uint64),('ev',ctypes.c_uint64)]
def ram_free():
    m=MEM(); m.len=ctypes.sizeof(m); k32.GlobalMemoryStatusEx(ctypes.byref(m)); return 100*m.ap/m.tp
class PE(ctypes.Structure): _fields_=[('size',W.DWORD),('u',W.DWORD),('pid',W.DWORD),('hp',ctypes.c_void_p),('m',W.DWORD),('th',W.DWORD),('ppid',W.DWORD),('pc',ctypes.c_long),('fl',W.DWORD),('exe',ctypes.c_char*260)]
def table():
    s=k32.CreateToolhelp32Snapshot(2,0); e=PE(); e.size=ctypes.sizeof(e); r={}
    ok=k32.Process32First(s,ctypes.byref(e))
    while ok: r[e.pid]=e.ppid; ok=k32.Process32Next(s,ctypes.byref(e))
    k32.CloseHandle(s); return r
def tree(pid):
    t=table(); out=[pid]; i=0
    while i<len(out): out+=[p for p,pp in t.items() if pp==out[i] and p not in out]; i+=1
    return out
def alive(pid): return pid in table()
def op(pid,suspend):
    for p in tree(pid):
        h=k32.OpenProcess(0x800,False,p)   # PROCESS_SUSPEND_RESUME
        if h: (nt.NtSuspendProcess if suspend else nt.NtResumeProcess)(h); k32.CloseHandle(h)
def jobs():
    r=[]
    for f in glob.glob(J+r'\*.pid'):
        try:
            pid=int(open(f).read().split()[0])
            if alive(pid): r.append((os.path.getmtime(f),os.path.basename(f)[:-4],pid))
        except Exception: pass
    return sorted(r)
def gpu():
    try: return float(subprocess.run(['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader'],capture_output=True,text=True,timeout=20).stdout.split()[0])
    except Exception: return None
def brate():
    try: return float(json.load(open(BST))['calls_per_s_10min'])
    except Exception: return None
def pull4080():
    try:
        r=subprocess.run(['ssh','-o','ConnectTimeout=15','sna-ubuntu','tail -n1 ~/sna_final/reports/health_4080.csv'],capture_output=True,text=True,timeout=40).stdout.strip()
        return r
    except Exception: return None
try: state=json.load(open(ST))
except Exception: state={'paused':[],'ok_since':None,'low':0}
hist=[]; slog(f'started, ncpu={NC}')
while True:
    cpu=cpu_pct(); freepct=ram_free(); c=shutil.disk_usage('C:/').free/2**30; d=shutil.disk_usage('D:/').free/2**30
    g=gpu(); br=brate()
    base=statistics.median(hist[-36:]) if len(hist)>=12 else None
    low=(br is not None and base and br<0.95*base); state['low']=state.get('low',0)+1 if low else 0
    if br is not None: hist.append(br)
    reasons=[]
    if cpu>75: reasons.append(f'cpu {cpu:.0f}%')
    if freepct<20: reasons.append(f'ram free {freepct:.0f}%')
    if g and g>83: reasons.append(f'gpu {g}C')
    if c<22: reasons.append(f'C: {c:.0f}GB')
    if d<30: reasons.append(f'D_LOW {d:.0f}GB')
    if d<10: reasons.append(f'D: {d:.0f}GB')
    if state['low']>=2: reasons.append(f'B throughput {br:.1f} < 95% of {base:.1f}')
    flag=J+'\D_LOW'; alert='D:\SNA_final\reports\ALERT_D_LOW.txt'
    if d<30:
        if not os.path.exists(flag):
            open(flag,'w').write(f'{now()} D: {d:.1f} GB free\n')
            old=open(alert).read() if os.path.exists(alert) else ''
            open(alert,'w').write(f'{now()} D: has {d:.1f} GB free (<30). Jobs must stop writing to D:. Nothing is deleted or moved by the watchdog.\n'+old)
            slog(f'D_LOW flag set, D: {d:.1f} GB')
    elif os.path.exists(flag) and d>=35:
        os.remove(flag); slog(f'D_LOW flag cleared, D: {d:.1f} GB')
    js=jobs(); paused=[p for p in state['paused'] if alive(p[1])]
    if reasons:
        state['ok_since']=None
        running=[j for j in js if j[2] not in [p[1] for p in paused]]
        if running:
            t,n,pid=running[-1]; op(pid,True); paused.append([n,pid]); slog(f'PAUSED {n} pid {pid}: {"; ".join(reasons)}')
    else:
        if state.get('ok_since') is None: state['ok_since']=time.time()
        elif paused and time.time()-state['ok_since']>=900:
            n,pid=paused.pop(); op(pid,False); state['ok_since']=time.time(); slog(f'RESUMED {n} pid {pid}')
    state['paused']=paused; json.dump(state,open(ST,'w'))
    new=not os.path.exists(CSV)
    with open(CSV,'a') as f:
        if new: f.write('time,machine,load5_or_cpu_pct,ncpu,ram_free_pct,disk_free_gb,cpu_temp,gpu_temp,lab_calls_per_s,jobs_running,jobs_paused,reasons\n')
        f.write(f'{now()},3090host,{cpu:.0f}%,{NC},{freepct:.0f},C:{c:.0f}/D:{d:.1f},NA,{g},{br},{len(js)},{len(paused)},"{"; ".join(reasons)}"\n')
        r=pull4080()
        if r and not r.startswith('time'): f.write(r+'\n')
    time.sleep(PERIOD-5)
