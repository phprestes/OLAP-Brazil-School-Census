from dash import dcc, html

from painel import figuras
from painel.estilo import CONTEXTO, CORES_REDE, DESTAQUE


def _componentes(c):
    yield c
    filhos = getattr(c, "children", None)
    for f in filhos if isinstance(filhos, list) else [filhos] if filhos is not None else []:
        if isinstance(f, str):
            yield f
        else:
            yield from _componentes(f)


def _textos(c):
    return " ".join(x for x in _componentes(c) if isinstance(x, str))


BARRAS = {"tipo": "barras", "titulo": "T", "categorias": ["A", "B"], "valores": [50.0, 120.0],
          "destaque": [True, False], "referencia": {"valor": 100, "rotulo": "100%"}, "casas": 1, "sufixo": "%"}
LINHAS = {"tipo": "linhas", "titulo": "T", "ano_destaque": 2023, "casas": 0, "paineis": [
    {"titulo": "Anos finais", "x": [2022, 2023], "series": [
        {"nome": "Estadual", "cor": CORES_REDE["Estadual"], "valores": [1.0, 2.0]},
        {"nome": "Municipal", "cor": CORES_REDE["Municipal"], "valores": [3.0, None]}]},
    {"titulo": "Ensino médio", "x": [2022, 2023], "series": [
        {"nome": "Estadual", "cor": CORES_REDE["Estadual"], "valores": [4.0, 5.0]}]}]}


def test_barras_destacam_o_que_o_titulo_afirma():
    fig = figuras.figura(BARRAS)
    assert list(fig.data[0].marker.color) == [DESTAQUE, CONTEXTO]
    assert any(s.x0 == 100 for s in fig.layout.shapes)
    assert fig.layout.separators == ",."


def test_linhas_em_paineis_pequenos_com_a_cor_da_rede_e_o_ano_destacado():
    fig = figuras.figura(LINHAS)
    assert {t.name: t.line.color for t in fig.data} == {"Estadual": CORES_REDE["Estadual"],
                                                        "Municipal": CORES_REDE["Municipal"]}
    assert sum(t.showlegend is not False for t in fig.data) == 2
    assert sum(1 for s in fig.layout.shapes if s.x0 == 2023) == 2


def test_empilhadas_e_agrupadas():
    series = [{"nome": "Estadual", "cor": CORES_REDE["Estadual"], "valores": [60.0]},
              {"nome": "Privada", "cor": CORES_REDE["Privada"], "valores": [40.0]}]
    assert figuras.figura({"tipo": "empilhadas", "titulo": "T", "categorias": ["X"],
                           "series": series}).layout.barmode == "stack"
    fig = figuras.figura({"tipo": "agrupadas", "titulo": "T", "categorias": ["X"], "casas": 2,
                          "series": series})
    assert fig.layout.barmode == "group" and fig.data[1].marker.color == CORES_REDE["Privada"]


DISPERSAO = {"tipo": "dispersao", "titulo": "T", "eixoX": "IDEB", "eixoY": "Abandono (%)",
             "referencias": {"x": 5.0, "y": 1.0}, "pontos": [
                 {"x": 4.0, "y": 2.0, "rotulo": "ESCOLA <C>", "destaque": True, "detalhe": ["d"],
                  "nome_visivel": True, "tamanho": 300.0},
                 {"x": 6.0, "y": 0.5, "rotulo": "ESCOLA B", "destaque": False, "detalhe": [],
                  "nome_visivel": False, "tamanho": 200.0}]}


def test_dispersao_destaca_as_prioritarias_com_nome_e_escapa_o_tooltip():
    fig = figuras.figura(DISPERSAO)
    por_nome = {t.name: t for t in fig.data}
    prioritarias = por_nome["Prioritárias"]
    assert "ESCOLA &lt;C&gt;" in prioritarias.hovertext[0]
    assert prioritarias.marker.color == DESTAQUE and por_nome["Demais escolas"].marker.color == CONTEXTO
    assert list(prioritarias.text) == ["ESCOLA &lt;C&gt;"] and "text" in prioritarias.mode
    assert list(prioritarias.marker.size) == [300.0] and prioritarias.marker.sizemode == "area"
    assert len(fig.layout.shapes) == 2


def test_barras_rotulam_so_as_destacadas():
    assert list(figuras.figura(BARRAS).data[0].text) == ["50,0%", ""]


