import pytest

from lumi.comum.config import ErroLumi
from lumi.texto.fontes import ler_aneel, ler_cemig


def test_ler_aneel_usa_titulo_e_corpo(raiz_falsa):
    docs = list(ler_aneel(raiz_falsa))
    assert len(docs) == 2 and docs[0].fonte == "aneel"
    assert docs[0].documento.startswith("Resolução Normativa nº 1172")
    assert "RESOLUÇÃO NORMATIVA" in docs[0].texto
    assert docs[0].origem.startswith("aneel/") and not docs[0].origem.startswith("/")


def test_ler_cemig_usa_nome_do_arquivo(raiz_falsa):
    docs = list(ler_cemig(raiz_falsa))
    assert [d.documento for d in docs] == ["AD_ES 28a – Cruzeta metálica", "ND 3.3 – Projetos de redes subterrâneas"]
    assert all(d.fonte == "cemig" for d in docs)


def test_pasta_ausente_cita_caminho(tmp_path):
    with pytest.raises(ErroLumi, match="aneel_regulatorio"):
        list(ler_aneel(tmp_path))
