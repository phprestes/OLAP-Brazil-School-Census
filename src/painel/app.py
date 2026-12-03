"""App Dash do painel: filtros de município e ano, capítulos Q1–Q8 e drill-down da Q1."""
import logging
from urllib.parse import parse_qs, urlencode

import plotly.graph_objects as go
import psycopg
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

from painel import capitulos, consultas, explorador, figuras
from painel.banco import SEM_BANCO, Banco
from painel.config import Config, carregar

log = logging.getLogger(__name__)

GRAFICO_Q1 = {"tipo": "grafico", "capitulo": "Q1", "i": 1}
FONTES = ("Fontes: microdados do Censo Escolar, Indicadores Educacionais e IDEB (INEP); "
          "SIDRA 9514 e API de Localidades (IBGE).")


def _inteiro(texto: str | None, validos: list[int], padrao: int) -> int:
    try:
        valor = int(texto)
    except (TypeError, ValueError):
        return padrao
    return valor if valor in validos else padrao


def ler_url(search: str | None, municipios: list[int], anos: list[int],
            padrao: tuple[int, int]) -> tuple[int, int]:
    q = parse_qs((search or "").lstrip("?"))
    return (_inteiro(q.get("municipio", [None])[0], municipios, padrao[0]),
            _inteiro(q.get("ano", [None])[0], anos, padrao[1]))


def escrever_url(municipio: int, ano: int) -> str:
    return "?" + urlencode({"municipio": municipio, "ano": ano})


def corrigir_url(search: str | None, municipio: int, ano: int) -> str | None:
    """A URL canônica do recorte mostrado, ou None se a barra de endereço já a tem."""
    canonica = escrever_url(municipio, ano)
    return None if (search or "") == canonica else canonica


def drill_q1(g: dict, nivel: str | None) -> go.Figure:
    if nivel is None or nivel not in g["drill"]:
        return figuras.barras(g)
    d = g["drill"][nivel]
    maior = max(d["valores"])
    return figuras.barras({"tipo": "barras", "categorias": d["categorias"], "valores": d["valores"],
                           "destaque": [v == maior for v in d["valores"]], "casas": 0})


def indice(caps: list[dict]) -> html.Nav:
    return html.Nav(className="indice", children=[html.A(c["rotulo"], href=f"#{c['id']}") for c in caps])


def _sem_banco() -> html.P:
    return html.P(SEM_BANCO, className="aviso")


def montar_capitulos(db, municipio: int, ano: int, uf: str) -> tuple[list, dict | None]:
    try:
        resultados = consultas.resultados(db, municipio, ano, uf)
    except psycopg.Error:
        log.exception("falha ao consultar o banco")
        return [_sem_banco()], None
    caps = capitulos.montar(resultados, ano)
    q1 = next((g for c in caps if c["id"] == "Q1" for g in c.get("graficos", []) if g.get("drill")), None)
    return [indice(caps), *[figuras.secao(c) for c in caps]], q1


def recorte(municipio, filtros: dict) -> tuple[int, str]:
    """O município pedido e a sua UF; um código fora da lista volta ao padrão."""
    if str(municipio) not in filtros["ufs"]:
        municipio = filtros["padrao"][0]
    return int(municipio), filtros["ufs"][str(municipio)]


def _cabecalho() -> html.Header:
    return html.Header([
        html.H1("Censo Escolar: o que os dados dizem ao município"),
        html.P("Oito análises para seis perguntas de gestão, respondidas pelo data warehouse do Censo Escolar (INEP e IBGE). "
               "Cada título é a resposta; o gráfico mostra a evidência e a tabela, os números. "
               "Em Explorar o cubo, as dimensões ficam livres."),
    ])


