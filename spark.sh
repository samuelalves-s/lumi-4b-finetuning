#!/bin/bash
# Atalhos para o cluster DGX Spark. Rode do seu Mac, de dentro desta pasta:
#
#   ./spark.sh push                      envia código + CSVs para o cluster
#   ./spark.sh setup                     cria o venv (uma vez só)
#   ./spark.sh train [nome]              envia o código e submete um treino
#                                        (hiperparâmetros: topo do train.py)
#   ./spark.sh status                    seus jobs na fila
#   ./spark.sh log [JOBID]               acompanha o log (o último job, se omitir)
#   ./spark.sh runs                      lista os treinos terminados em outputs/
#   ./spark.sh pull NOME-JOBID           traz os pesos desse treino para ./weights
#   ./spark.sh ssh                       abre um terminal no login do cluster
set -euo pipefail
HOST=${SPARK_HOST:-user_samuelschencknecht@10.100.20.210}
PORT=${SPARK_PORT:-2222}
REMOTO=${SPARK_DIR:-/beegfs/home/user_samuelschencknecht/kaggle-lmsys}
SSH=(ssh -p "$PORT" -o ServerAliveInterval=15 "$HOST")
cd "$(dirname "$0")"

push() {
  "${SSH[@]}" "mkdir -p $REMOTO/logs $REMOTO/outputs"
  # tar via ssh (não depende de rsync no cluster); manda só o necessário
  COPYFILE_DISABLE=1 tar --no-xattrs -cf - --exclude='__pycache__' --exclude='.DS_Store' \
      train.py infer.py src slurm train.csv test.csv sample_submission.csv \
    | "${SSH[@]}" "tar -xf - -C $REMOTO"
  echo "código enviado para $REMOTO"
}

cmd=${1:-help}; shift || true
case "$cmd" in
  push)   push ;;
  setup)  push; "${SSH[@]}" "cd $REMOTO && sbatch slurm/setup-venv.sbatch" ;;
  train)  push; "${SSH[@]}" "cd $REMOTO && sbatch --job-name=${1:-lmsys-train} slurm/train.sbatch" ;;
  status) "${SSH[@]}" 'squeue -u $USER; echo; sacct -u $USER -S now-2days --format=JobID%10,JobName%20,State%12,Elapsed,ExitCode | grep -v "\." ' ;;
  log)    if [ -n "${1:-}" ]; then f="$REMOTO/logs/*-$1.out"; else f="\$(ls -t $REMOTO/logs/*.out | head -1)"; fi
          "${SSH[@]}" "echo == $f; tail -n 50 -f $f" ;;
  runs)   "${SSH[@]}" "cd $REMOTO/outputs && for d in */; do echo \"\$d  \$(ls \$d | grep fold | tr '\n' ' ')\"; done" ;;
  pull)   [ -n "${1:-}" ] || { echo "uso: ./spark.sh pull NOME-JOBID  (veja ./spark.sh runs)"; exit 2; }
          rm -rf weights.novo && mkdir weights.novo
          "${SSH[@]}" "tar -cf - -C $REMOTO/outputs/$1 ." | tar -xf - -C weights.novo
          rm -rf weights.anterior; [ -d weights ] && mv weights weights.anterior
          mv weights.novo weights
          echo "pesos de $1 em ./weights (os antigos ficaram em ./weights.anterior)"; ls weights ;;
  ssh)    exec "${SSH[@]}" -t "cd $REMOTO 2>/dev/null; exec bash -l" ;;
  *)      sed -n '2,13p' "$0" ;;
esac
