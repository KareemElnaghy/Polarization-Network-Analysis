cd /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/results/postfreeze_summaries/GPU_FRI
export INFER_DEVICE=cuda HFCACHE=/mnt/d/SNA_gt/hf_cache PYTHONPATH=/mnt/d/SNA_final/gpu_test/pylib
export STOP_GPU=/mnt/d/SNA_final/_jobs/STOP_GPU
mkdir -p /mnt/d/SNA_final/_jobs
python_run() { :; }; /home/ubuntu/vllm-env/bin/python gpu_runner.py roberta 20pct 0 1 >> /mnt/d/SNA_final/_jobs/roberta20_gpu.log 2>&1
