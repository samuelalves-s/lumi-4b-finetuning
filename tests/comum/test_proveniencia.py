import json

from lumi.comum.proveniencia import registrar_proveniencia


def test_grava_config_e_proveniencia(tmp_path):
    cfg = tmp_path / "v0.yaml"
    cfg.write_text("metodo: x\n")
    registrar_proveniencia(tmp_path, cfg, ["texto", "--config", str(cfg)])
    assert (tmp_path / "config.yaml").read_text() == "metodo: x\n"
    p = json.loads((tmp_path / "proveniencia.json").read_text())
    assert set(p) >= {"commit", "alteracoes_nao_commitadas", "data_utc", "comando"}
