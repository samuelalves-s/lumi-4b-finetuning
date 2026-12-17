"""Funções puras de limpeza de texto (str -> str), combinadas pelos métodos da etapa texto."""

import html
import io
import re
from collections import Counter

import pandas as pd

LINK_MD = re.compile(r"\[([^\]]*)\]\([^)]*\)")
IMAGEM_MD = re.compile(r"!\[[^\]]*\]\([^)]*\)")
# tabela fechada; ou, se faltar o </table> (acontece em alguns MD da CEMIG), até a próxima tabela ou o fim do texto
TABELA_HTML = re.compile(r"<table\b.*?(?:</table>|(?=<table\b)|\Z)", re.S | re.I)
TAG_HTML = re.compile(r"<[^>]+>")
TAG_TABELA_RESTANTE = re.compile(r"</?(?:table|thead|tbody|tfoot|tr|td|th)\b[^>]*(?:>|\Z)", re.I)  # \Z: tag cortada no fim do arquivo
RODAPE_ANEEL = re.compile(r"^\s*Este texto não substitui.*$", re.M)


def remover_links_md(texto: str) -> str:
    """[1.613](https://...) -> 1.613"""
    return LINK_MD.sub(r"\1", texto)


def remover_rodape_aneel(texto: str) -> str:
    return RODAPE_ANEEL.sub("", texto)


def remover_placeholders_imagem(texto: str) -> str:
    return IMAGEM_MD.sub("", texto)


def _cabecalho(coluna) -> str:
    """Achata cabeçalhos em várias linhas (MultiIndex) juntando os valores distintos."""
    partes = coluna if isinstance(coluna, tuple) else (coluna,)
    vistos = []
    for p in partes:
        p = "" if p is None or isinstance(p, int) or str(p).startswith("Unnamed:") else str(p).strip()
        if p and p not in vistos:
            vistos.append(p)
    return " / ".join(vistos)


def _texto_das_celulas(trecho_html: str) -> str:
    return html.unescape(TAG_HTML.sub("\n", trecho_html))


def _ler_como_texto(trecho_html: str) -> pd.DataFrame:
    """Lê a tabela sem nenhuma conversão numérica: '19,97' não pode virar 1997.
    Duas leituras porque os conversores precisam do número de colunas."""
    n = pd.read_html(io.StringIO(trecho_html), thousands=None)[0].shape[1]
    return pd.read_html(
        io.StringIO(trecho_html), thousands=None, keep_default_na=False,
        converters={i: str for i in range(n)},
    )[0]


def _tabela_para_md(trecho_html: str) -> str:
    if not re.search(r"</table>\s*$", trecho_html, re.I):  # sem fechamento: o pandas descartaria o texto solto
        return _texto_das_celulas(trecho_html)
    try:
        tabela = _ler_como_texto(trecho_html)
    except Exception:  # tabela malformada ou vazia: fica só o texto das células
        return _texto_das_celulas(trecho_html)
    if tabela.empty:
        return _texto_das_celulas(trecho_html)
    tabela.columns = [_cabecalho(c) for c in tabela.columns]
    return tabela.astype(str).to_markdown(index=False, disable_numparse=True)


def tabelas_html_para_md(texto: str) -> str:
    texto = TABELA_HTML.sub(lambda m: "\n" + _tabela_para_md(m.group(0)) + "\n", texto)
    # sobras de tabelas aninhadas (a interna fecha antes da externa): tira as tags, mantém o texto
    return TAG_TABELA_RESTANTE.sub("\n", texto)


def remover_linhas_repetidas(texto: str, min_repeticoes: int) -> str:
    """Remove linhas que se repetem min_repeticoes vezes ou mais (cabeçalhos, rodapés),
    exceto linhas de tabela Markdown, que são dados."""
    linhas = texto.split("\n")
    contagem = Counter(l.strip() for l in linhas)
    ruido = {l for l, n in contagem.items() if n >= min_repeticoes and l and not l.startswith("|")}
    return "\n".join(l for l in linhas if l.strip() not in ruido)


def normalizar_espacos(texto: str) -> str:
    linhas = [l.rstrip() for l in texto.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(linhas)).strip()
