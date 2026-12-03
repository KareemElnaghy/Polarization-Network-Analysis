"""Friday GPU runner (UNTESTED ON GPU: no GPU use before the Fri 04:57 cutoff; CPU equivalence of infer_gpu.py is tested). Scores the SAME chunk files the sentiment chain writes
(D:\SNA_final... work/in/{size}/{week}/c*.jsonl) and writes to the SAME out paths (out/{model}/{size}/{week}/c*.csv), skipping outputs that exist, so CPU and GPU results are interchangeable and a restart resumes.
usage (WSL on the 3090, vllm-env python): INFER_DEVICE=cuda HFCACHE=<cache> PYTHONPATH=/mnt/d/SNA_final/gpu_test/pylib python gpu_runner.py <model> <size> <part> <nparts> [weeks...]
model = cardiffnlp roberta name or the toxicity name exactly as the chain passes it; part/nparts split the week list between the two GPUs. Stops on file STOP_GPU or after Sat 18:00."""
import glob, os, subprocess, sys, time
from pathlib import Path
WK = Path(os.environ.get("SENT_WK", "/mnt/d/sentiment_B_e298552ea126/work")); INFER = os.environ.get("INFER_GPU", str(Path(__file__).with_name("infer_gpu.py")))
model, size, part, nparts = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
weeks = sys.argv[5:] or sorted(p.name for p in (WK / "in" / size).iterdir())
weeks = [w for i, w in enumerate(weeks) if i % nparts == part]
STOP = Path(os.environ.get("STOP_GPU", "/mnt/d/SNA_final/_jobs/STOP_GPU")); END = time.mktime(time.strptime("2026-12-05 18:00", "%Y-%m-%d %H:%M"))
for w in weeks:
    for c in sorted(glob.glob(str(WK / f"in/{size}/{w}/c*.jsonl"))):
        o = WK / f"out/{model}/{size}/{w}/{Path(c).stem}.csv"
        if o.exists(): continue
        if STOP.exists() or time.time() > END: print("stopped"); sys.exit(0)
        o.parent.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, INFER_DEVICE="cuda", TOK_BUDGET=os.environ.get("TOK_BUDGET", "65536"), MAXB=os.environ.get("MAXB", "512"))
        r = subprocess.run([sys.executable, INFER, model, "128", "0", "1", "score", c, str(o)], env=env)
        print(w, Path(c).name, r.returncode, flush=True)
