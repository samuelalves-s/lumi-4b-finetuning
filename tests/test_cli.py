import pytest

from lumi.__main__ import main


def test_ajuda_lista_etapas(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "texto" in capsys.readouterr().out
