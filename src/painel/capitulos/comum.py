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


def local(r: dict) -> dict:
    """Nome do município e sigla da UF do recorte, lidos das próprias consultas."""
    mun = uf = None
    q1a = r.get("Q1a")
    if q1a is not None and not q1a.empty:
        territorios = [t for t in q1a["territorio"].unique() if t != "Total carregado"]
        uf = next((t for t in territorios if len(t) == 2), None)
        mun = next((t for t in territorios if len(t) > 2), None)
    q6 = r.get("Q6")
    if q6 is not None and not q6.empty:
        mun, uf = mun or q6["municipio"].iloc[0], uf or q6["uf"].iloc[0]
    return {"municipio": mun or "o município", "uf": uf or "a UF"}


def na_ordem_das_redes(nomes) -> list:
    return sorted(nomes, key=lambda n: REDES.index(n) if n in REDES else len(REDES))


def intervalo(anos) -> str:
    anos = sorted(int(a) for a in anos)
    return str(anos[0]) if anos[0] == anos[-1] else f"{anos[0]} a {anos[-1]}"