def test_empilhadas_mantem_a_ordem_das_redes_na_legenda():
    fig = figuras.figura({"tipo": "empilhadas", "titulo": "T", "categorias": ["X"], "series": [
        {"nome": "Estadual", "cor": CORES_REDE["Estadual"], "valores": [60.0]}]})
    assert fig.layout.legend.traceorder == "normal"


def test_eixos_numericos_com_milhar_brasileiro():
    assert figuras.figura(BARRAS).layout.xaxis.tickformat == ",~f"


def test_rotulo_do_capitulo_mostra_o_recorte():
    s = figuras.secao({**CAPITULO, "recorte": "São Carlos · anos finais"})
    assert "Q5 · Escolas prioritárias · São Carlos · anos finais" in _textos(s)


CAPITULO = {"id": "Q5", "rotulo": "Escolas prioritárias", "titulo": "2 escolas…", "subtitulo": "",
            "decisao": "Quais escolas apoiar.", "graficos": [BARRAS, LINHAS],
            "tabela": {"colunas": ["Escola"], "linhas": [["ESCOLA <C>"]]}, "nota": "Q5, drill-across."}


def test_secao_tem_titulo_decisao_graficos_tabela_e_nota():
    s = figuras.secao(CAPITULO)
    assert isinstance(s, html.Section) and s.id == "Q5"
    textos = _textos(s)
    assert "2 escolas…" in textos and "Quais escolas apoiar." in textos and "Q5, drill-across." in textos
    assert "ESCOLA <C>" in textos
    graficos = [c for c in _componentes(s) if isinstance(c, dcc.Graph)]
    assert [g.id for g in graficos] == [{"tipo": "grafico", "capitulo": "Q5", "i": 0},
                                        {"tipo": "grafico", "capitulo": "Q5", "i": 1}]


def test_secao_com_aviso_so_mostra_o_aviso():
    s = figuras.secao({"id": "Q7", "rotulo": "Salas e equipamentos", "aviso": "Sem dados."})
    assert "Sem dados." in _textos(s)
    assert not [c for c in _componentes(s) if isinstance(c, dcc.Graph)]


def test_indicadores_viram_cartoes():
    s = figuras.secao({**CAPITULO, "graficos": [{"tipo": "indicadores", "itens": [
        {"rotulo": "Matrículas", "valor": "400"}, {"rotulo": "Fundamental", "valor": "75%", "detalhe": "70% na UF"}]}]})
    assert "400" in _textos(s) and "70% na UF" in _textos(s)
    assert not [c for c in _componentes(s) if isinstance(c, dcc.Graph)]


def test_drill_tem_botao_de_voltar():
    s = figuras.secao({**CAPITULO, "id": "Q1", "graficos": [{**BARRAS, "drill": {"A": {"categorias": ["a1"],
                                                                                        "valores": [1.0]}}}]})
    botoes = [c for c in _componentes(s) if isinstance(c, html.Button)]
    assert [b.id for b in botoes] == ["q1-voltar"]


def test_todos_os_capitulos_viram_secoes():
    import io

    import pandas as pd

    from painel import capitulos
    from tests.unit.painel.test_capitulos import CSV
    resultados = {k: pd.read_csv(io.StringIO(v)) for k, v in CSV.items()}
    secoes = [figuras.secao(c) for c in capitulos.montar(resultados, 2025)]
    assert [s.id for s in secoes] == ["Q1", "Q6", "Q4", "Q3", "Q7", "Q2", "Q5", "Q8"]


def test_grafico_tem_a_altura_da_figura():
    s = figuras.secao(CAPITULO)
    for g in (c for c in _componentes(s) if isinstance(c, dcc.Graph)):
        assert g.style["height"] == f"{g.figure.layout.height}px"


def test_legenda_das_linhas_fica_acima_dos_titulos_dos_paineis():
    fig = figuras.figura(LINHAS)
    assert fig.layout.legend.yref == "container" and fig.layout.margin.t >= 64


def test_linhas_ordenam_a_legenda_pela_ordem_fixa_das_redes():
    fig = figuras.figura({**LINHAS, "paineis": [
        {"titulo": "A", "x": [2022], "series": [{"nome": "Municipal", "cor": CORES_REDE["Municipal"], "valores": [1.0]}]},
        {"titulo": "B", "x": [2022], "series": [{"nome": "Estadual", "cor": CORES_REDE["Estadual"], "valores": [2.0]}]}]})
    rank = {t.name: t.legendrank for t in fig.data}
    assert rank["Estadual"] < rank["Municipal"]
