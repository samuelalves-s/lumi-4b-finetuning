from pathlib import Path

import yaml


class ErroLumi(Exception):
    """Erro esperado do pipeline: a CLI mostra só a mensagem, sem traceback."""


def carregar_config(caminho: Path) -> dict:
    caminho = Path(caminho)
    if not caminho.is_file():
        raise ErroLumi(f"config {caminho} não encontrada")
    config = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    if not isinstance(config, dict) or "metodo" not in config:
        raise ErroLumi(f"config {caminho} não tem a chave 'metodo'")
    return config
