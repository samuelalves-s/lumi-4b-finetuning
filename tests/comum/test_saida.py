from pathlib import Path

import pytest

from lumi.comum.config import ErroLumi
from lumi.comum.saida import pasta_temporaria, publicar_saida, verificar_saida


def test_saida_usa_nome_da_config_e_nao_cria(tmp_path):
    s = verificar_saida(tmp_path, "texto", Path("configs/texto/v0.yaml"), False)
    assert s == tmp_path / "data" / "texto" / "v0" and not s.exists()


def test_saida_existente_recusa_e_aceita_com_sobrescrever(tmp_path):
    (tmp_path / "data" / "texto" / "v0").mkdir(parents=True)
    with pytest.raises(ErroLumi, match="--sobrescrever"):
        verificar_saida(tmp_path, "texto", Path("v0.yaml"), False)
    assert verificar_saida(tmp_path, "texto", Path("v0.yaml"), True).exists()


def test_publicar_substitui_sem_misturar(tmp_path):
    final = tmp_path / "v0"
    final.mkdir()
    (final / "velho.txt").write_text("x")
    tmp = pasta_temporaria(final)
    (tmp / "novo.txt").write_text("y")
    publicar_saida(tmp, final)
    assert sorted(p.name for p in final.iterdir()) == ["novo.txt"] and not tmp.exists()


def test_pasta_temporaria_apaga_sobra(tmp_path):
    final = tmp_path / "v0"
    tmp = pasta_temporaria(final)
    (tmp / "sobra.txt").write_text("x")
    assert list(pasta_temporaria(final).iterdir()) == []
