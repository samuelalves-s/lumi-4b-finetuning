# Como trabalhamos

Guia da equipe (3 pessoas) para a Competição de Fine-Tuning do Grupo de Estudos de NLP da UFG.
Regra geral: **a `main` sempre funciona e contém o pipeline que todos usam e o nosso melhor experimento comprovado** (validação local + leaderboard do Kaggle). Tudo o que for novo começa numa branch.

O regulamento completo está em [Regulamento_Competicao_Fine_Tuning.pdf](Regulamento_Competicao_Fine_Tuning.pdf). Todos os membros precisam ler. A seguir, o que mais afeta o nosso dia a dia.

---

## 1. Regulamento: o que não pode ser quebrado

### Modelo
- A base é o **Lumi-4B (`ceia-research/lumi-4b`)**, na revisão informada no canal oficial. Anotem o SHA dessa revisão: _preencher_.
- Técnicas permitidas: SFT completo, LoRA, QLoRA, RL, otimização por preferências, destilação e combinações delas.
- **Arquitetura:** o modelo final precisa manter **pelo menos 30 dos 42 blocos** (≥ 70%), com pelo menos um bloco de cada família (**Mamba-2, MLP e atenção**). Com 29 blocos, o modelo é desclassificado.
- **Tokenizer, vocabulário e template de chat oficiais não podem mudar.**

### Dados
- Podemos usar os dados da ANEEL e da CEMIG, além de dados externos e sintéticos. Modelos professores e APIs são permitidos **durante o treino**.
- **Cada fonte precisa ser identificada e documentada** (ver seção 5).
- **Proibido:** usar qualquer coisa do golden set privado (nem para treino, nem para validação, nem para escolher checkpoint).
- **Na avaliação**, a resposta precisa sair do próprio checkpoint. RAG, busca, outros modelos, APIs, respostas pré-calculadas e lógica específica por pergunta são proibidos.

### Entrega
- **GitHub público:** código de preparação dos dados, treino e exportação, com um README que traga o método e os comandos para reproduzir.
- **Dados de treino e validação** versionados no GitHub, ou, se a fonte restringir a redistribuição, a fonte, a versão e o procedimento para reconstruí-los.
- **Hugging Face público:** modelo completo em safetensors, carregável em **BF16**, com **LoRA já mesclado** (merge) e model card (base, dados, método, comando de carga).
- **Manifesto de arquitetura:** SHA da base, sequência de blocos, mudanças estruturais e como os pesos originais foram usados na inicialização.
- No formulário vão os **SHAs completos** do commit do GitHub e da revisão do Hugging Face. A organização avalia a última revisão marcada como final antes do prazo.

### Nota final
- **60%:** Token F1 personalizado no conjunto privado. O leaderboard público do Kaggle **não conta** para a nota.
- **40%:** banca. Os critérios são código e reprodutibilidade (30), dados e validação (25), método (25), resultados e autoria (20). **Todos os integrantes precisam saber explicar as próprias contribuições**, e a equipe que não se apresentar à banca é eliminada.

---

## 2. Branches

```
main                      ← sempre estável; só entra por Pull Request
├── feat/<descricao>      ← infraestrutura do pipeline (ex.: feat/eval-token-f1)
├── fix/<descricao>       ← correção de bug
├── exp/<pessoa>-<ideia>  ← experimento (ex.: exp/samuel-lora-r64)
└── data/<descricao>      ← nova fonte ou mudança na curadoria (ex.: data/aneel-faq)
```

Há dois tipos de branch, e cada um tem um critério diferente para entrar na `main` (seção 4):

| Tipo | Branches | O que é | Entra na `main` quando |
|---|---|---|---|
| **Infraestrutura** | `feat/`, `fix/` | Código do pipeline: comandos, leitura dos dados, métricas, testes. Sozinho, não muda a nota. | Os testes passam e nenhuma saída já versionada muda sem querer. |
| **Experimento** | `exp/`, `data/` | Uma estratégia nova: config, dataset gerado, hiperparâmetros, modelo. | Foi **comprovado**: melhora a validação local **e** o leaderboard do Kaggle. |

