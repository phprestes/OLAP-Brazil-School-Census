"""Pool de conexões psycopg; cada consulta devolve um DataFrame."""
from decimal import Decimal

import pandas as pd
from psycopg_pool import ConnectionPool

TEMPO_MAXIMO_MS = 30_000
SEM_BANCO = "Não foi possível consultar o banco do painel. Confira se ele está no ar e recarregue a página."


def _numerica(serie: pd.Series) -> bool:
    valores = serie.dropna()
    return len(valores) > 0 and all(isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)
                                    for v in valores)


class Banco:
    def __init__(self, conninfo: str):
        self.conninfo = conninfo
        self._pool = None

    def consultar(self, sql: str, params: dict | None = None) -> pd.DataFrame:
        if self._pool is None:
            # abre na primeira consulta, para importar o app sem banco
            # um filtro que dispare uma consulta lenta não prende a conexão do pool
            self._pool = ConnectionPool(self.conninfo, min_size=1, max_size=4, open=True,
                                        kwargs={"options": f"-c statement_timeout={TEMPO_MAXIMO_MS}"})
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(sql, params or {})
            df = pd.DataFrame.from_records(cur.fetchall(), columns=[c.name for c in cur.description])
        # numeric chega como Decimal e NULL como None; float deixa as colunas iguais às do psql --csv
        for col in df.columns:
            if df[col].dtype == object and _numerica(df[col]):
                df[col] = df[col].astype(float)
            elif df[col].dtype == object:
                df[col] = df[col].where(df[col].notna(), float("nan"))
        return df

    def fechar(self):
        if self._pool is not None:
            self._pool.close()
            self._pool = None
