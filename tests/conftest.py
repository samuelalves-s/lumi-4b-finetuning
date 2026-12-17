import sys
import types

import pytest


def _registrar_metodo(monkeypatch, nome, executar):
    import lumi.texto

    modulo = types.ModuleType(f"lumi.texto.{nome}")
    modulo.executar = executar
    monkeypatch.setitem(sys.modules, f"lumi.texto.{nome}", modulo)
    monkeypatch.setattr(lumi.texto, "METODOS", (*lumi.texto.METODOS, nome))
    return modulo


@pytest.fixture
def metodo_falso(monkeypatch):
    """Método de teste: guarda a config recebida e grava ok.txt na saída."""

    def executar(config, saida):
        modulo.config_recebida = config
        (saida / "ok.txt").write_text("ok")

    modulo = _registrar_metodo(monkeypatch, "falso", executar)
    return modulo


@pytest.fixture
def metodo_que_falha(monkeypatch):
    def executar(config, saida):
        (saida / "parcial.txt").write_text("meio caminho")
        raise RuntimeError("falhou no meio")

    return _registrar_metodo(monkeypatch, "quebra", executar)


@pytest.fixture
def raiz_falsa(tmp_path):
    """Árvore com a mesma estrutura de pastas dos dados do Kaggle, com 2 docs por fonte."""
    import json

    raiz = tmp_path / "competicao"
    docs = raiz / "aneel/aneel/aneel/aneel_regulatorio/documentos/resolucao_normativa/2026"
    docs.mkdir(parents=True)
    (docs / "resolucao_normativa_1172_2026_1.json").write_text(json.dumps({
        "titulo": "Resolução Normativa nº 1172, 13/10/2026",
        "corpo": "## RESOLUÇÃO NORMATIVA ANEEL Nº 1.172\n\nAlterar a Portaria nº [6.980](https://leis.org/x).<br>Segunda linha.\n\n"
                 "Este texto não substitui o publicado no D.O. de 16.10.2026.",
    }), encoding="utf-8")
    (docs / "resolucao_normativa_1173_2026_2.json").write_text(json.dumps({
        "titulo": "Resolução Normativa nº 1173, 14/10/2026", "corpo": "",
    }), encoding="utf-8")

    extracoes = raiz / "cemig/cemig/cemig/cemig/extracoes"
    extracoes.mkdir(parents=True)
    repetido = "\n".join(f"Classificação: Público\nconteúdo da página {i}" for i in range(10))
    (extracoes / "ND 3.3 – Projetos de redes subterrâneas.md").write_text(
        "# 1. OBJETIVO\n\nAlimentador expresso é um alimentador sem cargas intermediárias.\n\n"
        "<table><tr><th>Item</th><th>Valor</th></tr><tr><td>Tensão</td><td>13,8</td></tr></table>\n\n"
        "![image](image_1.png)\n\n<div style=\"text-align: center;\">centro&nbsp;da página</div>\n\n" + repetido, encoding="utf-8")
    (extracoes / "AD_ES 28a – Cruzeta metálica.md").write_text("![image](image_1.png)\n", encoding="utf-8")
    return raiz
