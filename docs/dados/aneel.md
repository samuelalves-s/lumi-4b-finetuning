# Levantamento dos dados: ANEEL (issue #3)

> **Status: rascunho.** Os números abaixo vieram do [`scripts/inventario.py`](../../scripts/inventario.py) e de uma análise inicial assistida por IA. **Falta a conferência manual**: quem pegar a issue #3 deve abrir pelo menos um exemplo de cada item, confirmar ou corrigir o texto e marcar a caixa correspondente na [seção de conferência](#conferência-manual).

Inventário por arquivo: [`inventario_aneel.csv`](inventario_aneel.csv) (no CSV, os caminhos são relativos a `~/.cache/kagglehub/competitions/competicao-de-fine-tuning-de-nlp/aneel/`).
Caminhos relativos a `~/.cache/kagglehub/competitions/competicao-de-fine-tuning-de-nlp/aneel/aneel/aneel/aneel_regulatorio/`.

## Visão geral

| | Quantidade |
|---|---|
| Arquivos | 800 (45 MB) |
| JSON (um por ato) | 425 |
| Anexos | 375: 210 PDF, 164 DOCX, 1 DOC |
| Páginas de PDF | 1.290 (mediana de 5 por PDF, máx. 84) |
| Ano dos atos | todos de 2026 |

Estrutura das pastas:

```
documentos/<tipo_de_ato>/2026/<tipo>_<numero>_2026_<id>.json      ← metadados + texto do ato
arquivos/<tipo_de_ato>/2026/<tipo>_<numero>_2026_<id>/anexo-*.pdf|docx|doc
```

## JSON (`documentos/`)

Todos seguem o **mesmo esquema** (`versao_esquema: 1`). Campos principais:

| Campo | Conteúdo |
|---|---|
| `tipo`, `numero`, `ano`, `titulo` | identificação do ato (ex.: "Resolução Normativa", "1172") |
| `ementa` | resumo curto do ato |
| `corpo` | **texto integral do ato em Markdown**: é a fonte principal |
| `data_documento`, `data_publicacao`, `situacao` | datas e vigência (424 "em_vigor", 1 "desconhecida") |
| `arquivos[]` | anexos: `papel`, `titulo`, `nome_arquivo`, `caminho` |
| `relacionados[]` | atos que este altera ou revoga |
| `extras` | metadados do site de origem |

Por tipo de ato:

| Tipo | Qtd. | Tipo | Qtd. |
|---|---|---|---|
| Despacho | 290 | Aviso de Consulta Pública | 4 |
| Portaria | 49 | Leilão | 4 |
| Resolução Autorizativa | 28 | Portaria do MME | 4 |
| Aviso de Tomada de Subsídios | 18 | Edital | 3 |
| Portaria SNTEP | 13 | Extrato de Contrato | 2 |
| Resolução Normativa | 4 | Despacho sem número MME, Despacho SNTEP, Portaria Conjunta | 1 cada |
| Resolução Homologatória | 3 | | |

Particularidades:
- **Tamanho do `corpo`:** mediana de cerca de 1.800 caracteres. O menor é `despacho/2026/despacho_3935_2026_533815.json` (509) e o maior é `despacho/2026/despacho_3678_2026_532356.json` (cerca de 52 mil).
- **Tabelas em Markdown:** aparecem em 155 JSON. As que mais têm são:
  - `resolucao_autorizativa/2026/resolucao_autorizativa_16812_2026_534027.json` (18 tabelas)
  - `resolucao_homologatoria/2026/resolucao_homologatoria_3612_2026_533957.json` (11)
- **Cabeçalho em várias linhas:** nas tabelas tarifárias, o cabeçalho ocupa várias linhas e aparece repetido como se fosse linha de dados. Exemplo na REH 3.611, Tabela 1, onde as linhas `SUBGRUPO | MODALIDADE | ...` se repetem com `TUSD/TE` e depois com `R$/kW`.
- **Links em Markdown:** 384 JSON têm links (`[1.613](https://leis.org/...)`) no meio do texto.
- **Rodapé repetido:** todos os 425 terminam com "Este texto não substitui o publicado no D.O. ...".
- **Retificações:** 17 citam retificação no `corpo`.
- **Atos sem anexo:** 142 (82 despachos, 35 portarias, 13 portarias SNTEP etc.). Para esses, o `corpo` é a única fonte.

