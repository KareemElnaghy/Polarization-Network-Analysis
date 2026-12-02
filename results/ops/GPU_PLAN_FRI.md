# Friday GPU plan (STUB, 2 Dec 22:10; the plan itself is due Thu 3 Dec 20:00)

## Standing constraints (user, 2 Dec)
- The vLLM environments (`~/vllm-env` on the 4080 and `/home/ubuntu/vllm-env` in WSL on the 3090) are used AS-IS for the Friday sentiment run: no installs, no upgrades.
  They are not touched before the Fri 04:57 cutoff (labelling runs on them).
- Disclosure: on Wed 2 Dec evening, before this instruction, those interpreters were run once on each machine: CPU-mode equivalence tests of `GPU_FRI/infer_gpu.py` on the 3090 (no GPU use), and `torch.cuda.is_available()` /
  version checks on both machines. Nothing was installed or changed. No further use until after the cutoff.
- Detoxify comes from a copy of its package folder (`D:\SNA_final\gpu_test\pylib`), added through PYTHONPATH; nothing is installed into the environments.
- GPU-hours anywhere in this plan are ESTIMATES unless measured and labelled "measured".
- No quantization. Hard stop for new GPU analysis Sat 18:00.
