"""Um CSV por tabela, no formato que o \\copy do PostgreSQL espera."""
import shutil
from pathlib import Path

from pyspark.sql import DataFrame


def salvar_csv(df: DataFrame, pasta: Path, nome: str) -> int:
    """Cabeçalho, nulo como campo vazio e aspas escapadas por duplicação."""
    pasta.mkdir(parents=True, exist_ok=True)
    destino, tmp = pasta / f"{nome}.csv", pasta / f"_{nome}_spark"
    (df.coalesce(1).write.mode("overwrite")
       .option("header", True).option("escape", '"').option("dateFormat", "yyyy-MM-dd")
       .csv(str(tmp)))
    partes = [p for p in sorted(tmp.glob("part-*.csv")) if p.stat().st_size > 0]
    if partes:
        shutil.move(str(partes[0]), destino)
    else:
        destino.write_text(",".join(df.columns) + "\n", encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    with open(destino, encoding="utf-8") as f:
        return sum(1 for _ in f) - 1
