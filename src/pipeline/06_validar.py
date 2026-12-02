"""C2: verificações de src/sql/04_validar.sql; termina com erro se alguma acusar problema."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["validar", *sys.argv[1:]]))