def layout(db, cfg: Config):
    try:
        municipios = consultas.municipios(db)
        anos = consultas.anos(db)
    except psycopg.Error:
        log.exception("falha ao consultar o banco")
        return html.Div([_cabecalho(), html.Main(_sem_banco())])
    if municipios.empty or not anos:
        return html.Div([_cabecalho(), html.Main(html.P(
            "O banco ainda não tem dados. Rode a carga (make painel-carga) e recarregue a página.",
            className="aviso"))])
    codigos = [int(c) for c in municipios["codmunicipio"]]
    padrao = (cfg.municipio_padrao if cfg.municipio_padrao in codigos else codigos[0], max(anos))
    opcoes = [{"label": f"{m.municipio} ({m.uf})", "value": int(m.codmunicipio)}
              for m in municipios.itertuples()]
    ufs = {str(int(m.codmunicipio)): m.uf for m in municipios.itertuples()}
    filtros = [
        html.Label(["Município", dcc.Dropdown(id="municipio", options=opcoes, value=padrao[0],
                                              clearable=False)]),
        html.Label(["Ano", dcc.Dropdown(id="ano", options=[{"label": str(a), "value": a}
                                                           for a in sorted(anos, reverse=True)],
                                        value=padrao[1], clearable=False)]),
    ]
    return html.Div([
        dcc.Location(id="url", refresh=False),
        dcc.Store(id="filtros", data={"municipios": codigos, "anos": anos, "padrao": padrao, "ufs": ufs}),
        dcc.Store(id="q1"),
        _cabecalho(),
        dcc.Tabs(id="aba", value="capitulos", className="abas", children=[
            # a barra de filtros fica fora do header para o sticky valer na aba inteira
            dcc.Tab(label="Capítulos", value="capitulos", className="aba", selected_className="aba-ativa", children=[
                html.Div(className="filtros", children=filtros),
                dcc.Loading(html.Main(id="capitulos"), type="dot")]),
            dcc.Tab(label="Explorar o cubo", value="explorar", className="aba", selected_className="aba-ativa",
                    children=[html.Main(explorador.layout(padrao[1]))]),
        ]),
        html.Footer(FONTES),
    ])


def criar_app(db=None, cfg: Config | None = None) -> Dash:
    cfg = cfg or carregar()
    db = db or Banco(cfg.conninfo)
    app = Dash(__name__, title="Censo Escolar: painel do município", suppress_callback_exceptions=True)
    # função: o banco só é consultado quando alguém abre a página
    app.layout = lambda: layout(db, cfg)
    explorador.registrar(app, db)

    @app.callback(Output("municipio", "value"), Output("ano", "value"), Output("url", "search"),
                  Input("url", "search"), Input("municipio", "value"), Input("ano", "value"),
                  State("filtros", "data"))
    def sincronizar(search, municipio, ano, filtros):
        if ctx.triggered_id in ("municipio", "ano"):
            return no_update, no_update, escrever_url(municipio, ano)
        m, a = ler_url(search, filtros["municipios"], filtros["anos"], tuple(filtros["padrao"]))
        return m, a, corrigir_url(search, m, a) or no_update

    @app.callback(Output("capitulos", "children"), Output("q1", "data"),
                  Input("municipio", "value"), Input("ano", "value"), State("filtros", "data"))
    def atualizar(municipio, ano, filtros):
        municipio, uf = recorte(municipio, filtros)
        ano = ano if ano in filtros["anos"] else filtros["padrao"][1]
        return montar_capitulos(db, municipio, ano, uf)

    @app.callback(Output(GRAFICO_Q1, "figure"),
                  Input(GRAFICO_Q1, "clickData"), Input("q1-voltar", "n_clicks"), State("q1", "data"),
                  prevent_initial_call=True)
    def detalhar(clique, _voltar, g):
        if not g:
            return no_update
        if ctx.triggered_id == "q1-voltar":
            return drill_q1(g, None)
        nivel = clique["points"][0]["y"] if clique else None
        return drill_q1(g, nivel) if nivel in g["drill"] else no_update

    return app


app = criar_app()
server = app.server
