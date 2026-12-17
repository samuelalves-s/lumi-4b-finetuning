# lumi-4b-finetuning

Fine-tuning do **Lumi-4B** (`ceia-research/lumi-4b`) para responder perguntas em português sobre documentos regulatórios da **ANEEL** e normas técnicas da **CEMIG**, na Competição de Fine-Tuning do Grupo de Estudos de NLP da UFG. Métrica: Token F1 (60%) + banca técnica (40%).

## Comece aqui

1. Leia o [CONTRIBUTING.md](CONTRIBUTING.md): o que o regulamento proíbe, branches, como testar e critérios para entrar na `main`.
2. O regulamento completo está em [Regulamento_Competicao_Fine_Tuning.pdf](Regulamento_Competicao_Fine_Tuning.pdf).
3. As tarefas estão nas [issues](https://github.com/samuelalves-s/lumi-4b-finetuning/issues), organizadas por fase (milestones).

## Dados

Os dados brutos não são versionados. Para baixar (precisa de credenciais do Kaggle):

```bash
pip install kagglehub
python -c "import kagglehub; print(kagglehub.competition_download('competicao-de-fine-tuning-de-nlp'))"
```

Eles ficam em `~/.cache/kagglehub/competitions/competicao-de-fine-tuning-de-nlp/`, com as pastas `aneel/` e `cemig/`, o `test.csv` (perguntas de exemplo) e o `sample_submission.csv`.

### Levantamento dos dados

O levantamento está em [docs/dados/](docs/dados/) ([ANEEL](docs/dados/aneel.md), [CEMIG](docs/dados/cemig.md)). Para regenerar o inventário por arquivo:

```bash
pip install pymupdf python-docx
python scripts/inventario.py aneel   # gera docs/dados/inventario_aneel.csv e imprime o resumo
python scripts/inventario.py cemig   # idem para a CEMIG (alguns minutos, por causa da detecção de tabelas)
```

## Estrutura

- `scripts/`: scripts de preparação dos dados
- `docs/`: documentação da equipe (levantamento dos dados, decisões)
- `train.py`, `infer.py`, `submit.ipynb`, `src/`: pipeline herdado do exemplo LMSYS (classificação), a ser adaptado
- `slurm/`, `spark.sh`: treino no cluster DGX Spark
