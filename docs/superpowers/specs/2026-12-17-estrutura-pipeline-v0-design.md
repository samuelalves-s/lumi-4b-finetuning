# Design: estrutura do repositório e pipeline v0

Data: 2026-12-17 · Status: aprovado (primeira entrega: estrutura + etapa `texto` v0)

## 1. Intenção e porquê

A equipe vai rodar um **ciclo v0 de ponta a ponta**: texto → perguntas e respostas sintéticas → validação → baseline → fine-tuning → avaliação e análise de erros. O objetivo é saber cedo se o fine-tuning melhora o Lumi-4B, antes de investir em parsing sofisticado.

O resultado do primeiro ciclo pode levar a **trocar a estratégia inteira**: outra forma de gerar dados, treino direto no texto, outra técnica de treino. Por isso o repositório precisa:
- ter cada etapa como uma peça separada e substituível;
- não ter parâmetros nem caminhos fixos no código: tudo que se altera fica em configuração;
- tornar cada resultado reproduzível e comparável (critérios da banca: reprodutibilidade 30 pts, dados e validação 25 pts).

A equipe decidiu **começar pelo básico** (Python + YAML, sem orquestrador). O DVC fica para depois, e a estrutura já nasce compatível com ele.

## 2. Objetivos, não-objetivos e anti-objetivos

**Objetivos**
- Etapas independentes, ligadas por arquivos com formato combinado (JSONL).
- Cada etapa escolhe o **método** pela configuração; trocar a estratégia é escrever um método novo e um YAML novo.
- Testar uma variação não exige editar código: copia-se o YAML, muda-se o que quiser e roda-se de novo.
- A avaliação é **fixa** (perfil oficial do regulamento, métrica e validação), para comparar estratégias diferentes de forma justa.
- Toda execução guarda a configuração que a gerou, ao lado da saída.
- A lista de fontes de texto é configurável (ANEEL, CEMIG e, depois, outras fontes em português).

**Não-objetivos (agora)**
- DVC, DagsHub ou qualquer orquestrador. Ficam para uma segunda fase.
- Parsing sofisticado (OCR, imagens, reextração de PDF): só se a análise de erros do v0 pedir.
- Implementar os métodos definitivos de geração de QA e de treino: chegam pelas issues #10–#15; aqui entra só a "tomada" onde eles se encaixam.
- Varreduras automáticas de hiperparâmetros.

**Anti-objetivos** (o design falha se acontecer, mesmo funcionando)
- A avaliação mudar entre experimentos, por exemplo outro perfil de geração ou outra validação, invalidando as comparações.
- Algo do golden set privado entrar em qualquer etapa.
- Uma estratégia nova exigir editar várias etapas ou o código de avaliação.
- Uma execução sobrescrever silenciosamente o resultado de outra.

## 3. Restrições

- **Regulamento:** inferência oficial (greedy, `max_new_tokens=2048`, `enable_thinking=False`, BF16, batch 1, seed 42); proibido usar o golden set; dados de treino e validação versionados ou reconstruíveis; código público e reproduzível.
- **Dados brutos (Kaggle):** baixados via `kagglehub` para `~/.cache/kagglehub/...`. Não vão para o repositório; a etapa de texto lê desse caminho, configurável.
- **Cluster Spark:** Slurm, GPU GB10 (aarch64), execução dentro de container, venv com versões travadas (`slurm/setup-venv.sh`). O código chega via `tar` pelo `spark.sh`.
- **Equipe:** 3 pessoas; nem todas têm acesso à Spark.
- **GitHub:** arquivos de até 100 MB. Dados de treino e validação vão para `data/` e **são versionados no Git** (o `.gitignore` e o CONTRIBUTING já preveem isso). Pesos não vão para o Git.

## 4. Abordagens consideradas

| | Abordagem | Trade-off |
|---|---|---|
| **A** | **YAML + "método" por etapa, em Python simples** ✅ | Simples e fácil de explicar; sem reexecução automática nem versionamento de dados grandes |
| B | A + Hydra | Overrides e varreduras pelo comando; mais uma ferramenta |
| C | DVC orquestrando a estrutura da A, remoto no DagsHub | Versiona dados e pipeline, compara experimentos; curva de aprendizado e atrito com o Slurm |

**Escolhida: A**, para começar rápido. A C foi discutida e escolhida antes (DagsHub como remoto, valor de mercado do DVC); a equipe preferiu adiá-la. Como as etapas já se comunicam por arquivos em pastas fixas, migrar para o DVC depois é escrever o `dvc.yaml` apontando para os mesmos comandos, sem reestruturar o código.

