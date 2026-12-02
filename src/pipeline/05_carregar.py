"""C1: cria o banco se preciso e recarrega os CSVs da gold no PostgreSQL."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["carregar", *sys.argv[1:]]))
