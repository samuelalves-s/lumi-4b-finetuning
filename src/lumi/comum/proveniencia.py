import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def registrar_proveniencia(saida: Path, config_path: Path, argv: list[str]) -> None:
    """Guarda na saída a config usada e de onde ela veio (commit, data, comando)."""
    shutil.copyfile(config_path, Path(saida) / "config.yaml")
    status = _git("status", "--porcelain")
    info = {
        "commit": _git("rev-parse", "HEAD"),
        "alteracoes_nao_commitadas": None if status is None else bool(status),
        "data_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "comando": "python -m lumi " + " ".join(argv),
    }
    (Path(saida) / "proveniencia.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
