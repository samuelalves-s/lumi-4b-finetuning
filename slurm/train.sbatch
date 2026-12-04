#!/bin/bash
# Treino do DeBERTa-v3 + LoRA (LMSYS Kaggle) no DGX Spark. Da pasta do projeto no cluster:
#
#   sbatch slurm/train.sbatch
#   sbatch --job-name=lr1e-4 slurm/train.sbatch      # nome do experimento aparece na pasta de saída
#
# Hiperparâmetros: edite o topo do train.py (o mesmo arquivo que vai para o Kaggle).
# Os pesos saem em outputs/<jobname>-<jobid>/deberta_fold_X (cada job na sua pasta).
#SBATCH --job-name=lmsys-train
#SBATCH --account=default
#SBATCH --partition=hpc-spark-45
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH -o logs/%x-%j.out
#SBATCH -e logs/%x-%j.err

set -euo pipefail
BASE=${FCE_BASE:-/beegfs/home/$USER}
PROJETO=${SLURM_SUBMIT_DIR:-$(pwd)}
IMAGEM=${IMAGEM:-$BASE/images/pytorch.sqsh}
VENV=${VENV:-$BASE/venvs/kaggle}
SAIDA=${SAIDA:-outputs/${SLURM_JOB_NAME}-${SLURM_JOB_ID}}

[ -f "$PROJETO/train.py" ] || { echo "PARE: rode o sbatch de dentro da pasta do projeto"; exit 2; }
[ -f "$PROJETO/train.csv" ] || { echo "PARE: train.csv nao esta em $PROJETO"; exit 2; }
[ -x "$VENV/bin/python" ] || { echo "PARE: venv nao existe. Rode antes: sbatch slurm/setup-venv.sbatch"; exit 2; }

export HF_HOME=$BASE/hf-cache PYTHONNOUSERSITE=1 PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
if [ -f "$BASE/.hf_token" ]; then export HF_TOKEN="$(cat "$BASE/.hf_token")"; fi

echo "host=$(hostname) job=$SLURM_JOB_ID inicio=$(date)"
echo "saida=$SAIDA"
export OUTPUT_DIR="$SAIDA"
# unset: o container exporta RANK/LOCAL_RANK e o torch acha que e treino distribuido (ver fce-safeai)
srun --container-image="$IMAGEM" --container-mounts="$BASE:$BASE" \
  bash -c 'unset RANK LOCAL_RANK WORLD_SIZE MASTER_ADDR MASTER_PORT
           source "$1/bin/activate" && cd "$2" && python train.py' \
  _ "$VENV" "$PROJETO"
echo "fim=$(date) | pesos em $PROJETO/$SAIDA"