## 5. Desenho

### 5.1 Estrutura de pastas

```
configs/
  texto/v0.yaml          ← uma config por variação de cada etapa
  qa/v0.yaml
  divisao/v0.yaml
  treino/v0.yaml
  avaliacao_oficial.yaml ← perfil oficial de inferência; FIXO
prompts/                 ← prompts de geração (texto puro), referenciados pelas configs
src/lumi/
  __main__.py            ← CLI: python -m lumi <etapa> --config <arquivo>
  texto/   <metodo>.py   ← um arquivo por método
  qa/      <metodo>.py
  divisao/ <metodo>.py
  treino/  <metodo>.py
  avaliacao/             ← inferência com o perfil oficial + métricas (sem métodos trocáveis)
  comum/                 ← leitura e escrita de JSONL, validação dos campos, utilidades
data/                    ← saídas das etapas de dados, versionadas no Git
  texto/<versao>/  qa/<versao>/  divisao/<versao>/
outputs/                 ← treino e avaliação (fora do Git, como hoje)
  <execucao>/            ← config usada, métricas, respostas, adapter
scripts/                 ← utilitários fora do pipeline (ex.: inventario.py)
slurm/, spark.sh         ← execução no cluster (adaptados, ver 5.7)
legado/                  ← código da competição LMSYS (train.py, infer.py, src/ antigos)
```

### 5.2 Etapas

Cada etapa é um comando `python -m lumi <etapa> --config configs/<etapa>/<versao>.yaml`.

| Etapa | Lê | Gera | Onde roda |
|---|---|---|---|
| `texto` | dados brutos do Kaggle (caminho na config) | `data/texto/<versao>/trechos.jsonl` | qualquer máquina |
| `cobertura` | `data/texto/<versao>/` + referência (ver seção 9) | relatório de cobertura | qualquer máquina |
| `qa` | `data/texto/<versao>/` | `data/qa/<versao>/qa.jsonl` | qualquer máquina (pode usar API) |
| `divisao` | `data/qa/<versao>/` | `data/divisao/<versao>/treino.jsonl`, `validacao.jsonl` | qualquer máquina |
| `treino` | `data/divisao/<versao>/treino.jsonl` | `outputs/<execucao>/modelo/` | GPU (Spark) |
| `avaliar` | um modelo (o base ou um treinado) + validação | `outputs/<execucao>/metricas.json` + respostas | GPU (Spark) |

- **Encadeamento:** a config de cada etapa diz qual versão da etapa anterior ela lê. Por exemplo, `configs/qa/v1.yaml` tem `entrada: data/texto/v0`. Assim dá para gerar um QA novo sem refazer o texto.
- **Versão da saída:** é o nome da própria config (`v0`, `v1`, …). Se a pasta de saída já existir, a etapa **para com erro**; para refazer, é preciso usar `--sobrescrever`.
- **Proveniência:** cada pasta de saída recebe uma cópia da config usada e o commit do Git no momento da execução.
- **`cobertura`** é o "atalho" combinado: mede o efeito do texto sem treinar.
- **Baseline:** é o `avaliar` com `modelo: ceia-research/lumi-4b`. Mesmo código e mesmo `configs/avaliacao_oficial.yaml` da avaliação dos modelos treinados.

### 5.3 Métodos trocáveis

- Cada config de etapa trocável tem a chave `metodo`. A CLI importa `src/lumi/<etapa>/<metodo>.py` e chama uma função de interface única, por exemplo `executar(config, saida)`.
- **Estratégia nova** = arquivo de método novo + config nova. Se ela precisar de outra forma de dado (ex.: treino direto no texto, sem QA), a config de `treino` aponta a entrada para `data/texto/<versao>`; as outras etapas não mudam.
- Métodos iniciais:
  - `texto: limpeza_minima` (implementado neste trabalho): `corpo` dos JSON da ANEEL e MD da CEMIG, sem links nem rodapé, tabelas HTML convertidas para Markdown, sem placeholders de imagem nem linhas repetidas. Fontes listadas em `fontes:` na config.
  - `divisao: perguntas_por_trecho` (implementado): para cada trecho, parte das perguntas vai para o treino e outra parte (perguntas diferentes sobre o mesmo trecho) vai para a validação, com semente fixa. **Não** separar por trecho: a tarefa é memorizar o conteúdo, então a validação deve perguntar sobre trechos vistos no treino, com outras perguntas. Controle de vazamento: descartar da validação perguntas quase idênticas a alguma do treino (similaridade de n-gramas acima de um limiar configurável).
  - `qa` e `treino`: apenas a interface e um método de exemplo mínimo que valida o encadeamento. Os métodos reais vêm das issues #10–#15.

