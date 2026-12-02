"""Consultas Q1–Q8: os mesmos blocos de src/sql/03_consultas.sql, com o recorte do painel."""
import os
import re
from pathlib import Path

import pandas as pd

SQL = Path(__file__).with_name("sql")
ROTULO = re.compile(r"\n-- ?-{20,}\n-- (Q\d+[ab]?)\b[^\n]*")
VARIAVEIS = ("cod_municipio", "uf", "ano")
# :nome e :'nome' do psql viram %(nome)s; o lookbehind preserva os casts (::numeric)
_VARIAVEL = re.compile(r"(?<!:):'?(" + "|".join(VARIAVEIS) + r")'?(?!\w)")


def arquivo() -> Path:
    # no container, src/sql é montado em /sql (compose.yaml)
    padrao = Path(__file__).resolve().parents[1] / "sql" / "03_consultas.sql"
    return Path(os.environ.get("PAINEL_SQL", padrao))


def para_psycopg(sql: str) -> str:
    return _VARIAVEL.sub(r"%(\1)s", sql)


def blocos() -> dict[str, str]:
    partes = ROTULO.split("\n" + arquivo().read_text(encoding="utf-8"))
    saida = {}
    for nome, corpo in zip(partes[1::2], partes[2::2]):
        sql = "\n".join(l for l in corpo.splitlines() if not l.strip().startswith("--"))
        saida[nome] = para_psycopg(sql.strip().rstrip(";").strip())
    return saida


def ler(nome: str) -> str:
    if (SQL / f"{nome}.sql").exists():
        return (SQL / f"{nome}.sql").read_text(encoding="utf-8")
    return blocos()[nome]


def resultados(db, cod_municipio: int, ano: int, uf: str) -> dict[str, pd.DataFrame]:
    recorte = {"cod_municipio": cod_municipio, "ano": ano, "uf": uf}
    return {nome: db.consultar(sql, {v: recorte[v] for v in VARIAVEIS if f"%({v})s" in sql})
            for nome, sql in blocos().items()}


def municipios(db) -> pd.DataFrame:
    return db.consultar(ler("municipios"), {})


def anos(db) -> list[int]:
    df = db.consultar(ler("anos"), {})
    return [int(a) for a in df["ano"]] if not df.empty else []
