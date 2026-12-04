# lumi-4b-finetuning

Pipeline de fine-tuning para a competição Kaggle [LLM Classification Finetuning](https://www.kaggle.com/competitions/llm-classification-finetuning): prever a preferência humana (A vence / B vence / empate) em batalhas do Chatbot Arena. Métrica: log loss.

## Estrutura

- `train.py`: treino K-fold (hiperparâmetros no topo do arquivo)
- `infer.py`: inferência com ensemble de folds + TTA (troca A↔B)
- `submit.ipynb`: notebook de submissão offline no Kaggle
- `src/`: dataset, modelo (LoRA) e métricas
- `slurm/`, `spark.sh`: treino no cluster DGX Spark

## Como contribuir

Leia o [CONTRIBUTING.md](CONTRIBUTING.md): regulamento, branches, como testar e critérios para entrar na `main`.

## Dados

Os CSVs não são versionados. Para baixar:

```bash
kaggle competitions download -c llm-classification-finetuning
unzip llm-classification-finetuning.zip
```