- **A infraestrutura vai para a `main` cedo**, para que todos os experimentos partam do mesmo código. Uma correção feita dentro de um experimento vira uma branch `fix/` própria, para chegar aos outros.
- **Um experimento que não foi comprovado não entra na `main`.** A branch continua no repositório como histórico (ver abaixo).
- **Um experimento por branch.** Se mudar duas coisas ao mesmo tempo, não dá para saber qual delas ajudou.
- Sempre crie a branch a partir da `main` atualizada:
  ```bash
  git checkout main && git pull
  git checkout -b exp/<pessoa>-<ideia>
  ```
- Ninguém faz commit nem push direto na `main`.
- Branches que não deram certo podem ficar no repositório (são histórico para a banca), mas o resultado vai para a tabela da seção 5.

---

## 3. Como testar

### 3.1 Validação local (para os números serem comparáveis)

- Temos **um split de validação fixo e versionado**, separado dos dados de treino desde o início. **Ninguém o altera sem combinar com a equipe**, porque isso invalida a comparação com todos os resultados anteriores.
- **Controle de vazamento:** deduplicar treino × validação, inclusive perguntas parafraseadas e dados sintéticos gerados a partir de itens da validação. A banca avalia esse ponto.
- **Métrica:** Token F1 (o oficial é "personalizado" e privado, então usamos uma aproximação) e Exact Match normalizado, que é o critério de desempate.
- **Avaliar sempre com o perfil oficial de inferência**, para que o número local signifique o mesmo que na avaliação:

  | Parâmetro | Valor |
  |---|---|
  | Decodificação | greedy: `do_sample=False`, `num_beams=1` |
  | `max_new_tokens` | 2048 (o prompt não conta) |
  | `repetition_penalty` / `min_new_tokens` | 1.0 / 0 |
  | Template | chat template oficial, `add_generation_prompt=True`, `enable_thinking=False` |
  | Execução | BF16, batch 1, seed 42, `model.eval()` |
  | Pontuação | só os tokens gerados, sem tokens especiais e com os espaços das pontas removidos |

- **Referência:** o Lumi-4B original avaliado com o mesmo script. Todo modelo nosso precisa superá-lo.

### 3.2 Teste rápido (antes de gastar GPU)

Treinar com poucos exemplos e poucos passos e conferir que a loss cai, que o checkpoint é salvo e que o modelo carrega e gera texto. **Voltar a configuração de teste antes do commit.**

### 3.3 Treino completo no cluster

> O `spark.sh` e o `slurm/` ainda apontam para o código antigo (em `legado/`) e serão adaptados quando o pipeline chegar na etapa de treino.

```bash
./spark.sh train exp-<pessoa>-<ideia>   # o nome do job vira o nome da pasta em outputs/
./spark.sh log                          # acompanhar
./spark.sh runs                         # listar treinos terminados
./spark.sh pull <nome>-<jobid>          # trazer os pesos
```

---

## 4. Critérios para entrar na `main`

A `main` não exige aprovação de outro membro para o merge (qualquer um pode mesclar o próprio PR), mas exige Pull Request. Pedir revisão é recomendado em mudanças grandes. **Quem mescla é responsável por conferir os critérios abaixo.**

### 4.1 Infraestrutura (`feat/`, `fix/`)

- [ ] **Testes passam** (`pytest`), e há teste novo para o comportamento novo ou para o bug corrigido.
- [ ] **Nenhuma saída versionada muda sem querer.** Se a mudança altera o resultado de uma etapa, ela gera uma versão nova (`v1`, `v2`…) em vez de sobrescrever a existente.
- [ ] **README atualizado**, se mudou um comando, uma etapa ou um método.

### 4.2 Experimento (`exp/`, `data/`)

O experimento só entra na `main` se cumprir **todos** os itens abaixo:

