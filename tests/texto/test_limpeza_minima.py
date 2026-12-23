import json

import pytest

from lumi.__main__ import main
from lumi.comum.config import ErroLumi
from lumi.comum.contratos import CAMPOS_TRECHO
from lumi.comum.jsonl import ler_jsonl
from lumi.texto.limpeza_minima import executar


def _config(raiz, fontes=("aneel", "cemig")):
    return {"metodo": "limpeza_minima", "raiz_dados": str(raiz), "fontes": list(fontes),
            "min_repeticoes": 10, "max_caracteres": 4000}


def test_executar_gera_trechos_limpos(raiz_falsa, tmp_path):
    saida = tmp_path / "saida"
    saida.mkdir()
    executar(_config(raiz_falsa), saida)
    trechos = ler_jsonl(saida / "trechos.jsonl", CAMPOS_TRECHO)
    tudo = "\n".join(t["texto"] for t in trechos)
    for ruido in ("https://", "não substitui", "<table", "![image]", "Classificação: Público", "<div", "&nbsp;", "<br"):
        assert ruido not in tudo
    for conteudo in ("6.980", "Alimentador expresso", "13,8", "conteúdo da página", "centro da página"):
        assert conteudo in tudo
    assert all(t["texto"].strip() for t in trechos)
    assert len({t["id"] for t in trechos}) == len(trechos)
    est = json.loads((saida / "estatisticas.json").read_text())
    assert est["aneel"]["documentos"] == 2 and est["aneel"]["documentos_vazios"] == 1
    assert est["cemig"]["documentos"] == 2 and est["cemig"]["documentos_vazios"] == 1


def test_fonte_desconhecida(raiz_falsa, tmp_path):
    with pytest.raises(ErroLumi, match="aneel"):
        executar(_config(raiz_falsa, fontes=["ons"]), tmp_path)


def test_raiz_com_til_e_expandida(raiz_falsa, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(raiz_falsa.parent))
    executar(_config("~/" + raiz_falsa.name, fontes=["aneel"]), tmp_path)
    assert (tmp_path / "trechos.jsonl").exists()


def test_cli_ponta_a_ponta_e_raiz_errada_preserva_saida(raiz_falsa, tmp_path):
    cfg = tmp_path / "v0.yaml"
    cfg.write_text(f"metodo: limpeza_minima\nraiz_dados: {raiz_falsa}\nfontes: [aneel, cemig]\n"
                   "min_repeticoes: 10\nmax_caracteres: 4000\n")
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 0
    trechos = tmp_path / "data/texto/v0/trechos.jsonl"
    antes = trechos.read_text()
    cfg.write_text(cfg.read_text().replace(str(raiz_falsa), str(tmp_path / "nao_existe")))
    assert main(["texto", "--config", str(cfg), "--sobrescrever"], base=tmp_path) == 1
    assert trechos.read_text() == antes
    v1 = tmp_path / "v1.yaml"
    v1.write_text(cfg.read_text())
    assert main(["texto", "--config", str(v1)], base=tmp_path) == 1
    assert not (tmp_path / "data/texto/v1").exists()


def test_fonte_sem_documentos_da_erro(raiz_falsa, tmp_path):  # Final (Minor 3 → Important)
    for f in (raiz_falsa / "cemig/cemig/cemig/cemig/extracoes").iterdir():
        f.unlink()
    with pytest.raises(ErroLumi, match="cemig"):
        executar(_config(raiz_falsa), tmp_path)
