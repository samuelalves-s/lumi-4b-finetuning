"""Método limpeza_minima: corpo dos JSON da ANEEL + MD da CEMIG com limpeza mínima, em trechos por seção."""

import json
from pathlib import Path

from lumi.comum.config import ErroLumi
from lumi.comum.contratos import CAMPOS_TRECHO
from lumi.comum.jsonl import escrever_jsonl
from lumi.texto import limpeza
from lumi.texto.fontes import LEITORES, Documento, verificar_fonte
from lumi.texto.segmentacao import segmentar


def _limpar(doc: Documento, config: dict) -> str:
    t = doc.texto
    if doc.fonte == "aneel":
        t = limpeza.remover_tags_html(limpeza.remover_rodape_aneel(limpeza.remover_links_md(t)))
    elif doc.fonte == "cemig":
        t = limpeza.tabelas_html_para_md(t)
        t = limpeza.remover_placeholders_imagem(t)
        t = limpeza.remover_tags_html(t)
        t = limpeza.remover_linhas_repetidas(t, config["min_repeticoes"])
    return limpeza.normalizar_espacos(t)


def executar(config: dict, saida: Path) -> None:
    raiz = Path(config["raiz_dados"]).expanduser()
    fontes = config["fontes"]
    desconhecidas = [f for f in fontes if f not in LEITORES]
    if desconhecidas:
        raise ErroLumi(f"fontes desconhecidas {desconhecidas}; disponíveis: {', '.join(LEITORES)}")
    for fonte in fontes:  # valida todas as pastas antes de escrever qualquer coisa
        verificar_fonte(raiz, fonte)

    estatisticas = {f: {"documentos": 0, "documentos_vazios": 0, "trechos": 0, "caracteres": 0} for f in fontes}

    def trechos():
        for fonte in fontes:
            est = estatisticas[fonte]
            for doc in LEITORES[fonte](raiz):
                est["documentos"] += 1
                partes = segmentar(_limpar(doc, config), config["max_caracteres"])
                if not partes:
                    est["documentos_vazios"] += 1
                for i, (secao, texto) in enumerate(partes):
                    est["trechos"] += 1
                    est["caracteres"] += len(texto)
                    yield {"id": f"{fonte}/{Path(doc.origem).stem}/{i:04d}", "fonte": fonte,
                           "documento": doc.documento, "secao": secao, "texto": texto, "origem": doc.origem}
            if est["documentos"] == 0:  # dados incompletos não podem virar uma saída "válida" vazia
                raise ErroLumi(f"a fonte '{fonte}' não tem nenhum documento em {raiz}; confira o download dos dados")

    escrever_jsonl(Path(saida) / "trechos.jsonl", trechos(), CAMPOS_TRECHO)
    (Path(saida) / "estatisticas.json").write_text(
        json.dumps(estatisticas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