- [ ] **Melhora a validação:** Token F1 pelo menos **+0,5 ponto** acima da `main`, no mesmo split e com o perfil oficial. Esse limite é uma sugestão; ajustem conforme o tamanho da validação.
- [ ] **Supera o Lumi-4B original** na validação.
- [ ] **Confirmado no leaderboard do Kaggle:** a nota pública não piora em relação à `main`. O leaderboard tem só 40 perguntas e **não conta para a nota final** (que usa o conjunto privado), então ele **confirma** o resultado da validação local, mas não o substitui. Escolher sempre o que sobe no público tende a ajustar o modelo a essas 40 perguntas.
- [ ] **Sem regressão de comportamento:** nenhuma resposta vazia e nenhum loop que só termina no limite de 2048 tokens. Respostas vazias valem zero.
- [ ] **Compatível:** carrega em BF16 com Transformers puro, LoRA mesclado, e passa no **teste público de compatibilidade** do canal oficial.
- [ ] **Arquitetura** (se foi alterada): ≥ 30/42 blocos equivalentes, com as três famílias presentes, e o manifesto atualizado.
- [ ] **Tokenizer e chat template intactos.**
- [ ] **Dados documentados:** fonte, licença e uso de cada conjunto novo, sem nada do golden set e com o vazamento checado.
- [ ] **Reprodutível:** o comando para gerar o resultado está documentado e roda a partir da `main`.
- [ ] **Registrado** na tabela de experimentos (seção 5).

Depois do merge, quem abriu o PR avisa a equipe, porque a `main` passou a ser a nova base de comparação.

### Modelo da descrição do PR de experimento

```markdown
## O que muda e por quê
<a mudança e a justificativa; a banca pergunta isso>

## Resultado (validação, perfil oficial)
| | Lumi-4B original | main | esta branch |
|---|---|---|---|
| Token F1 | | | |
| Exact Match | | | |
| Respostas vazias / truncadas | | | |
| LB Kaggle (público) | | | |

Job no cluster: <nome>-<jobid>

## Checklist
- [ ] carrega em BF16 / teste de compatibilidade ok
- [ ] arquitetura ≥ 30/42 blocos (se alterada)
- [ ] dados documentados, sem vazamento
- [ ] tabela de experimentos atualizada
```

---

## 5. Registros (a banca vai pedir)

### Experimentos
Registre **todo** treino completo, inclusive os que pioraram o resultado. Eles mostram à banca a evolução do trabalho e evitam que a equipe repita tentativas.

| Data | Quem | Branch | Mudança / justificativa | F1 val | EM val | LB Kaggle | Job | Status |
|---|---|---|---|---|---|---|---|---|
| | | | Lumi-4B original (referência) | | | | | |

Status: `em andamento` · `descartado` · `merged`

### Fontes de dados

| Conjunto | Origem / versão | Licença ou condição de uso | Como foi usado | Redistribuível? |
|---|---|---|---|---|
| ANEEL | | | | |
| CEMIG | | | | |

### Contribuições
Cada PR fica no nome de quem fez. Antes da banca, cada membro resume o que fez, para que a equipe consiga responder ao critério "resultados e autoria".

---

## 6. Entrega final

- Só se publica no Hugging Face o que **vem da `main`**. Marque o commit com uma tag (ex.: `v1.0`) e anote os dois SHAs (GitHub e HF).
- Antes do prazo, confira:
  - o README tem o método e os comandos de reprodução;
  - o model card está completo;
  - o manifesto de arquitetura está pronto;
  - os links estão públicos e acessíveis sem aprovação.
- A submissão é feita pelo formulário do canal oficial, no horário de Brasília. Os links precisam continuar acessíveis até o resultado final.

---

## 7. Commits

- Mensagens curtas no imperativo, explicando o porquê:
  `Aumenta rank do LoRA para 64 (F1 estagnado com r=16)`.
- Não commitar pesos, `outputs/`, `logs/` nem tokens (`.hf_token`, `.env`). Arquivos de dados acima de 100 MB vão para o Hugging Face Datasets ou para o Git LFS.
