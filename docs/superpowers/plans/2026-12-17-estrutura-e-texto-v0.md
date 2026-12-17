# Estrutura do repositório + etapa `texto` v0: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Criar o esqueleto do pipeline (`python -m lumi <etapa> --config <yaml>`) e a primeira etapa, `texto`, que gera `data/texto/v0/trechos.jsonl` a partir do `corpo` dos JSON da ANEEL e dos MD da CEMIG.

**Architecture:** Pacote Python `lumi` em `src/` (src layout). A CLI lê a config YAML, define a pasta de saída `data/<etapa>/<versão>` (versão = nome do arquivo de config), importa `lumi.<etapa>.<metodo>` e chama `executar(config, saida)` numa pasta temporária, que é publicada no lugar final só em caso de sucesso. Utilitários comuns cuidam de JSONL com validação de campos, proveniência e recusa de sobrescrever. O método `limpeza_minima` combina leitores de fonte, funções puras de limpeza e um segmentador por seções.

**Tech Stack:** Python ≥ 3.10, PyYAML, pandas + lxml + tabulate (tabelas HTML → Markdown), pytest.

**Spec:** `docs/superpowers/specs/2026-12-17-estrutura-pipeline-v0-design.md`

## Global Constraints

- Nenhum caminho nem número fixo no código de `src/lumi`: caminhos e limites vêm da config; `~` é expandido.
- Saída de cada etapa: `data/<etapa>/<versao>/`, onde `<versao>` é o nome do arquivo de config sem extensão (`configs/texto/v0.yaml` → `data/texto/v0/`).
- Se a pasta de saída existir, a etapa para com erro. Com `--sobrescrever`, a etapa grava numa pasta temporária e só substitui a antiga **se terminar com sucesso** (nada de arquivos antigos misturados, e uma falha nunca destrói a saída anterior).
- Toda saída contém `config.yaml` (cópia da config usada) e `proveniencia.json` (commit do Git, se há mudanças não commitadas, data/hora UTC, comando).
- Contrato de `trechos.jsonl`: campos obrigatórios `id`, `fonte`, `documento`, `secao`, `texto`, `origem` (métodos podem acrescentar, nunca remover).
- Nomes de módulos, funções e mensagens em português, como o resto do repositório.
- Commits no imperativo, em português, **sem linha de coautor**.
- Fora do escopo: etapas `cobertura`, `qa`, `divisao`, `treino`, `avaliar`, e adaptar `spark.sh`/`slurm/`.

## Review Focus

1. **Config sem `metodo` ou com método inexistente:** a pessoa espera uma mensagem clara ("método 'x' não existe para a etapa 'texto'; disponíveis: limpeza_minima"), não um traceback de `ImportError`. Teste na Task 3.
2. **`raiz_dados` errada ou pasta da fonte ausente:** espera erro claro dizendo qual caminho faltou, **sem deixar pasta de saída vazia** para trás (senão a próxima execução acusa "saída já existe") e, com `--sobrescrever`, **sem apagar a saída boa anterior**. Teste na Task 6.
3. **Tabela HTML que o pandas não consegue ler** (malformada, vazia, só layout): espera que o texto das células seja mantido sem as tags, sem derrubar a execução. Teste na Task 4.
4. **Documento que vira vazio depois da limpeza** (`corpo` vazio, MD só com imagens): espera que seja ignorado e contado nas estatísticas, sem gerar trecho vazio. Teste na Task 6.
5. **Linhas de tabela repetidas** (ex.: "| CABO DE AÇO MR 6,4 |" em várias listas de material): são dados, não ruído; a remoção de linhas repetidas não pode apagar linhas de tabela Markdown. Teste na Task 4.

---

