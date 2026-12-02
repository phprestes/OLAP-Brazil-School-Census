"""Peças comuns aos capítulos."""
import pandas as pd

from painel.estilo import CONTEXTO, CORES_REDE, DESTAQUE
from painel.formato import numero

REDES = list(CORES_REDE)


def rede(nome: str) -> dict:
    return {"nome": nome, "cor": CORES_REDE.get(nome, CONTEXTO)}


def destaque(nome: str) -> dict:
    return {"nome": nome, "cor": DESTAQUE}


def contexto(nome: str) -> dict:
    return {"nome": nome, "cor": CONTEXTO}


def valores(serie) -> list:
    return [None if pd.isna(v) else float(v) for v in serie]


def tabela(df: pd.DataFrame, colunas: dict) -> dict:
    """colunas: coluna do DataFrame -> (cabeçalho, casas decimais ou None para texto)."""
    linhas = []
    for _, r in df.iterrows():
        linhas.append(["–" if pd.isna(r[col]) else (str(r[col]) if casas is None else numero(r[col], casas))
                       for col, (_, casas) in colunas.items()])
    return {"colunas": [c for c, _ in colunas.values()], "linhas": linhas}


def ano_da_serie(q: pd.DataFrame, ano: int) -> int:
    """O ano escolhido, se a série o tem; senão, o último da série."""
    anos = set(q["ano"].astype(int))
    return ano if ano in anos else max(anos)


def edicao_ideb(q: pd.DataFrame, ano: int) -> str:
    edicao = int(q["ano"].max())
    return f"Edição {edicao} do IDEB" + (f", a última até {ano}" if edicao != ano else "")
