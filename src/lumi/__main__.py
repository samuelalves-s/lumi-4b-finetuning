"""CLI do pipeline: python -m lumi <etapa> --config <arquivo.yaml>."""

import argparse
import sys
from pathlib import Path

# etapa -> pacote onde ficam os métodos dela
ETAPAS = {"texto": "lumi.texto"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m lumi", description="Roda uma etapa do pipeline.")
    parser.add_argument("etapa", choices=sorted(ETAPAS), help="etapa a executar")
    parser.add_argument("--config", type=Path, required=True, help="arquivo YAML da etapa (o nome vira a versão da saída)")
    parser.add_argument("--sobrescrever", action="store_true", help="substitui a saída existente desta versão")
    parser.parse_args(argv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
