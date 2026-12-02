"""E1: baixa F1 a F4 para data/01_bronze/arquivos, sem alterar os arquivos.

Uso: python src/pipeline/01_extrair.py [--anos 2022-2025] [--data data] [--banco censo_dw] ...
Opções: python -m censo_dw --help. Lógica em censo_dw/; aqui só a ordem do pipeline.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # src/
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["extrair", *sys.argv[1:]]))
