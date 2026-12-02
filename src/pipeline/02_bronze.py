"""E2: grava os arquivos originais em Parquet (data/01_bronze/tabelas), tudo como texto."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["bronze", *sys.argv[1:]]))
