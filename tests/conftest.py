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
