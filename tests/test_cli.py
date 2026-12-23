import pytest

from lumi.__main__ import main


def test_ajuda_lista_etapas(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "texto" in capsys.readouterr().out


def test_metodo_inexistente_lista_disponiveis(tmp_path, capsys):
    cfg = tmp_path / "v0.yaml"
    cfg.write_text("metodo: nao_existe\n")
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 1
    err = capsys.readouterr().err
    assert "nao_existe" in err and "limpeza_minima" in err
    assert not (tmp_path / "data" / "texto" / "v0").exists()


def test_despacha_e_publica_saida(tmp_path, metodo_falso):
    cfg = tmp_path / "v0.yaml"
    cfg.write_text("metodo: falso\n")
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 0
    saida = tmp_path / "data" / "texto" / "v0"
    assert metodo_falso.config_recebida == {"metodo": "falso"}
    assert {p.name for p in saida.iterdir()} == {"ok.txt", "config.yaml", "proveniencia.json"}


def test_falha_no_metodo_preserva_saida_anterior(tmp_path, metodo_falso, metodo_que_falha):
    ok = tmp_path / "v0.yaml"
    ok.write_text("metodo: falso\n")
    assert main(["texto", "--config", str(ok)], base=tmp_path) == 0
    ok.write_text("metodo: quebra\n")  # mesmo nome de config, mesma pasta de saída
    with pytest.raises(RuntimeError):
        main(["texto", "--config", str(ok), "--sobrescrever"], base=tmp_path)
    saida = tmp_path / "data" / "texto" / "v0"
    assert (saida / "ok.txt").exists()
    assert not list(saida.parent.glob(".v0.tmp"))


def test_saida_existente_sem_sobrescrever_retorna_erro(tmp_path, metodo_falso, capsys):
    cfg = tmp_path / "v0.yaml"
    cfg.write_text("metodo: falso\n")
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 0
    assert main(["texto", "--config", str(cfg)], base=tmp_path) == 1
    assert "--sobrescrever" in capsys.readouterr().err


def test_propria_saida_nao_conta_como_alteracao(tmp_path, metodo_falso, monkeypatch):
    import json
    import subprocess

    repo = tmp_path / "repo"
    repo.mkdir()
    cfg = repo / "v0.yaml"
    cfg.write_text("metodo: falso\n")
    for cmd in (["init", "-q"], ["add", "v0.yaml"],
                ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", *cmd], cwd=repo, check=True)
    monkeypatch.chdir(repo)
    assert main(["texto", "--config", "v0.yaml"], base=repo) == 0
    prov = json.loads((repo / "data/texto/v0/proveniencia.json").read_text())
    assert prov["alteracoes_nao_commitadas"] is False
