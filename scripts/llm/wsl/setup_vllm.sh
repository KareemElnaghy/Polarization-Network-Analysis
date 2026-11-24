#!/bin/sh
# Sets up vLLM inside WSL2 (Ubuntu) without root: uv (checksum-verified) -> venv -> vllm -> Qwen/Qwen3.5-9B weights on the Linux disk (NOT /mnt/c).
# usage (from Windows): wsl.exe -e sh /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/llm/wsl/setup_vllm.sh > vllm_setup.log
set -e
cd "$HOME"
mkdir -p uvbin models
if [ ! -x uvbin/uv ]; then
  TAG=$(curl -s https://api.github.com/repos/astral-sh/uv/releases/latest | grep -m1 '"tag_name"' | cut -d'"' -f4)
  echo "uv $TAG"
  curl -sL -o uv.tar.gz "https://github.com/astral-sh/uv/releases/download/$TAG/uv-x86_64-unknown-linux-gnu.tar.gz"
  curl -sL -o uv.sha "https://github.com/astral-sh/uv/releases/download/$TAG/uv-x86_64-unknown-linux-gnu.tar.gz.sha256"
  EXP=$(cut -d' ' -f1 uv.sha); GOT=$(sha256sum uv.tar.gz | cut -d' ' -f1)
  [ "$EXP" = "$GOT" ] || { echo "UV CHECKSUM MISMATCH $EXP $GOT"; exit 1; }
  tar -xzf uv.tar.gz -C uvbin --strip-components=1
fi
export PATH="$HOME/uvbin:$PATH"
[ -d vllm_env ] || uv venv vllm_env --python 3.12
. vllm_env/bin/activate
uv pip install vllm --torch-backend=auto
python -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.cuda.is_available())"
(hf download Qwen/Qwen3.5-9B --local-dir "$HOME/models/Qwen3.5-9B") || huggingface-cli download Qwen/Qwen3.5-9B --local-dir "$HOME/models/Qwen3.5-9B"
echo SETUP_DONE
