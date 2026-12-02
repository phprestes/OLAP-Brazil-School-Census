"""Consultas Q1 a Q8: tabelas em resultados/ e gráficos em docs/relatorio/02/figuras."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["consultas", *sys.argv[1:]]))
