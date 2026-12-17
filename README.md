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

## Pipeline

Cada etapa roda com um comando e lê suas escolhas de um arquivo YAML em `configs/`. Nada de caminho ou parâmetro fixo no código.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                                   # testes

python -m lumi texto --config configs/texto/v0.yaml      # gera data/texto/v0/
```

- **Saída:** `data/<etapa>/<versão>/`, onde a versão é o nome da config (`v0.yaml` → `v0/`). Cada saída guarda a `config.yaml` usada e um `proveniencia.json` (commit, data, comando).
- **Variação:** copie a config (ex.: `configs/texto/v1.yaml`), mude o que quiser e rode. Uma saída existente nunca é sobrescrita sem `--sobrescrever`, e uma execução que falha não apaga a saída anterior.
- **Estratégia nova:** crie um método em `src/lumi/<etapa>/<metodo>.py` com `executar(config, saida)`, registre o nome em `METODOS` no `__init__.py` da etapa e aponte `metodo:` na config.
- Design: [docs/superpowers/specs/2026-12-17-estrutura-pipeline-v0-design.md](docs/superpowers/specs/2026-12-17-estrutura-pipeline-v0-design.md).

### Etapas disponíveis

| Etapa | Método | Saída |
|---|---|---|
| `texto` | `limpeza_minima`: `corpo` dos JSON da ANEEL + MD da CEMIG, sem links, rodapés, placeholders de imagem e linhas repetidas; tabelas HTML → Markdown; trechos por seção | `data/texto/<versão>/trechos.jsonl` + `estatisticas.json` |

## Estrutura

- `src/lumi/`: código do pipeline (uma pasta por etapa, um arquivo por método; `comum/` com utilitários)
- `configs/`: configurações de cada etapa (o que se altera mora aqui)
- `data/`: saídas versionadas das etapas de dados
- `tests/`: testes (`pytest`)
- `scripts/`: utilitários fora do pipeline (ex.: `inventario.py`)
- `docs/`: documentação da equipe (levantamento dos dados, design, planos)
- `legado/`: código da competição LMSYS (classificação), mantido como referência
- `slurm/`, `spark.sh`: treino no cluster DGX Spark. **Ainda apontam para o código LMSYS** (`train.py` agora está em `legado/`); serão adaptados quando o pipeline chegar na etapa de treino.
