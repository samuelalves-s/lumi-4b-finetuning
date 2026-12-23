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
# tags HTML de verdade (letra logo após '<'); 'x < 5' e 'x<5' não casam
TAG_HTML_QUALQUER = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*(?:\s[^<>]*)?/?>")
FIM_DE_BLOCO = re.compile(r"</(?:li|p|div)>|<br\s*/?>", re.I)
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


def _preparar_celulas(trecho_html: str) -> str:
    """O pandas junta blocos dentro de uma célula sem separador ('<li>um</li><li>dois</li>' -> 'umdois').
    Marca o fim de cada bloco e preserva o sentido de sobrescrito/subscrito (m<sup>2</sup> -> m^2)."""
    t = FIM_DE_BLOCO.sub("; ", trecho_html)
    t = re.sub(r"<sup\b[^>]*>", "^", t, flags=re.I)
    t = re.sub(r"<sub\b[^>]*>", "_", t, flags=re.I)
    return re.sub(r";\s*(?=</t[dh]>)", "", t, flags=re.I)  # sem "; " sobrando no fim da célula


def _linha_md(celulas) -> str:
    return "| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ").strip() for c in celulas) + " |"


def _para_markdown(tabela: pd.DataFrame) -> str:
    """Markdown compacto: sem espaços de alinhamento (o tabulate inflava o texto em ~36%)."""
    linhas = [_linha_md(tabela.columns), "|" + "---|" * len(tabela.columns)]
    linhas += [_linha_md(linha) for linha in tabela.itertuples(index=False)]
    return "\n".join(linhas)


def _tabela_para_md(trecho_html: str) -> str:
    if not re.search(r"</table>\s*$", trecho_html, re.I):  # sem fechamento: o pandas descartaria o texto solto
        return _texto_das_celulas(trecho_html)
    try:
        tabela = _ler_como_texto(_preparar_celulas(trecho_html))
    except Exception:  # tabela malformada ou vazia: fica só o texto das células
        return _texto_das_celulas(trecho_html)
    if tabela.empty:
        return _texto_das_celulas(trecho_html)
    tabela.columns = [_cabecalho(c) for c in tabela.columns]
    return _para_markdown(tabela)


def tabelas_html_para_md(texto: str) -> str:
    texto = TABELA_HTML.sub(lambda m: "\n" + _tabela_para_md(m.group(0)) + "\n", texto)
    # sobras de tabelas aninhadas (a interna fecha antes da externa): tira as tags, mantém o texto
    return TAG_TABELA_RESTANTE.sub("\n", texto)


# linhas que nunca são ruído: títulos, tabelas, listas, delimitadores de LaTeX/código, citações
INICIO_ESTRUTURAL = ("#", "|", "-", "*", "+", "$", "`", "\\", ">")


def _pode_ser_ruido(linha: str) -> bool:
    """Cabeçalho/rodapé de página: texto com palavras, não estrutura Markdown nem valor solto."""
    return (len(linha) >= 10 and not linha.startswith(INICIO_ESTRUTURAL)
            and not linha.endswith(":") and re.search(r"[^\W\d_]{3}", linha) is not None)


def remover_linhas_repetidas(texto: str, min_repeticoes: int) -> str:
    """Remove linhas de cabeçalho/rodapé que se repetem min_repeticoes vezes ou mais.
    Títulos, tabelas, listas, delimitadores e valores curtos são sempre mantidos."""
    linhas = texto.split("\n")
    contagem = Counter(l.strip() for l in linhas)
    ruido = {l for l, n in contagem.items() if n >= min_repeticoes and _pode_ser_ruido(l)}
    return "\n".join(l for l in linhas if l.strip() not in ruido)


def normalizar_espacos(texto: str) -> str:
    linhas = [l.rstrip() for l in texto.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(linhas)).strip()


def remover_tags_html(texto: str) -> str:
    """Tira tags de layout que sobram (div, br, span, strong...) mantendo o texto, e decodifica entidades."""
    texto = FIM_DE_BLOCO.sub("\n", texto)
    return html.unescape(TAG_HTML_QUALQUER.sub("", texto)).replace("\xa0", " ")
