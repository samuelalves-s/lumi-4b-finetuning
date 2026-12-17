import pytest

from lumi.comum.config import ErroLumi, carregar_config


def test_config_sem_metodo_da_erro_claro(tmp_path):
    p = tmp_path / "v0.yaml"
    p.write_text("fontes: [aneel]\n")
    with pytest.raises(ErroLumi, match="metodo"):
        carregar_config(p)


def test_config_le_yaml(tmp_path):
    p = tmp_path / "v0.yaml"
    p.write_text("metodo: limpeza_minima\nfontes: [aneel, cemig]\n")
    assert carregar_config(p) == {"metodo": "limpeza_minima", "fontes": ["aneel", "cemig"]}
