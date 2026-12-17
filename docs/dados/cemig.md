# Levantamento dos dados: CEMIG (issue #4)

> **Status: rascunho.** Os números abaixo vieram do [`scripts/inventario.py`](../../scripts/inventario.py) e de uma análise inicial assistida por IA. **Falta a conferência manual**: quem pegar a issue #4 deve abrir pelo menos um exemplo de cada item, confirmar ou corrigir o texto e marcar a caixa correspondente na [seção de conferência](#conferência-manual).

Inventário por arquivo: [`inventario_cemig.csv`](inventario_cemig.csv) (no CSV, os caminhos são relativos a `~/.cache/kagglehub/competitions/competicao-de-fine-tuning-de-nlp/cemig/`).
Caminhos relativos a `~/.cache/kagglehub/competitions/competicao-de-fine-tuning-de-nlp/cemig/cemig/cemig/cemig/`.

## Visão geral

| | Quantidade |
|---|---|
| Arquivos | 200 (254 MB) |
| PDF (normas e especificações técnicas) | 100, com 4.796 páginas (mediana de 16 por PDF, máx. 370) |
| MD já extraídos (`extracoes/`) | 100 |

Por pasta:

| Pasta | PDFs |
|---|---|
| `redes_de_distribuicao/normas_tecnicas` | 26 |
| `redes_de_distribuicao/especificacoes_tecnicas` | 27 |
| `conexao/normas_tecnicas` | 17 |
| `conexao/especificacoes_tecnicas` | 17 |
| `subestacoes_e_linhas/especificacoes_tecnicas` | 8 |
| `subestacoes_e_linhas/normas_tecnicas` | 4 |
| `plano_emergencial` | 1 |

Os PDFs não têm metadados estruturados como os JSON da ANEEL: título e código da norma vêm só do **nome do arquivo**. Vários nomes estão truncados (ex.: `ND 2.10 –.pdf`, `AD_ES 40 –.pdf`).

## PDF: tipos de documento

| Tipo | Exemplo | Observação |
|---|---|---|
| Norma longa, com texto corrido, tabelas e figuras | `conexao/normas_tecnicas/ND.5.31 – Requisitos para conexão de acessantes produtores ... Média Tensão.pdf` (171 p.) | a maioria das perguntas de exemplo vem desse tipo |
| Especificação de 1 página (desenho técnico com cotas) | `redes_de_distribuicao/especificacoes_tecnicas/AD_ES 28a – Cruzeta metálica – 4000 e-6000 mm.pdf` | 22 PDFs têm só 1 página; pouco texto |
| Manual de sistema, com telas | `conexao/normas_tecnicas/Manual do usuário – Sistema APR Web.pdf` (40 p.) | tem perguntas de exemplo sobre ele |
| Formulário | `conexao/normas_tecnicas/Formulário APR Web.pdf` (370 p., 322 tabelas) | quase só tabela; **não tem MD correspondente** |

### Conteúdo
- **Tabelas:** 72 PDFs, cerca de 1.440 tabelas. As que mais têm:
  - `Formulário APR Web.pdf` (322)
  - `ND.5.5` (134)
  - `ND.5.2` (112)
- **Imagens relevantes** (mais de 15% da página): 47 PDFs, cerca de 1.200 imagens. Concentradas nas NDs 2.x, por exemplo:
  - ND 2.4 (191 imagens)
  - ND 2.1 (186)
  - ND 2.3 (119)
- **Desenhos técnicos e diagramas:** 79 PDFs têm páginas com muito desenho vetorial: estruturas de poste, plantas, diagramas unifilares.
- **Gráficos de dados:** praticamente não há; nenhum PDF tem legenda "Gráfico N". As 34 legendas "Figura N" são em geral desenhos ou diagramas.

### PDFs escaneados (texto só via OCR)

**9 totalmente escaneados:**

