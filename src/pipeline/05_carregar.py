"""C1: cria o banco se preciso e recarrega os CSVs da gold no PostgreSQL.

Uso: python src/pipeline/05_carregar.py [--anos 2022-2025] [--data data] [--banco censo_dw] ...
Opções: python -m censo_dw --help. Lógica em censo_dw/; aqui só a ordem do pipeline.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # src/
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["carregar", *sys.argv[1:]]))
