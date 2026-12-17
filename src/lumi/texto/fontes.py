"""Leitores dos documentos brutos de cada fonte (estrutura de pastas do dataset do Kaggle)."""

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from lumi.comum.config import ErroLumi

PASTA_ANEEL = "aneel/aneel/aneel/aneel_regulatorio/documentos"
PASTA_CEMIG = "cemig/cemig/cemig/cemig/extracoes"


@dataclass
class Documento:
    fonte: str
    documento: str
    origem: str  # caminho relativo à raiz dos dados
    texto: str


def _pasta(raiz: Path, relativa: str) -> Path:
    pasta = Path(raiz) / relativa
    if not pasta.is_dir():
        raise ErroLumi(f"pasta de dados não encontrada: {pasta} (confira raiz_dados na config)")
    return pasta


def ler_aneel(raiz: Path) -> Iterator[Documento]:
    """Um documento por JSON: título do ato + corpo (texto do ato em Markdown)."""
    for arquivo in sorted(_pasta(raiz, PASTA_ANEEL).rglob("*.json")):
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        yield Documento("aneel", dados.get("titulo") or arquivo.stem,
                        str(arquivo.relative_to(raiz)), dados.get("corpo") or "")


def ler_cemig(raiz: Path) -> Iterator[Documento]:
    """Um documento por MD já extraído; o nome do arquivo identifica a norma."""
    for arquivo in sorted(_pasta(raiz, PASTA_CEMIG).glob("*.md")):
        yield Documento("cemig", arquivo.stem, str(arquivo.relative_to(raiz)),
                        arquivo.read_text(encoding="utf-8", errors="replace"))


LEITORES: dict[str, Callable[[Path], Iterator[Documento]]] = {"aneel": ler_aneel, "cemig": ler_cemig}
PASTAS = {"aneel": PASTA_ANEEL, "cemig": PASTA_CEMIG}


def verificar_fonte(raiz: Path, fonte: str) -> None:
    """Falha cedo (antes de escrever qualquer saída) se a pasta da fonte não existir."""
    _pasta(raiz, PASTAS[fonte])
