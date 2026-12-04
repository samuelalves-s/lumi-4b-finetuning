#!/bin/bash
# Roda DENTRO do container (chamado pelo setup-venv.sbatch).
set -euo pipefail
unset RANK LOCAL_RANK WORLD_SIZE MASTER_ADDR MASTER_PORT
# PYTHONNOUSERSITE: ignora ~/.local (tem um transformers 5.20.1 lá que vaza para o venv)
export PYTHONNOUSERSITE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
[ -x "$VENV/bin/python" ] || python -m venv --system-site-packages "$VENV"
source "$VENV/bin/activate"

# Trava os pacotes da imagem (torch build NVIDIA aarch64/GB10 não pode ser reinstalado).
python - > "$VENV/constraints-imagem.txt" <<'P'
from importlib.metadata import version, PackageNotFoundError
for p in ("torch", "torchvision", "torchaudio", "triton", "numpy", "pillow"):
    try: print(f"{p}=={version(p)}")
    except PackageNotFoundError: pass
P
cat "$VENV/constraints-imagem.txt"

# Mesmas versões do venv ft do fce-safeai (testadas nesta imagem) + o que este projeto usa.
pip install -c "$VENV/constraints-imagem.txt" \
  transformers==5.18.0 peft==0.21.1 accelerate==1.15.0 tokenizers==0.23.1 \
  huggingface_hub==1.33.0 safetensors==0.8.0 \
  pandas scikit-learn sentencepiece "protobuf>=7.36.1" tqdm
# protobuf>=7.36.1: o sentencepiece atual foi gerado com protobuf 7.36; com o 6.x da imagem
# o tokenizer do DeBERTa-v3 nao carrega (cai no fallback do tiktoken e quebra)
pip freeze > "$VENV/freeze.txt"

python - <<'P'
import torch, transformers, peft
from transformers import AutoTokenizer, AutoModelForSequenceClassification
print("torch", torch.__version__, "| transformers", transformers.__version__, "| peft", peft.__version__)
assert torch.cuda.is_available(), "sem CUDA"
print("GPU:", torch.cuda.get_device_name(0))
import sys; assert not any(".local" in p for p in sys.path), "~/.local no sys.path"
tok = AutoTokenizer.from_pretrained("microsoft/deberta-v3-base")
m = AutoModelForSequenceClassification.from_pretrained("microsoft/deberta-v3-base", num_labels=3).cuda()
x = tok(["teste rapido"], return_tensors="pt").to("cuda")
with torch.autocast("cuda", dtype=torch.bfloat16):
    print("logits:", m(**x).logits.float().tolist())
P
echo "== venv pronto em $VENV"
