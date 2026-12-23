"""CLI do pipeline: python -m lumi <etapa> --config <arquivo.yaml>."""

import argparse
import importlib
import shutil
import sys
from pathlib import Path

from lumi.comum.config import ErroLumi, carregar_config
from lumi.comum.proveniencia import estado_git, registrar_proveniencia
from lumi.comum.saida import pasta_temporaria, publicar_saida, verificar_saida

# etapa -> pacote onde ficam os métodos dela
ETAPAS = {"texto": "lumi.texto"}


def _resolver_metodo(etapa: str, metodo: str):
    pacote = importlib.import_module(ETAPAS[etapa])
    if metodo not in pacote.METODOS:
        disponiveis = ", ".join(pacote.METODOS)
        raise ErroLumi(f"método '{metodo}' não existe para a etapa '{etapa}'; disponíveis: {disponiveis}")
    return importlib.import_module(f"{ETAPAS[etapa]}.{metodo}")


def main(argv: list[str] | None = None, base: Path | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(prog="python -m lumi", description="Roda uma etapa do pipeline.")
    parser.add_argument("etapa", choices=sorted(ETAPAS), help="etapa a executar")
    parser.add_argument("--config", type=Path, required=True, help="arquivo YAML da etapa (o nome vira a versão da saída)")
    parser.add_argument("--sobrescrever", action="store_true", help="substitui a saída existente desta versão")
    args = parser.parse_args(argv)
    base = Path.cwd() if base is None else Path(base)

    temporaria = None
    try:
        config = carregar_config(args.config)
        metodo = _resolver_metodo(args.etapa, config["metodo"])
        final = verificar_saida(base, args.etapa, args.config, args.sobrescrever)
        estado = estado_git()
        temporaria = pasta_temporaria(final)
        metodo.executar(config, temporaria)
        registrar_proveniencia(temporaria, args.config, argv, estado)
        publicar_saida(temporaria, final)
    except ErroLumi as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    finally:
        if temporaria is not None and temporaria.exists():
            shutil.rmtree(temporaria)
    print(f"saída em {final}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