| PDF | Páginas |
|---|---|
| `redes_de_distribuicao/normas_tecnicas/ND 2.1 – Instalações básicas de redes de distribuição aéreas urbanas.pdf` | 186 |
| `redes_de_distribuicao/normas_tecnicas/ND 2.3 – Instalações básicas de redes de distribuição subterrâneas.pdf` | 120 |
| `redes_de_distribuicao/normas_tecnicas/ND 2.4 – Instalações básicas de redes de distribuição aéreas urbanas – 23,1 kV.pdf` | 187 |
| `redes_de_distribuicao/normas_tecnicas/EG_RD 3202 –.pdf` | 32 |
| `conexao/normas_tecnicas/Cartilha Técnica –.pdf` | 15 |
| `subestacoes_e_linhas/normas_tecnicas/Plano de ocupação de infraestrutura da Cemig Geração e Transmissão S.A.pdf` | 10 |
| `redes_de_distribuicao/especificacoes_tecnicas/EDES-DP-119.pdf` | 1 |
| `redes_de_distribuicao/especificacoes_tecnicas/TD_AT 20c – Conector terminal para bucha.pdf` | 1 |
| `redes_de_distribuicao/especificacoes_tecnicas/desenho-tecnico-do-Testador-de-cordas-e-bastoes-isolantes-ED-ES-DP-121.pdf` | 1 |

**13 parcialmente escaneados.** O caso mais relevante é a `ND 2.10` (38 de 101 páginas); a lista completa está no CSV, coluna `pag_escaneadas`.

## MD já extraídos (`extracoes/`)

- **Pareamento:** 99 dos 100 MD têm o PDF correspondente (mesmo nome). Os dois arquivos sem par são:
  - `extracoes/Sistema de medição para faturamento (SMF) em consumidores livres.md`, que não tem PDF;
  - `conexao/normas_tecnicas/Formulário APR Web.pdf`, que não tem MD.
- **OCR:** o texto dos PDFs escaneados está nos MD. A ND 2.1, por exemplo, tem cerca de 520 mil caracteres. **A qualidade desse OCR ainda não foi avaliada.**
- **Tamanho:** mediana de 34 mil caracteres, máximo de 890 mil.
- **Tabelas em HTML:** 99 MD usam `<table>`, cerca de 2.800 tabelas, e **cerca de 36% do texto fica dentro delas**. Muitas são **layout de página ou sumário**, não dados. Exemplo: o início de `02.111 OP_APET-001 – Controlador automático ... .md` é uma tabela com a "DISTRIBUIÇÃO AUTOMÁTICA DE CÓPIAS" e o sumário.
- **Imagens só como placeholder:** 67 MD têm `![image](image_1.png)` (cerca de 1.700 ocorrências), mas **os PNG não vieram no dataset**, então o conteúdo das figuras se perde.
- **Ruído repetido:** 55 MD têm linhas que se repetem 10 vezes ou mais no mesmo documento. Os padrões mais frequentes são:
  - `![image](image_1.png)` (31 docs)
  - "Classificação: Público" (25 docs)
  - "Distribuição S.A." (14 docs)
  - cabeçalhos de "LISTA DE MATERIAL"

## Relação com as perguntas de exemplo (`test.csv`)

Cerca de 20 das 40 perguntas de exemplo são sobre a CEMIG e citam:
- ND-5.30, ND-5.31, ND-5.35 e ND-3.3
- o Manual do APR Web
- o Plano de ocupação da Cemig Distribuição

Todos têm PDF e MD. Termos como "alimentador expresso" e "banco de dutos" aparecem nos MD.

## Primeiras conclusões (a validar)

- Os MD prontos são um bom ponto de partida e evitam reextrair 4.800 páginas, mas **precisam de limpeza**: tabelas de layout, cabeçalhos e rodapés repetidos, placeholders de imagem.
- Os documentos escaneados (sobretudo as NDs 2.1, 2.3, 2.4 e 2.10) são onde é mais provável precisar de **reextração ou OCR melhor**, dependendo da qualidade do texto nos MD.
- As especificações de 1 página são basicamente desenhos: pouco texto para aprender, com custo alto para tratar.
- As tabelas técnicas guardam muitos valores que podem virar pergunta; precisamos decidir como representá-las.

## Conferência manual

Abrir pelo menos um exemplo de cada item, confirmar e anotar o que estiver diferente.

- [ ] Contagens por pasta
- [ ] Norma longa com texto corrido (ex.: ND.5.31): comparar PDF × MD
- [ ] Especificação de 1 página / desenho técnico (ex.: AD_ES 28a)
- [ ] PDF com muitas tabelas (ex.: ND.5.5): as tabelas do MD estão corretas?
- [ ] PDF escaneado (ex.: ND 2.1): qualidade do OCR no MD
- [ ] PDF parcialmente escaneado (ex.: ND 2.10)
- [ ] Placeholders de imagem e ruído repetido nos MD
- [ ] Arquivos sem par (SMF.md e Formulário APR Web.pdf)
- [ ] Veredito por documento ou grupo: "MD serve" × "precisa reextrair"
- [ ] Problemas novos encontrados
