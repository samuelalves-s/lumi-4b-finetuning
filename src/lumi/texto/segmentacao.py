"""Quebra um documento em trechos: uma seção por título Markdown; seções longas viram
vários trechos agrupando parágrafos. Parágrafos maiores que o limite são quebrados por linha
(tabelas repetem o cabeçalho em cada pedaço); só uma linha sozinha maior que o limite fica inteira."""

import re

TITULO = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
SEPARADOR_PARAGRAFO = re.compile(r"\n\s*\n")


def _secoes(texto: str) -> list[tuple[str, str]]:
    secoes, titulo, linhas = [], "", []
    for linha in texto.split("\n"):
        m = TITULO.match(linha)
        if m:
            secoes.append((titulo, "\n".join(linhas)))
            titulo, linhas = m.group(1), [linha]
        else:
            linhas.append(linha)
    secoes.append((titulo, "\n".join(linhas)))
    return secoes


def _e_tabela(paragrafo: str) -> bool:
    linhas = paragrafo.split("\n")
    return len(linhas) > 2 and all(l.lstrip().startswith("|") for l in linhas)


def _quebrar(paragrafo: str, max_caracteres: int) -> list[str]:
    """Pedaços de até max_caracteres, cortando só entre linhas."""
    if len(paragrafo) <= max_caracteres:
        return [paragrafo]
    linhas = paragrafo.split("\n")
    cabecalho = "\n".join(linhas[:2]) if _e_tabela(paragrafo) else ""
    corpo = linhas[2:] if cabecalho else linhas
    pedacos, atual = [], cabecalho
    for linha in corpo:
        candidato = f"{atual}\n{linha}" if atual else linha
        if atual and atual != cabecalho and len(candidato) > max_caracteres:
            pedacos.append(atual)
            atual = f"{cabecalho}\n{linha}" if cabecalho else linha
        else:
            atual = candidato
    if atual and atual != cabecalho:
        pedacos.append(atual)
    return pedacos


def _agrupar(paragrafos: list[str], max_caracteres: int) -> list[str]:
    grupos, atual = [], ""
    for p in paragrafos:
        candidato = f"{atual}\n\n{p}" if atual else p
        if atual and len(candidato) > max_caracteres:
            grupos.append(atual)
            atual = p
        else:
            atual = candidato
    if atual:
        grupos.append(atual)
    return grupos


def segmentar(texto: str, max_caracteres: int) -> list[tuple[str, str]]:
    trechos = []
    for secao, conteudo in _secoes(texto):
        conteudo = conteudo.strip()
        linhas = conteudo.split("\n")
        corpo = "\n".join(linhas[1:]) if TITULO.match(linhas[0]) else conteudo
        if not corpo.strip():  # seção só com título (ex.: TÍTULO I seguido de Capítulo 1)
            continue
        if len(conteudo) <= max_caracteres:
            trechos.append((secao, conteudo))
            continue
        paragrafos = [p.strip() for p in SEPARADOR_PARAGRAFO.split(conteudo) if p.strip()]
        pedacos = [q for p in paragrafos for q in _quebrar(p, max_caracteres)]
        trechos.extend((secao, grupo) for grupo in _agrupar(pedacos, max_caracteres))
    return trechos