### 5.4 Contratos entre etapas (JSONL, uma linha por registro)

Campos mínimos; métodos podem acrescentar campos, nunca remover:
- `trechos.jsonl`: `id`, `fonte` (aneel/cemig/...), `documento`, `secao` (pode ser vazio), `texto`, `origem` (caminho do arquivo bruto).
- `qa.jsonl`: `id`, `pergunta`, `resposta`, `trecho_id`, `fonte`, `metodo`.
- `treino.jsonl` e `validacao.jsonl`: mesmo formato do QA.
- `metricas.json`: `token_f1`, `exact_match`, `n`, `vazias`, `truncadas`, e quebra por `fonte`.

`src/lumi/comum/` valida esses campos na leitura e na escrita, para uma etapa quebrar cedo se receber algo fora do contrato.

### 5.5 Experimentos

- Cada execução de `treino` ou `avaliar` vai para `outputs/<execucao>/`, com a config, as métricas e as respostas.
- Um comando `python -m lumi resultados` junta os `metricas.json` numa tabela, que alimenta a tabela de experimentos do CONTRIBUTING.
- **A validação faz parte do contrato de comparação:** só se compara execuções avaliadas sobre a mesma `data/divisao/<versao>/validacao.jsonl` (regra já descrita no CONTRIBUTING, seção 3.1).

### 5.6 O que vai para o Git

- **Sim:** código, configs, prompts e `data/` (texto, QA, divisão: pequenos, dentro do limite do GitHub).
- **Não:** dados brutos do Kaggle e `outputs/` (pesos, checkpoints). O modelo final vai para o Hugging Face; as métricas das execuções relevantes são registradas na tabela de experimentos.

### 5.7 Execução no cluster (Spark)

- O `spark.sh` passa a enviar `src/`, `configs/`, `prompts/` e `data/` (em vez de `train.py` e CSVs) e a aceitar qualquer etapa, por exemplo `./spark.sh rodar treino configs/treino/v0.yaml` e `./spark.sh rodar avaliar configs/...`.
- Um `sbatch` genérico roda `python -m lumi <etapa> --config <arquivo>` no mesmo container e venv de hoje. O nome do job vira o nome da execução em `outputs/`.
- `./spark.sh pull <execucao>` traz `outputs/<execucao>/` de volta; `status`, `log` e `ssh` continuam iguais.
- O venv do cluster ganha as dependências novas respeitando o `constraints-imagem.txt`.

### 5.8 Quem roda o quê

- **Sem acesso à Spark:** `texto`, `cobertura`, `qa`, `divisao`, depois commit de `data/` numa branch.
- **Com acesso à Spark:** `treino` e `avaliar` (inclusive o baseline).

## 6. Decidido pela equipe

- Começar com YAML + método por etapa, em Python simples; DVC (com DagsHub) numa segunda fase.
- Estrutura "método por etapa", com configuração em YAML.
- O v0 usa limpeza mínima, sem OCR nem parsing de imagens.

## 7. Decisões minhas (podem ser contestadas)

- Avaliação num arquivo fixo e separado das configs de experimento, para não ser alterada sem querer.
- A versão da saída é o nome da config, e a etapa se recusa a sobrescrever uma saída existente.
- Código LMSYS movido para `legado/`, em vez de apagado: fica como referência do fluxo Slurm.
- Etapa `cobertura` incluída, para medir o efeito do texto sem precisar de GPU.
- Contrato em JSONL com campos mínimos e validação leve, sem framework de schema pesado.

## 8. Deixado para quem implementar

- Biblioteca da CLI (argparse ou typer), detalhes de logging e testes de cada método.
- Como converter tabelas HTML para Markdown no `limpeza_minima` (ex.: pandas `read_html`, markdownify).
- Nomes finais das chaves dentro de cada config.
- A aproximação do Token F1 (normalização e tokenização), documentando as suposições.
- Ajustes no `setup-venv.sh` para as dependências novas sem quebrar as versões travadas.

## 9. Em aberto

- **Referência para a `cobertura` e validação realista:** escrever à mão o gabarito das 40 perguntas de exemplo (`test.csv` só tem as perguntas), ou não usá-las e medir só se o documento citado está no texto. Decisão adiada para quando a etapa `cobertura` for implementada; não bloqueia a estrutura nem a etapa `texto`.
