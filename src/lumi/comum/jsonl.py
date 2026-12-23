import json
from collections.abc import Iterable, Sequence
from pathlib import Path

from lumi.comum.config import ErroLumi


def _validar(registro: dict, campos: Sequence[str], onde: str) -> None:
    faltando = [c for c in campos if c not in registro]
    if faltando:
        raise ErroLumi(f"{onde}: faltam os campos {faltando}")


def escrever_jsonl(caminho: Path, registros: Iterable[dict], campos: Sequence[str]) -> int:
    n = 0
    with open(caminho, "w", encoding="utf-8") as f:
        for n, registro in enumerate(registros, 1):
            _validar(registro, campos, f"{caminho}, linha {n}")
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return n


def ler_jsonl(caminho: Path, campos: Sequence[str]) -> list[dict]:
    registros = []
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            if not linha.strip():
                continue
            registro = json.loads(linha)
            _validar(registro, campos, f"{caminho}, linha {n}")
            registros.append(registro)
    return registros