## Anexos (`arquivos/`)

375 anexos, todos referenciados por algum JSON em `arquivos[].caminho`. **Nenhum falta no disco.** 283 dos 425 atos têm pelo menos um anexo.

O PDF e o DOCX de um mesmo ato **não são duplicatas**. O `titulo` indica o papel de cada um:

| Título do anexo | Qtd. | Formato típico |
|---|---|---|
| Resumo | 163 | DOCX |
| Voto / VOTO | 137 | PDF |
| Nota Técnica (várias) | poucas | PDF |
| Retificado no D.O.U, Termo Aditivo, outros | poucas | PDF |

Exemplo: `arquivos/resolucao_autorizativa/2026/resolucao_autorizativa_16787_2026_*/`. O `-1.docx` é o Resumo, com o texto da resolução, e o `-2.pdf` é o Voto do relator, com análise e fundamentação.

### PDF (210)
- **Texto nativo:** todos têm. **Nenhum é totalmente escaneado**; 2 têm 1 página escaneada cada: `anexo-despacho-3951-2026-aneel-1.pdf` (1 de 8 páginas) e `anexo-despacho-3977-2026-aneel-2.pdf` (1 de 5).
- **Tabelas:** 64 PDFs, cerca de 190 tabelas. 45 PDFs têm legenda "Tabela N" ou "Quadro N".
- **Imagens:** quase todos têm o brasão da ANEEL no cabeçalho. **Só 17 têm imagem de conteúdo relevante**, com mais de 15% da página, por exemplo:
  - `anexo-resolucao-normativa-1170-2026-aneel-1.pdf` (12 imagens)
  - `anexo-resolucao-homologatoria-3611-2026-aneel-2.pdf` (7)
  - `anexo-resolucao-homologatoria-3612-2026-aneel-2.pdf` (3)
- **Gráficos:** raros. 2 PDFs têm legenda "Gráfico N" e 29 têm páginas com muito desenho vetorial (gráficos ou diagramas).

### DOCX (164) e DOC (1)
- Praticamente **só texto**: 1 tem tabela, 2 têm imagens e nenhum tem gráfico nativo.
- O único `.doc` é `arquivos/aviso_de_tomada_de_subsidios/2026/aviso_de_tomada_de_subsidios_30_2026_533073/anexo-aviso-de-tomada-de-subsidios-30-2026-aneel-5.doc`, com cerca de 1,8 mil caracteres.

## Relação com as perguntas de exemplo (`test.csv`)

Cerca de 20 das 40 perguntas de exemplo são sobre a ANEEL: REN 1.168 a 1.172, REH 3.611 e 3.612, Consultas Públicas 35 a 39, REA 16.792. Todos esses atos existem em `documentos/`. Trechos-chave testados ("Operação Sombra", "Tabela 9", "sustentação oral" etc.) **aparecem no `corpo` do JSON** e, em geral, também no anexo.

## Primeiras conclusões (a validar)

- O `corpo` do JSON é a fonte principal e já vem estruturado; o tratamento é principalmente **limpeza**: links, rodapé, cabeçalhos de tabela repetidos.
- Os anexos complementam com **Votos e Notas Técnicas**, que trazem fundamentação e valores que não estão no ato. Falta medir quanto de informação exclusiva existe neles.
- A extração dos PDFs deve ser simples (texto nativo); o cuidado está nas tabelas.

## Conferência manual

Abrir pelo menos um exemplo de cada item, confirmar e anotar o que estiver diferente.

- [ ] Contagens por formato e por tipo de ato
- [ ] Esquema do JSON e conteúdo do `corpo`
- [ ] JSON com tabela Markdown (cabeçalho em várias linhas)
- [ ] Ligação JSON → anexo (`arquivos[].caminho`)
- [ ] Anexo "Resumo" (DOCX) × anexo "Voto" (PDF)
- [ ] PDF com tabela
- [ ] PDF com imagem relevante (REN 1.170, REH 3.611)
- [ ] PDF parcialmente escaneado
- [ ] Arquivo `.doc`
- [ ] O `corpo` cobre o anexo, ou o anexo tem informação exclusiva? (comparar 3 a 5 atos)
- [ ] Problemas novos encontrados