## Estrutura de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `pyproject.toml` | pacote `lumi` (src layout), dependências, extra `dev` com pytest |
| `src/lumi/__init__.py` | marca o pacote |
| `src/lumi/__main__.py` | CLI: argumentos, registro de etapas, despacho do método |
| `src/lumi/comum/config.py` | carregar e validar YAML de config |
| `src/lumi/comum/saida.py` | definir a pasta de saída (versão, recusa de sobrescrever) e publicá-la ao final |
| `src/lumi/comum/jsonl.py` | ler/escrever JSONL validando campos obrigatórios |
| `src/lumi/comum/contratos.py` | listas de campos obrigatórios por tipo de registro |
| `src/lumi/comum/proveniencia.py` | gravar `config.yaml` e `proveniencia.json` |
| `src/lumi/texto/limpeza.py` | funções puras de limpeza de texto |
| `src/lumi/texto/segmentacao.py` | quebrar um documento em trechos por seção |
| `src/lumi/texto/fontes.py` | ler documentos da ANEEL e da CEMIG |
| `src/lumi/texto/limpeza_minima.py` | método `limpeza_minima`: junta fontes, limpeza e segmentação |
| `configs/texto/v0.yaml` | config da primeira versão do texto |
| `tests/...` | testes por módulo + fixtures pequenas |
| `legado/` | código da competição LMSYS |

---

### Task 1: Mover o legado e criar o pacote `lumi`

**Files:**
- Move (`git mv`): `train.py`, `infer.py`, `submit.ipynb`, `dataset-metadata.json` → `legado/`; `src/dataset.py`, `src/model.py`, `src/utils.py` → `legado/src/`
- Create: `pyproject.toml`, `src/lumi/__init__.py`, `src/lumi/__main__.py` (mínimo), `tests/test_cli.py`
- Modify: `.gitignore` (acrescentar `*.egg-info/` e `.pytest_cache/`)

**Interfaces:**
- Produces: `lumi.__main__.main(argv: list[str] | None = None) -> int`

- [ ] **Step 1: Mover os arquivos LMSYS com `git mv`** para preservar o histórico. `spark.sh` e `slurm/train.sbatch` continuam apontando para `train.py` na raiz; isso é esperado (adaptá-los está fora do escopo) e será registrado no README na Task 7.
- [ ] **Step 2: Criar `pyproject.toml`**: `name = "lumi"`, `requires-python = ">=3.10"`, dependências `pyyaml`, `pandas`, `lxml`, `tabulate`; `[project.optional-dependencies] dev = ["pytest"]`; setuptools com `package-dir = {"" = "src"}`; `[tool.pytest.ini_options] testpaths = ["tests"]`.
- [ ] **Step 3: Escrever o teste que falha**

```python
def test_ajuda_lista_etapas(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "texto" in capsys.readouterr().out
```

- [ ] **Step 4: Rodar e ver falhar.** `pip install -e ".[dev]" && pytest tests/test_cli.py -v` → FAIL (`main` não existe).
- [ ] **Step 5: Implementar `main` mínimo** com argparse: posicional `etapa` (choices = chaves do registro `ETAPAS = {"texto": "lumi.texto"}`), `--config` (Path, obrigatório), `--sobrescrever` (flag).
- [ ] **Step 6: Rodar e ver passar.** `pytest -v` → PASS; `python -m lumi --help` mostra `texto`.
- [ ] **Step 7: Commit:** `git commit -m "Move código LMSYS para legado/ e cria o pacote lumi"`

### Task 2: Utilitários comuns (config, saída, JSONL, proveniência)

**Files:**
- Create: `src/lumi/comum/__init__.py`, `config.py`, `saida.py`, `jsonl.py`, `contratos.py`, `proveniencia.py`
- Test: `tests/comum/test_config.py`, `test_saida.py`, `test_jsonl.py`, `test_proveniencia.py`

