"""E1: baixa F1 a F4 para data/01_bronze/arquivos, sem alterar os arquivos."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["extrair", *sys.argv[1:]]))
