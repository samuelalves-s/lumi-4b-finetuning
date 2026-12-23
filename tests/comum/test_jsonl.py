import pytest

from lumi.comum.config import ErroLumi
from lumi.comum.contratos import CAMPOS_TRECHO
from lumi.comum.jsonl import escrever_jsonl, ler_jsonl


def test_ida_e_volta_com_acentos(tmp_path):
    r = [dict.fromkeys(CAMPOS_TRECHO, "Resolução nº 1.172")]
    assert escrever_jsonl(tmp_path / "t.jsonl", r, CAMPOS_TRECHO) == 1
    assert ler_jsonl(tmp_path / "t.jsonl", CAMPOS_TRECHO) == r
    assert "Resolução" in (tmp_path / "t.jsonl").read_text(encoding="utf-8")


def test_campo_faltando_da_erro(tmp_path):
    with pytest.raises(ErroLumi, match="texto"):
        escrever_jsonl(tmp_path / "t.jsonl", [{"id": "1"}], CAMPOS_TRECHO)


def test_leitura_com_campo_faltando_cita_linha(tmp_path):
    (tmp_path / "t.jsonl").write_text('{"id": "1"}\n', encoding="utf-8")
    with pytest.raises(ErroLumi, match="linha 1"):
        ler_jsonl(tmp_path / "t.jsonl", CAMPOS_TRECHO)