**Interfaces:**
- Produces:
  - `class ErroLumi(Exception)` em `config.py`: base de todos os erros esperados (a CLI os mostra sem traceback)
  - `carregar_config(caminho: Path) -> dict`: exige a chave `metodo`; senão `ErroLumi("config <caminho> não tem a chave 'metodo'")`
  - `verificar_saida(base: Path, etapa: str, config_path: Path, sobrescrever: bool) -> Path`: devolve `base/"data"/etapa/config_path.stem` **sem criá-la**; se ela existir e `sobrescrever` for falso, `ErroLumi` com a mensagem citando `--sobrescrever`
  - `pasta_temporaria(final: Path) -> Path`: devolve `final.parent / f".{final.name}.tmp"`, criada vazia (apaga sobra de execução anterior interrompida)
  - `publicar_saida(temporaria: Path, final: Path) -> None`: apaga `final` se existir e renomeia `temporaria` para `final`
  - `CAMPOS_TRECHO: tuple[str, ...] = ("id", "fonte", "documento", "secao", "texto", "origem")` em `contratos.py`
  - `escrever_jsonl(caminho: Path, registros: Iterable[dict], campos: Sequence[str]) -> int` (retorna nº de linhas; UTF-8, `ensure_ascii=False`)
  - `ler_jsonl(caminho: Path, campos: Sequence[str]) -> list[dict]`
  - ambos levantam `ErroLumi` citando a linha e os campos faltantes
  - `registrar_proveniencia(saida: Path, config_path: Path, argv: list[str]) -> None`

- [ ] **Step 1: Escrever os testes que falham**

```python
# test_config.py
def test_config_sem_metodo_da_erro_claro(tmp_path):
    p = tmp_path / "v0.yaml"; p.write_text("fontes: [aneel]\n")
    with pytest.raises(ErroLumi, match="metodo"):
        carregar_config(p)

# test_saida.py
def test_saida_usa_nome_da_config_e_nao_cria(tmp_path):
    s = verificar_saida(tmp_path, "texto", Path("configs/texto/v0.yaml"), False)
    assert s == tmp_path / "data" / "texto" / "v0" and not s.exists()

def test_saida_existente_recusa_e_aceita_com_sobrescrever(tmp_path):
    (tmp_path / "data" / "texto" / "v0").mkdir(parents=True)
    with pytest.raises(ErroLumi, match="--sobrescrever"):
        verificar_saida(tmp_path, "texto", Path("v0.yaml"), False)
    assert verificar_saida(tmp_path, "texto", Path("v0.yaml"), True).exists()

def test_publicar_substitui_sem_misturar(tmp_path):
    final = tmp_path / "v0"; final.mkdir(); (final / "velho.txt").write_text("x")
    tmp = pasta_temporaria(final); (tmp / "novo.txt").write_text("y")
    publicar_saida(tmp, final)
    assert sorted(p.name for p in final.iterdir()) == ["novo.txt"] and not tmp.exists()

# test_jsonl.py
def test_ida_e_volta_com_acentos(tmp_path):
    r = [dict.fromkeys(CAMPOS_TRECHO, "Resolução nº 1.172")]
    assert escrever_jsonl(tmp_path / "t.jsonl", r, CAMPOS_TRECHO) == 1
    assert ler_jsonl(tmp_path / "t.jsonl", CAMPOS_TRECHO) == r
    assert "Resolução" in (tmp_path / "t.jsonl").read_text(encoding="utf-8")

def test_campo_faltando_da_erro(tmp_path):
    with pytest.raises(ErroLumi, match="texto"):
        escrever_jsonl(tmp_path / "t.jsonl", [{"id": "1"}], CAMPOS_TRECHO)

# test_proveniencia.py
def test_grava_config_e_proveniencia(tmp_path):
    cfg = tmp_path / "v0.yaml"; cfg.write_text("metodo: x\n")
    registrar_proveniencia(tmp_path, cfg, ["texto", "--config", str(cfg)])
    assert (tmp_path / "config.yaml").read_text() == "metodo: x\n"
    p = json.loads((tmp_path / "proveniencia.json").read_text())
    assert set(p) >= {"commit", "alteracoes_nao_commitadas", "data_utc", "comando"}
```

