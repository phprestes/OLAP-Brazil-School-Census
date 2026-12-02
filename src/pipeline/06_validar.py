"""C2: verificações de src/sql/04_validar.sql; termina com erro se alguma acusar problema.

Uso: python src/pipeline/06_validar.py [--anos 2022-2025] [--data data] [--banco censo_dw] ...
Opções: python -m censo_dw --help. Lógica em censo_dw/; aqui só a ordem do pipeline.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # src/
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["validar", *sys.argv[1:]]))
