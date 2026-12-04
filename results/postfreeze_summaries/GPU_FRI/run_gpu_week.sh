cd /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/results/postfreeze_summaries/GPU_FRI
export INFER_DEVICE=cuda HFCACHE=/mnt/d/SNA_gt/hf_cache PYTHONPATH=/mnt/d/SNA_final/gpu_test/pylib
export STOP_GPU=/mnt/d/SNA_final/_jobs/STOP_GPU
mkdir -p /mnt/d/SNA_final/_jobs
time /home/ubuntu/vllm-env/bin/python gpu_runner.py roberta 20pct 0 1 2015-12-28 2>&1 | tail -15
