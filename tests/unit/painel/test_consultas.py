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


def test_sql_do_app_nao_fixa_municipio_nem_uf():
    for nome in NOMES:
        sql = consultas.ler(nome)
        assert "3548906" not in sql and "'SP'" not in sql
        assert "%(" in sql


def test_consultas_de_apoio_dos_filtros():
    db = BancoFalso()
    consultas.municipios(db)
    consultas.anos(db)
    assert [p for _, p in db.chamadas] == [{}, {}]
