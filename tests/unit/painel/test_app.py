import io

import pandas as pd
import pytest
from dash import dcc, html

from painel import app as painel_app
from painel import consultas, explorador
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
    assert [s.id for s in secoes] == ["Q1", "Q6", "Q4", "Q3", "Q7", "Q2", "Q5", "Q8"]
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


def _aba(layout, valor):
    return next(c for c in _componentes(layout) if isinstance(c, dcc.Tab) and c.value == valor)


def test_layout_tem_aba_do_explorador():
    layout = painel_app.criar_app(BancoFalso(), CFG).layout()
    abas = next(c for c in _componentes(layout) if isinstance(c, dcc.Tabs))
    assert abas.id == "aba" and abas.value == "capitulos"
    assert [t.value for t in abas.children] == ["capitulos", "explorar"]
    store = next(c for c in _componentes(layout) if isinstance(c, dcc.Store) and c.id == "exp-consulta")
    assert store.data == explorador.inicial(2024).como_dict()


def test_barra_de_municipio_so_nos_capitulos():
    layout = painel_app.criar_app(BancoFalso(), CFG).layout()
    ids = lambda aba: {i for c in _componentes(_aba(layout, aba)) if isinstance(i := getattr(c, "id", None), str)}  # noqa: E731
    assert "municipio" in ids("capitulos") and "municipio" not in ids("explorar")
    assert "exp-estrela" in ids("explorar")


def test_app_registra_callbacks_do_explorador():
    saidas = " ".join(painel_app.criar_app(BancoFalso(), CFG).callback_map)
    assert "exp-saida.children" in saidas and "exp-consulta.data" in saidas
    assert "exp-filtro-valores.options" in saidas


def test_controles_do_explorador_seguem_a_estrela():
    c = explorador.Consulta(4, "qtPessoas", "faixaEtaria.idade", None, {"tempo.ano": ["2022"]})
    ctl = explorador.controles(c)
    assert [o["value"] for o in ctl["medidas"]] == ["qtPessoas"]
    assert "escola.zona" not in [o["value"] for o in ctl["atributos"]]
    assert "Ano = 2022" in _textos(html.Div(ctl["etiquetas"]))


@pytest.mark.parametrize("gatilho, esperado", [
    ("exp-estrela", ("estrela", 3)),
    ("exp-girar", ("girar", None)),
    ("exp-subir", ("subir", None)),
    ("exp-filtro-valores", ("filtro", ("escola.zona", ["Rural"]))),
    ({"tipo": "exp-remover", "atributo": "tempo.ano"}, ("remover", "tempo.ano")),
    ({"tipo": "exp-descer", "valor": "SP"}, ("descer", "SP")),
    ({"tipo": "exp-grafico", "i": 0}, ("descer", "Ensino fundamental")),
    ("exp-filtro-sem-atributo", None),
    ("outro", None),
])
def test_traduz_o_gatilho_em_evento(gatilho, esperado):
    if gatilho == "exp-filtro-sem-atributo":
        assert explorador.traduzir("exp-filtro-valores", {"filtro_atributo": None, "filtro_valores": []}) is None
        return
    entradas = {"estrela": 3, "medida": "pcDocencias", "linhas": "etapa.nivel", "colunas": None,
                "filtro_atributo": "escola.zona", "filtro_valores": ["Rural"],
                "clique": {"points": [{"y": "Ensino fundamental"}]}}
    assert explorador.traduzir(gatilho, entradas) == esperado


def test_valores_do_filtro_e_consulta_no_mesmo_callback():
    # o Dash recusa ciclos entre callbacks diferentes; dentro de um só, aceita
    saidas = list(painel_app.criar_app(BancoFalso(), CFG).callback_map)
    com_valores = [s for s in saidas if "exp-filtro-valores.value" in s]
    assert len(com_valores) == 1 and "exp-consulta.data" in com_valores[0]


class BancoValores:
    """Responde a lista de valores de um atributo e falha em qualquer outra consulta."""

    def __init__(self, valores):
        self.valores = valores

    def consultar(self, sql, params=None):
        assert "AS valor" in sql, sql
        return pd.DataFrame({"valor": self.valores})


def _reagir(app):
    chave = next(k for k in app.callback_map if "exp-consulta.data" in k)
    return app.callback_map[chave]["callback"].__wrapped__


def _disparar(prop_id, valor):
    from dash._callback_context import context_value
    from dash._utils import AttributeDict
    context_value.set(AttributeDict(triggered_inputs=[{"prop_id": prop_id, "value": valor}]))


def test_escolher_atributo_ja_filtrado_traz_opcoes_e_valor_juntos():
    # o Dropdown apaga um valor ausente das opções; opções e valor vêm na mesma resposta
    app = painel_app.criar_app(BancoValores(["2023", "2024"]), CFG)
    _disparar("exp-filtro-atributo.value", "tempo.ano")
    saida = _reagir(app)(1, "qtMatriculas", "etapa.nivel", "escola.dependencia", None, None, ["2024"], "tempo.ano",
                         [], [], [], explorador.inicial(2024).como_dict())
    opcoes = [o["value"] for o in saida[9]]
    assert opcoes == ["2023", "2024"]
    assert saida[10] == ["2024"]


def test_filtro_ativo_entra_nas_opcoes_mesmo_sem_aparecer_no_banco():
    c = explorador.Consulta(1, "qtMatriculas", "etapa.nivel", None, {"escola.zona": ["Rural"]})
    assert [o["value"] for o in explorador.opcoes_de_valores(BancoValores(["Urbana"]), c, "escola.zona")] == [
        "Urbana", "Rural"]
