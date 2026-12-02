import io

import pandas as pd
from dash import dcc, html

from painel import app as painel_app
from painel import consultas
from painel.config import Config
from tests.unit.painel.test_capitulos import CSV
from tests.unit.painel.test_figuras import _componentes, _textos

MUNICIPIOS = [3548906, 3550308]
ANOS = [2022, 2023, 2024]
PADRAO = (3548906, 2024)


class BancoFalso:
    """Responde cada SQL do app com os CSVs dos testes de capítulos."""

    def __init__(self, vazio=False):
        self.vazio = vazio
        self.por_sql = {consultas.ler(n): pd.read_csv(io.StringIO(v)) for n, v in CSV.items()}
        self.por_sql[consultas.ler("municipios")] = pd.DataFrame(
            {"codmunicipio": MUNICIPIOS, "municipio": ["São Carlos", "São Paulo"], "uf": ["SP", "SP"]})
        self.por_sql[consultas.ler("anos")] = pd.DataFrame({"ano": ANOS})

    def consultar(self, sql, params=None):
        return pd.DataFrame() if self.vazio else self.por_sql[sql].copy()


CFG = Config(conninfo="dbname=nenhum", municipio_padrao=3548906)


def test_url_valida_escolhe_o_recorte():
    assert painel_app.ler_url("?municipio=3550308&ano=2023", MUNICIPIOS, ANOS, PADRAO) == (3550308, 2023)


def test_url_invalida_cai_no_padrao():
    assert painel_app.ler_url("?municipio=abc&ano=1900", MUNICIPIOS, ANOS, PADRAO) == PADRAO
    assert painel_app.ler_url("", MUNICIPIOS, ANOS, PADRAO) == PADRAO
    assert painel_app.ler_url("?municipio=3550308", MUNICIPIOS, ANOS, PADRAO) == (3550308, 2024)


def test_escreve_o_recorte_na_url():
    assert painel_app.escrever_url(3548906, 2024) == "?municipio=3548906&ano=2024"


def test_drill_down_da_q1_mostra_as_etapas_do_nivel():
    g = {"tipo": "barras", "titulo": "T", "categorias": ["Educação infantil", "Ensino fundamental"],
         "valores": [100.0, 300.0], "destaque": [False, True], "casas": 0,
         "drill": {"Ensino fundamental": {"categorias": ["Anos iniciais", "Anos finais"],
                                          "valores": [180.0, 120.0]}}}
    assert list(painel_app.drill_q1(g, "Ensino fundamental").data[0].y) == ["Anos iniciais", "Anos finais"]
    assert list(painel_app.drill_q1(g, None).data[0].y) == ["Educação infantil", "Ensino fundamental"]


def test_layout_lista_municipios_e_anos_do_banco():
    layout = painel_app.criar_app(BancoFalso(), CFG).layout()
    filtros = {c.id: c for c in _componentes(layout) if isinstance(c, dcc.Dropdown)}
    assert [o["value"] for o in filtros["municipio"].options] == MUNICIPIOS
    assert filtros["municipio"].options[0]["label"] == "São Carlos (SP)"
    assert [o["value"] for o in filtros["ano"].options] == [2024, 2023, 2022]
    assert (filtros["municipio"].value, filtros["ano"].value) == PADRAO


def test_banco_vazio_explica_como_carregar():
    layout = painel_app.criar_app(BancoFalso(vazio=True), CFG).layout()
    assert "carga" in _textos(layout)


def test_capitulos_do_recorte_e_grafico_da_q1_para_o_drill():
    filhos, q1 = painel_app.montar_capitulos(BancoFalso(), 3548906, 2025, "SP")
    assert isinstance(filhos[0], html.Nav)
    secoes = filhos[1:]
    assert [s.id for s in secoes] == ["Q1", "Q6", "Q4", "Q2", "Q5", "Q3", "Q7", "Q8"]
    assert "Ensino fundamental" in q1["drill"]
    assert any(isinstance(c, dcc.Graph) and c.id == painel_app.GRAFICO_Q1 for s in secoes for c in _componentes(s))


def test_indice_aponta_para_cada_capitulo():
    links = painel_app.indice([{"id": "Q1", "rotulo": "Retrato"}, {"id": "Q6", "rotulo": "Vagas"}])
    assert [(a.href, a.children) for a in _componentes(links) if isinstance(a, html.A)] == [
        ("#Q1", "Retrato"), ("#Q6", "Vagas")]


def test_url_invalida_e_reescrita_com_o_recorte_mostrado():
    assert painel_app.corrigir_url("?municipio=abc&ano=1900", 3548906, 2024) == "?municipio=3548906&ano=2024"
    assert painel_app.corrigir_url("", 3548906, 2024) == "?municipio=3548906&ano=2024"
    assert painel_app.corrigir_url("?municipio=3548906&ano=2024", 3548906, 2024) is None


class BancoFora:
    def consultar(self, sql, params=None):
        import psycopg
        raise psycopg.OperationalError("connection refused")


def test_banco_fora_do_ar_mostra_mensagem_na_pagina():
    assert "banco" in _textos(painel_app.criar_app(BancoFora(), CFG).layout()).lower()
    filhos, q1 = painel_app.montar_capitulos(BancoFora(), 3548906, 2024, "SP")
    assert q1 is None and "banco" in " ".join(_textos(f) for f in filhos).lower()


def test_recorte_desconhecido_volta_ao_padrao():
    filtros = {"municipios": MUNICIPIOS, "padrao": list(PADRAO), "ufs": {"3548906": "SP", "3550308": "SP"}}
    assert painel_app.recorte(3550308, filtros) == (3550308, "SP")
    assert painel_app.recorte(9999999, filtros) == (3548906, "SP")


def test_pool_limita_o_tempo_de_cada_consulta(monkeypatch):
    from painel import banco
    criado = {}

    class PoolFalso:
        def __init__(self, conninfo, **kw):
            criado.update(kw)
    monkeypatch.setattr(banco, "ConnectionPool", PoolFalso)
    try:
        banco.Banco("dbname=x").consultar("SELECT 1")
    except AttributeError:
        pass
    assert "statement_timeout" in criado["kwargs"]["options"]
