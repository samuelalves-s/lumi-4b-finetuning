"""Quebra um documento em trechos: uma seção por título Markdown; seções longas viram
vários trechos agrupando parágrafos inteiros (nunca corta parágrafo nem tabela)."""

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
        if not conteudo:
            continue
        if len(conteudo) <= max_caracteres:
            trechos.append((secao, conteudo))
            continue
        paragrafos = [p.strip() for p in SEPARADOR_PARAGRAFO.split(conteudo) if p.strip()]
        trechos.extend((secao, grupo) for grupo in _agrupar(paragrafos, max_caracteres))
    return trechos
