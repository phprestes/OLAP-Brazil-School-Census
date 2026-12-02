"""Consultas Q1–Q8 parametrizadas pelo recorte escolhido no painel."""
from pathlib import Path

import pandas as pd

SQL = Path(__file__).with_name("sql")

# parâmetros de cada consulta; Q6 fica em 2022 e Q2, Q3 e Q4b cobrem todos os anos
PARAMETROS = {
    "Q1a": ("cod_municipio", "ano", "uf"),
    "Q1b": ("cod_municipio", "ano"),
    "Q2": ("cod_municipio", "uf"),
    "Q3": ("cod_municipio",),
    "Q4a": ("cod_municipio", "ano"),
    "Q4b": ("cod_municipio",),
    "Q5": ("cod_municipio", "ano"),
    "Q6": ("cod_municipio",),
    "Q7": ("cod_municipio", "ano"),
    "Q8": ("ano", "uf"),
}


def ler(nome: str) -> str:
    return (SQL / f"{nome}.sql").read_text(encoding="utf-8")


def resultados(db, cod_municipio: int, ano: int, uf: str) -> dict[str, pd.DataFrame]:
    recorte = {"cod_municipio": cod_municipio, "ano": ano, "uf": uf}
    return {nome: db.consultar(ler(nome), {p: recorte[p] for p in params})
            for nome, params in PARAMETROS.items()}


def municipios(db) -> pd.DataFrame:
    return db.consultar(ler("municipios"), {})


def anos(db) -> list[int]:
    df = db.consultar(ler("anos"), {})
    return [int(a) for a in df["ano"]] if not df.empty else []