- [ ] **Step 2: Rodar e ver falhar.** `pytest tests/comum -v` → FAIL (módulos não existem).
- [ ] **Step 3: Implementar os cinco módulos** com as assinaturas acima. Em `registrar_proveniencia`, `commit` vem de `git rev-parse HEAD` e `alteracoes_nao_commitadas` de `git status --porcelain` não vazio; se o Git falhar, ambos ficam `null` (não é erro).
- [ ] **Step 4: Rodar e ver passar.** `pytest tests/comum -v` → PASS.
- [ ] **Step 5: Commit:** `git commit -m "Adiciona utilitários comuns: config, saída versionada, JSONL e proveniência"`

### Task 3: CLI despacha o método da etapa

**Files:**
- Modify: `src/lumi/__main__.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: tudo da Task 2
- Produces: contrato de método — todo módulo `lumi.<etapa>.<metodo>` expõe `executar(config: dict, saida: Path) -> None`
- Produces: `main(argv, base: Path | None = None) -> int`: `base` é a raiz onde fica `data/` (padrão: diretório atual); retorna 0 em sucesso e 1 em `ErroLumi`, imprimindo só a mensagem em stderr

Ordem dentro de `main`: carregar config → resolver o método → `verificar_saida` → `pasta_temporaria` → `executar(config, temporaria)` → `registrar_proveniencia(temporaria, ...)` → `publicar_saida`. Se qualquer passo depois de criar a temporária falhar, apagar a temporária e retornar 1 (para `ErroLumi`) ou propagar (outras exceções). A saída final anterior, se houver, fica intacta.

- [ ] **Step 1: Escrever os testes que falham** (usam um método falso registrado via `monkeypatch` em `sys.modules["lumi.texto.falso"]`):

```python
def test_metodo_inexistente_lista_disponiveis(tmp_path, capsys):
    cfg = tmp_path / "v0.yaml"; cfg.write_text("metodo: nao_existe\n")
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 1
    err = capsys.readouterr().err
    assert "nao_existe" in err and "limpeza_minima" in err
    assert not (tmp_path / "data" / "texto" / "v0").exists()

def test_despacha_e_publica_saida(tmp_path, metodo_falso):   # metodo_falso grava "ok.txt" na pasta recebida
    cfg = tmp_path / "v0.yaml"; cfg.write_text("metodo: falso\n")
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 0
    saida = tmp_path / "data" / "texto" / "v0"
    assert metodo_falso.config_recebida == {"metodo": "falso"}
    assert {p.name for p in saida.iterdir()} == {"ok.txt", "config.yaml", "proveniencia.json"}

def test_falha_no_metodo_preserva_saida_anterior(tmp_path, metodo_falso, metodo_que_falha):
    ok = tmp_path / "v0.yaml"; ok.write_text("metodo: falso\n")
    assert main(["texto", "--config", str(ok)], base=tmp_path) == 0
    ok.write_text("metodo: quebra\n")   # mesmo nome de config, mesma pasta de saída
    assert main(["texto", "--config", str(ok), "--sobrescrever"], base=tmp_path) == 1
    saida = tmp_path / "data" / "texto" / "v0"
    assert (saida / "ok.txt").exists()
    assert not list(saida.parent.glob(".v0.tmp"))
