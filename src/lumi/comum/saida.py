import shutil
from pathlib import Path

from lumi.comum.config import ErroLumi


def verificar_saida(base: Path, etapa: str, config_path: Path, sobrescrever: bool) -> Path:
    """Pasta final da etapa: data/<etapa>/<nome da config>. Não cria nada."""
    final = Path(base) / "data" / etapa / Path(config_path).stem
    if final.exists() and not sobrescrever:
        raise ErroLumi(f"a saída {final} já existe; use outra config (nova versão) ou --sobrescrever")
    return final


def pasta_temporaria(final: Path) -> Path:
    """Pasta onde a etapa grava antes de publicar; começa sempre vazia."""
    tmp = final.parent / f".{final.name}.tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    return tmp


def publicar_saida(temporaria: Path, final: Path) -> None:
    if final.exists():
        shutil.rmtree(final)
    temporaria.rename(final)
