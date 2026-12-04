#!/bin/bash
# Cria $BASE/venvs/kaggle dentro do container (UMA vez só). Da pasta do projeto no cluster:
#   sbatch slurm/setup-venv.sbatch
# Usa a mesma imagem NGC PyTorch do fce-safeai ($BASE/images/pytorch.sqsh). O torch vem da imagem.
#SBATCH --job-name=kaggle-setup
#SBATCH --account=default
#SBATCH --partition=hpc-spark-45
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:45:00
#SBATCH -o logs/%x-%j.out
#SBATCH -e logs/%x-%j.err

set -euo pipefail
BASE=${FCE_BASE:-/beegfs/home/$USER}
IMAGEM=${IMAGEM:-$BASE/images/pytorch.sqsh}
export VENV=${VENV:-$BASE/venvs/kaggle} HF_HOME=$BASE/hf-cache
[ -f "$IMAGEM" ] || { echo "PARE: imagem nao encontrada: $IMAGEM"; exit 2; }

echo "host=$(hostname) inicio=$(date)"
srun --container-image="$IMAGEM" --container-mounts="$BASE:$BASE" \
     bash "${SLURM_SUBMIT_DIR:-$(pwd)}/slurm/setup-venv.sh"
echo "fim=$(date)"
