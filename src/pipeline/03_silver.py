"""T1 a T3: limpeza, integração e despivotagem; grava data/02_silver."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from censo_dw.cli import main  # noqa: E402

sys.exit(main(["silver", *sys.argv[1:]]))
