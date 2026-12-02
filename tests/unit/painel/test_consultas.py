from pathlib import Path

import pandas as pd

from painel import consultas


class BancoFalso:
    def __init__(self):
        self.chamadas = []

    def consultar(self, sql, params=None):
        self.chamadas.append((sql, params or {}))
        return pd.DataFrame()


NOMES = ["Q1a", "Q1b", "Q2", "Q3", "Q4a", "Q4b", "Q5", "Q6", "Q7", "Q8"]


def test_resultados_passa_o_recorte_a_cada_consulta():
    db = BancoFalso()
    r = consultas.resultados(db, 3550308, 2023, "SP")
    assert list(r) == NOMES
    params = dict(zip(NOMES, (p for _, p in db.chamadas)))
    assert params["Q1a"] == {"cod_municipio": 3550308, "ano": 2023, "uf": "SP"}
    assert params["Q2"] == {"cod_municipio": 3550308, "uf": "SP"}
    assert params["Q6"] == {"cod_municipio": 3550308}
    assert params["Q8"] == {"ano": 2023, "uf": "SP"}


def test_app_executa_o_sql_do_relatorio():
    raiz = Path(__file__).resolve().parents[3]
    assert consultas.arquivo() == raiz / "src" / "sql" / "03_consultas.sql"
    assert list(consultas.blocos()) == NOMES
    for nome in NOMES:
        sql = consultas.ler(nome)
        assert "%(" in sql and ":cod_municipio" not in sql and ":'uf'" not in sql and ":ano" not in sql


def test_variaveis_do_psql_viram_parametros_do_psycopg():
    assert consultas.para_psycopg("a = :cod_municipio AND b = :'uf' AND COALESCE(:ano, 1) AND x::numeric") == \
        "a = %(cod_municipio)s AND b = %(uf)s AND COALESCE(%(ano)s, 1) AND x::numeric"


def test_caminho_do_sql_vem_do_ambiente(monkeypatch, tmp_path):
    monkeypatch.setenv("PAINEL_SQL", str(tmp_path / "03_consultas.sql"))
    assert consultas.arquivo() == tmp_path / "03_consultas.sql"


def test_consultas_de_apoio_dos_filtros():
    db = BancoFalso()
    consultas.municipios(db)
    consultas.anos(db)
    assert [p for _, p in db.chamadas] == [{}, {}]
