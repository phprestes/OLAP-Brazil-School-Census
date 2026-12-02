"""Painel HTML das consultas: um capítulo por consulta, a partir de resultados/*.csv."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["painel", *sys.argv[1:]]))