```

Os métodos disponíveis listados na mensagem vêm de `pkgutil.iter_modules` sobre o pacote da etapa, ignorando módulos auxiliares (`limpeza`, `segmentacao`, `fontes`): o registro de métodos de cada etapa é a constante `METODOS: tuple[str, ...]` em `lumi/<etapa>/__init__.py` (para `texto`: `("limpeza_minima",)`). A fixture de teste acrescenta seu nome a `METODOS` via `monkeypatch`.

- [ ] **Step 2: Rodar e ver falhar.** `pytest tests/test_cli.py -v` → FAIL.
- [ ] **Step 3: Implementar o despacho** em `main` seguindo a ordem acima; `src/lumi/texto/__init__.py` com `METODOS = ("limpeza_minima",)` (o módulo em si vem na Task 6; o teste de método inexistente só precisa do nome).
- [ ] **Step 4: Rodar e ver passar.** `pytest -v` → PASS.
- [ ] **Step 5: Commit:** `git commit -m "CLI despacha o método da etapa e não deixa saída parcial em caso de erro"`

### Task 4: Funções de limpeza

**Files:**
- Create: `src/lumi/texto/limpeza.py`
- Test: `tests/texto/test_limpeza.py`

**Interfaces:**
- Produces (todas `str -> str`, puras):
  - `remover_links_md(texto)`: `[1.613](https://...)` → `1.613`
  - `remover_rodape_aneel(texto)`: remove linhas que começam com `Este texto não substitui`
  - `tabelas_html_para_md(texto)`: cada `<table>...</table>` vira tabela Markdown
  - `remover_placeholders_imagem(texto)`: remove `![...](...)`
  - `remover_linhas_repetidas(texto, min_repeticoes: int)`: remove linhas (comparadas após `strip()`) que aparecem `min_repeticoes` vezes ou mais no texto, **exceto** linhas de tabela Markdown (começam com `|`) e linhas vazias
  - `normalizar_espacos(texto)`: no máximo uma linha em branco seguida; sem espaços no fim das linhas; `strip()` final

- [ ] **Step 1: Escrever os testes que falham**

```python
def test_remove_link_mantem_texto():
    assert remover_links_md("Despacho nº [1.613](https://leis.org/x), de 7") == "Despacho nº 1.613, de 7"

def test_remove_rodape():
    t = "Art. 1º Fica...\n\nEste texto não substitui o publicado no D.O. de 09.10.2026."
    assert "não substitui" not in remover_rodape_aneel(t)

def test_tabela_html_vira_markdown():
    html = "<table><tr><th>Subgrupo</th><th>TUSD</th></tr><tr><td>A2</td><td>19,97</td></tr></table>"
    md = tabelas_html_para_md("antes\n" + html + "\ndepois")
    assert "| Subgrupo" in md and "19,97" in md and "<td>" not in md
    assert md.startswith("antes") and md.rstrip().endswith("depois")

def test_tabela_html_com_cabecalho_em_duas_linhas():
    html = ("<table><thead><tr><th colspan='2'>TARIFAS</th></tr><tr><th>TUSD</th><th>TE</th></tr></thead>"
            "<tbody><tr><td>1</td><td>2</td></tr></tbody></table>")
    md = tabelas_html_para_md(html)
    assert "TUSD" in md and "TE" in md and "<" not in md

def test_tabela_html_ilegivel_mantem_texto_das_celulas():   # Review Focus 3
    md = tabelas_html_para_md("<table><tr><td>Classificação: Público</td></table>")
    assert "Classificação: Público" in md and "<" not in md

def test_remove_placeholder_imagem():
    assert remover_placeholders_imagem("a\n![image](image_1.png)\nb").split() == ["a", "b"]

def test_remove_linhas_repetidas_mas_preserva_tabela():          # Review Focus 5
    t = "\n".join(["Classificação: Público", "| CABO DE AÇO MR 6,4 | 2 |"] * 10 + ["texto único"])
    r = remover_linhas_repetidas(t, min_repeticoes=10)
    assert "Classificação" not in r
    assert r.count("| CABO DE AÇO MR 6,4 | 2 |") == 10
    assert "texto único" in r

def test_normaliza_espacos():
    assert normalizar_espacos("a  \n\n\n\nb\n") == "a\n\nb"
```

- [ ] **Step 2: Rodar e ver falhar.** `pytest tests/texto/test_limpeza.py -v` → FAIL.
- [ ] **Step 3: Implementar.** Tabelas: localizar `<table.*?</table>` (regex, `re.S | re.I`); converter com `pandas.read_html(io.StringIO(html))[0]`; colunas com mais de um nível viram um nível só, juntando os valores distintos com `" / "`; `NaN` vira `""`; `to_markdown(index=False)`. Se o pandas levantar exceção ou a tabela vier vazia, trocar as tags por quebras de linha e manter o texto das células.
- [ ] **Step 4: Rodar e ver passar.** `pytest tests/texto/test_limpeza.py -v` → PASS.
- [ ] **Step 5: Commit:** `git commit -m "Adiciona funções de limpeza de texto da etapa texto"`

### Task 5: Segmentação por seção

**Files:**
- Create: `src/lumi/texto/segmentacao.py`
- Test: `tests/texto/test_segmentacao.py`

**Interfaces:**
- Produces: `segmentar(texto: str, max_caracteres: int) -> list[tuple[str, str]]`: lista de `(secao, trecho)` na ordem do documento

Regras: uma seção começa em cada linha de título Markdown (`#` a `######`); `secao` é o texto do título sem os `#` (vazio para o que vem antes do primeiro título) e o título também fica no início do trecho. Seções maiores que `max_caracteres` são quebradas em blocos separados por linha em branco, agrupando parágrafos até o limite; um parágrafo sozinho maior que o limite vira um trecho próprio (nunca cortar no meio de uma tabela ou parágrafo). Trechos vazios após `strip()` são descartados.

- [ ] **Step 1: Escrever os testes que falham**

```python
def test_quebra_por_titulo():
    t = "intro\n\n## Art. 1º\ntexto 1\n\n## Art. 2º\ntexto 2"
    assert segmentar(t, 1000) == [("", "intro"), ("Art. 1º", "## Art. 1º\ntexto 1"), ("Art. 2º", "## Art. 2º\ntexto 2")]

def test_secao_longa_quebra_por_paragrafo_sem_perder_texto():
    paragrafos = [f"parágrafo {i} " + "x" * 50 for i in range(10)]
    t = "## Seção\n\n" + "\n\n".join(paragrafos)
    partes = segmentar(t, 200)
    assert len(partes) > 1 and all(s == "Seção" for s, _ in partes)
    assert all(p in "\n\n".join(tr for _, tr in partes) for p in paragrafos)

def test_paragrafo_gigante_nao_e_cortado():
    t = "## S\n\n" + "y" * 500
    assert any("y" * 500 in tr for _, tr in segmentar(t, 100))

def test_texto_vazio():
    assert segmentar("   \n\n", 100) == []
```

- [ ] **Step 2: Rodar e ver falhar.** `pytest tests/texto/test_segmentacao.py -v` → FAIL.
- [ ] **Step 3: Implementar `segmentar`.**
- [ ] **Step 4: Rodar e ver passar.** → PASS.
- [ ] **Step 5: Commit:** `git commit -m "Adiciona segmentação de documentos por seção"`

### Task 6: Leitores das fontes + método `limpeza_minima` + config v0

**Files:**
- Create: `src/lumi/texto/fontes.py`, `src/lumi/texto/limpeza_minima.py`, `configs/texto/v0.yaml`
- Test: `tests/texto/test_fontes.py`, `tests/texto/test_limpeza_minima.py`, `tests/conftest.py` (fixture `raiz_falsa`)

**Interfaces:**
- Consumes: Tasks 2, 4 e 5
- Produces:
  - `@dataclass Documento: fonte: str; documento: str; origem: str; texto: str`
  - `ler_aneel(raiz: Path) -> Iterator[Documento]`: arquivos `raiz/"aneel/aneel/aneel/aneel_regulatorio/documentos"/**/*.json`; `documento` = campo `titulo`; `texto` = campo `corpo`; `origem` = caminho relativo a `raiz`
  - `ler_cemig(raiz: Path) -> Iterator[Documento]`: arquivos `raiz/"cemig/cemig/cemig/cemig/extracoes"/*.md`; `documento` = nome do arquivo sem extensão; `texto` = conteúdo
  - `LEITORES: dict[str, Callable[[Path], Iterator[Documento]]] = {"aneel": ler_aneel, "cemig": ler_cemig}`
  - ambos os leitores levantam `ErroLumi` citando o caminho esperado se a pasta não existir; arquivos ordenados por nome (saída determinística)
  - `limpeza_minima.executar(config: dict, saida: Path) -> None`: grava `saida/"trechos.jsonl"` (contrato `CAMPOS_TRECHO`) e `saida/"estatisticas.json"` com, por fonte: `documentos`, `documentos_vazios`, `trechos`, `caracteres`

Config `configs/texto/v0.yaml` (valores do v0):

```yaml
metodo: limpeza_minima
raiz_dados: ~/.cache/kagglehub/competitions/competicao-de-fine-tuning-de-nlp
fontes: [aneel, cemig]
min_repeticoes: 10      # linhas que se repetem isso ou mais no documento são ruído (só CEMIG)
max_caracteres: 4000    # tamanho máximo de um trecho
```

Limpeza por fonte: **ANEEL** = `remover_links_md` → `remover_rodape_aneel` → `normalizar_espacos`. **CEMIG** = `tabelas_html_para_md` → `remover_placeholders_imagem` → `remover_linhas_repetidas` → `normalizar_espacos`. Depois, `segmentar`. `id` de cada trecho = `f"{fonte}/{Path(origem).stem}/{i:04d}"`. Uma fonte em `fontes` que não está em `LEITORES` gera `ErroLumi` listando as disponíveis. Todos os leitores são validados (pasta existe) **antes** de escrever qualquer arquivo; `raiz_dados` passa por `Path(...).expanduser()`.

- [ ] **Step 1: Criar a fixture `raiz_falsa`** em `tests/conftest.py`: monta em `tmp_path` a árvore de pastas real com 2 JSON da ANEEL (um com link, rodapé e título `## RESOLUÇÃO...`; outro com `corpo` vazio) e 2 MD da CEMIG (um com `<table>`, placeholder de imagem e "Classificação: Público" repetido 10 vezes; outro só com `![image](image_1.png)`).
- [ ] **Step 2: Escrever os testes que falham**

```python
def test_ler_aneel_usa_titulo_e_corpo(raiz_falsa):
    docs = list(ler_aneel(raiz_falsa))
    assert len(docs) == 2 and docs[0].fonte == "aneel" and docs[0].documento.startswith("Resolução")

def test_pasta_ausente_cita_caminho(tmp_path):
    with pytest.raises(ErroLumi, match="aneel_regulatorio"):
        list(ler_aneel(tmp_path))

def test_executar_gera_trechos_limpos(raiz_falsa, tmp_path):
    cfg = {"metodo": "limpeza_minima", "raiz_dados": str(raiz_falsa), "fontes": ["aneel", "cemig"],
           "min_repeticoes": 10, "max_caracteres": 4000}
    saida = tmp_path / "saida"; saida.mkdir()
    executar(cfg, saida)
    trechos = ler_jsonl(saida / "trechos.jsonl", CAMPOS_TRECHO)
    tudo = "\n".join(t["texto"] for t in trechos)
    for ruido in ("https://", "não substitui", "<table", "![image]", "Classificação: Público"):
        assert ruido not in tudo
    assert all(t["texto"].strip() for t in trechos)
    assert len({t["id"] for t in trechos}) == len(trechos)
    est = json.loads((saida / "estatisticas.json").read_text())
    assert est["aneel"]["documentos_vazios"] == 1 and est["cemig"]["documentos_vazios"] == 1   # Review Focus 4

def test_fonte_desconhecida(raiz_falsa, tmp_path):
    cfg = {"metodo": "limpeza_minima", "raiz_dados": str(raiz_falsa), "fontes": ["ons"],
           "min_repeticoes": 10, "max_caracteres": 4000}
    with pytest.raises(ErroLumi, match="aneel"):
        executar(cfg, tmp_path)

def test_cli_ponta_a_ponta_e_raiz_errada_preserva_saida(raiz_falsa, tmp_path):      # Review Focus 2
    cfg = tmp_path / "v0.yaml"
    cfg.write_text(f"metodo: limpeza_minima\nraiz_dados: {raiz_falsa}\nfontes: [aneel, cemig]\n"
                   "min_repeticoes: 10\nmax_caracteres: 4000\n")
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 0
    trechos = tmp_path / "data/texto/v0/trechos.jsonl"
    antes = trechos.read_text()
    cfg.write_text(cfg.read_text().replace(str(raiz_falsa), str(tmp_path / "nao_existe")))
    assert main(["texto", "--config", str(cfg), "--sobrescrever"], base=tmp_path) == 1
    assert trechos.read_text() == antes
    v1 = tmp_path / "v1.yaml"; v1.write_text(cfg.read_text())
    assert main(["texto", "--config", str(v1)], base=tmp_path) == 1
    assert not (tmp_path / "data/texto/v1").exists()
```

- [ ] **Step 3: Rodar e ver falhar.** `pytest tests/texto -v` → FAIL.
- [ ] **Step 4: Implementar `fontes.py`, `limpeza_minima.py` e criar `configs/texto/v0.yaml`.**
- [ ] **Step 5: Rodar todos os testes.** `pytest -v` → PASS.
- [ ] **Step 6: Commit:** `git commit -m "Adiciona etapa texto com o método limpeza_minima e a config v0"`

### Task 7: Rodar nos dados reais, conferir e documentar

**Files:**
- Create: `data/texto/v0/` (`trechos.jsonl`, `estatisticas.json`, `config.yaml`, `proveniencia.json`)
- Modify: `README.md`

- [ ] **Step 1: Rodar** `python -m lumi texto --config configs/texto/v0.yaml` com a árvore de trabalho limpa (tudo commitado), para a proveniência registrar um commit exato. Esperado: código de saída 0.
- [ ] **Step 2: Conferir as estatísticas.** `estatisticas.json` deve ter `aneel.documentos == 425` e `cemig.documentos == 100`. Anotar `trechos`, `caracteres` e `documentos_vazios`; se houver documentos vazios, abrir um deles e confirmar que está vazio na origem.
- [ ] **Step 3: Conferência por amostragem**, abrindo trechos com `jq`/`grep`:
  - um da REH 3.611 com tabela (cabeçalho em várias linhas fica feio, mas os valores, como `19,97`, estão presentes);
  - um da ND 2.1 (OCR);
  - um da ND-3.3 contendo "alimentador expresso".
  
  Confirmar ausência de `https://`, `<table` e `![image]` em todo o arquivo (`grep -c` = 0).
- [ ] **Step 4: Conferir o tamanho.** `du -h data/texto/v0/trechos.jsonl` deve ficar bem abaixo de 100 MB (limite do GitHub).
- [ ] **Step 5: Atualizar o README:**
  - seção "Pipeline" com instalação (`pip install -e ".[dev]"`), o comando da etapa `texto`, onde fica a saída e como criar uma variação (copiar `configs/texto/v0.yaml` para `v1.yaml`);
  - nota de que `spark.sh`/`slurm/` ainda apontam para o código LMSYS em `legado/` e serão adaptados depois;
  - ajustar a seção "Estrutura".
- [ ] **Step 6: Commit:** `git add data/texto/v0 README.md && git commit -m "Gera texto v0 da ANEEL e da CEMIG e documenta o pipeline"`
