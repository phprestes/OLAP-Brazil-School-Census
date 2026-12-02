"""C2: executa sql/04_validar.sql; blocos [verificacao] com linhas são problemas."""
import pandas as pd

from censo_dw.comum import banco
from censo_dw.config import RAIZ
from censo_dw.log import log

ARQUIVO = RAIZ / "sql" / "04_validar.sql"
ROTULO = r"\[(verificacao|relatorio)\] (\w+)"


def executar(nome_banco: str) -> dict[str, pd.DataFrame]:
    """Imprime os relatórios e devolve as verificações que encontraram problemas."""
    problemas = {}
    for (tipo, nome), sql in banco.blocos(ARQUIVO, ROTULO):
        df = banco.consultar(nome_banco, sql)
        if tipo == "relatorio":
            log.info("%s\n%s\n", nome, df.to_string(index=False))
        elif df.empty:
            log.info("ok   %s", nome)
        else:
            log.error("FALHA %s: %d linhas\n%s\n", nome, len(df), df.head(20).to_string(index=False))
            problemas[nome] = df
    return problemas
