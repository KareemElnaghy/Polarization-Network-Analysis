# alert rule for one canary output: unparsed answers, clear drift from the quant check, or lower hand-label accuracy
import re,sys
bad=[]
floor={('A1','stance'):(90,57),('A1','affect'):(95,85),('A3','agreement'):(94,64),('B','agreement'):(95,52)}
for l in sys.stdin:
    m=re.match(r'(A|B) (\S+)\s+(\S+)\s+hand ([\d.]*)% .*vs quant-check ([\d.]+)%.*bad (\d+)',l)
    if not m: continue
    _,c,f,h,v,n=m.groups(); fv,fh=floor.get((c,f),(95,0))
    if int(n) or float(v)<fv or (h and float(h)<fh): bad.append(l.strip())
if bad: print("\n".join(bad)); sys.exit(1)
