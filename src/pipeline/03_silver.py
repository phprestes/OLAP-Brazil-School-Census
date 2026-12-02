"""T1 a T3: limpeza, integração e despivotagem; grava data/02_silver.

Uso: python src/pipeline/03_silver.py [--anos 2022-2025] [--data data] [--banco censo_dw] ...
Opções: python -m censo_dw --help. Lógica em censo_dw/; aqui só a ordem do pipeline.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # src/
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["silver", *sys.argv[1:]]))
