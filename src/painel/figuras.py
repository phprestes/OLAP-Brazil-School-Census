"""Gráficos Plotly e seções Dash a partir dos capítulos."""
from html import escape

import plotly.graph_objects as go
from dash import dcc, html
from plotly.subplots import make_subplots

from painel.estilo import CONTEXTO, CORES_REDE, DESTAQUE, TEXTO, TEXTO_2, layout_base
from painel.formato import numero


RANK = {nome: i for i, nome in enumerate(CORES_REDE)}


def _formato(g: dict, eixo: str) -> str:
    return f"%{{{eixo}:,.{g.get('casas', 0)}f}}{g.get('sufixo', '')}"


def _layout(fig: go.Figure, altura: int, **extra) -> go.Figure:
    fig.update_layout(**{**layout_base(), **extra}, height=altura)
    return fig


def barras(g: dict) -> go.Figure:
    destaque = g.get("destaque", [False] * len(g["valores"]))
    cores = [DESTAQUE if d else CONTEXTO for d in destaque]
    # só a barra que o título cita ganha o número; o resto fica no tooltip e na tabela
    rotulos = [f"{numero(v, g.get('casas', 0))}{g.get('sufixo', '')}" if d and v is not None else ""
               for v, d in zip(g["valores"], destaque)]
    fig = go.Figure(go.Bar(x=g["valores"], y=g["categorias"], orientation="h", marker_color=cores,
                           text=rotulos, textposition="outside", cliponaxis=False,
                           textfont={"color": TEXTO},
                           hovertemplate=f"%{{y}}: {_formato(g, 'x')}<extra></extra>"))
    if g.get("referencia"):
        ref = g["referencia"]
        fig.add_vline(x=ref["valor"], line_dash="dot", line_color=TEXTO_2,
                      annotation_text=ref["rotulo"], annotation_position="top")
    _layout(fig, 60 + 36 * len(g["categorias"]), showlegend=False)
    fig.update_yaxes(autorange="reversed")
    return fig


def _barras_por_rede(g: dict, modo: str) -> go.Figure:
    fig = go.Figure([go.Bar(x=s["valores"], y=g["categorias"], orientation="h", name=s["nome"],
                            marker_color=s["cor"],
                            hovertemplate=f"%{{fullData.name}}, %{{y}}: {_formato(g, 'x')}<extra></extra>")
                     for s in g["series"]])
    alturas = len(g["categorias"]) * (1 if modo == "stack" else len(g["series"]))
    # o Plotly inverte a legenda do empilhado; normal mantém a ordem fixa das redes
    _layout(fig, 90 + 24 * alturas + 12 * len(g["categorias"]), barmode=modo,
            legend={**layout_base()["legend"], "traceorder": "normal"})
    fig.update_yaxes(autorange="reversed")
    return fig


def empilhadas(g: dict) -> go.Figure:
    return _barras_por_rede({**g, "casas": g.get("casas", 0), "sufixo": g.get("sufixo", "%")}, "stack")


def agrupadas(g: dict) -> go.Figure:
    return _barras_por_rede(g, "group")


def linhas(g: dict) -> go.Figure:
    paineis = g["paineis"]
    fig = make_subplots(rows=1, cols=len(paineis), shared_yaxes=True,
                        subplot_titles=[p.get("titulo", "") for p in paineis])
    vistos = set()
    for col, p in enumerate(paineis, start=1):
        for s in p["series"]:
            fig.add_trace(go.Scatter(x=p["x"], y=s["valores"], name=s["nome"], mode="lines+markers",
                                     line_color=s["cor"], legendgroup=s["nome"],
                                     # a legenda segue a ordem fixa das redes, não a do primeiro painel
                                     legendrank=RANK.get(s["nome"], 1000),
                                     showlegend=None if s["nome"] not in vistos else False,
                                     hovertemplate=f"%{{fullData.name}}, %{{x}}: {_formato(g, 'y')}<extra></extra>"),
                          row=1, col=col)
            vistos.add(s["nome"])
        if g.get("ano_destaque") in p["x"]:
            fig.add_vline(x=g["ano_destaque"], line_dash="dot", line_color=TEXTO_2, row=1, col=col)
    _layout(fig, 340)
    # a legenda vai para a margem de cima, acima dos títulos dos painéis
    fig.update_layout(margin_t=72, legend={"yref": "container", "y": 0.99, "yanchor": "top"})
    fig.update_xaxes(dtick=1, tickformat="d")
    return fig


def dispersao(g: dict) -> go.Figure:
    # prioritárias em destaque e com nome; as demais em cinza; área = matrículas
    fig = go.Figure()
    maior = max(p["tamanho"] for p in g["pontos"])
    for prioritaria, cor, nome in [(False, CONTEXTO, "Demais escolas"), (True, DESTAQUE, "Prioritárias")]:
        pts = [p for p in g["pontos"] if p["destaque"] == prioritaria]
        # texto e tooltip do Plotly interpretam HTML; o nome da escola vem dos dados
        fig.add_trace(go.Scatter(
            x=[p["x"] for p in pts], y=[p["y"] for p in pts], name=nome,
            mode="markers+text" if prioritaria else "markers",
            marker={"color": cor, "size": [p["tamanho"] for p in pts], "sizemode": "area",
                    "sizeref": 2 * maior / 30 ** 2, "sizemin": 6, "opacity": 0.9,
                    "line": {"color": "white", "width": 1}},
            text=[escape(p["rotulo"]) if p.get("nome_visivel") else "" for p in pts] if prioritaria else None,
            textposition="middle right", textfont={"color": TEXTO, "size": 11},
            hovertext=["<br>".join([f"<b>{escape(p['rotulo'])}</b>", *map(escape, p["detalhe"])]) for p in pts],
            hovertemplate=f"%{{hovertext}}<br>{g['eixoX']} %{{x:,.1f}}, {g['eixoY']} %{{y:,.1f}}<extra></extra>"))
    ref = g["referencias"]
    fig.add_vline(x=ref["x"], line_dash="dot", line_color=TEXTO_2)
    fig.add_hline(y=ref["y"], line_dash="dot", line_color=TEXTO_2)
    _layout(fig, 420)
    fig.update_xaxes(title_text=g["eixoX"])
    fig.update_yaxes(title_text=g["eixoY"])
    return fig


FIGURAS = {"barras": barras, "empilhadas": empilhadas, "agrupadas": agrupadas, "linhas": linhas,
           "dispersao": dispersao}


def figura(g: dict) -> go.Figure:
    return FIGURAS[g["tipo"]](g)


def _indicadores(g: dict) -> html.Div:
    return html.Div(className="indicadores", children=[
        html.Div(className="indicador" + (" heroi" if i == 0 else ""), children=[
            html.Div(item["rotulo"], className="rotulo"), html.Div(item["valor"], className="valor"),
            *([html.Div(item["detalhe"], className="detalhe")] if item.get("detalhe") else [])])
        for i, item in enumerate(g["itens"])])


def _grafico(cid: str, i: int, g: dict):
    if g["tipo"] == "indicadores":
        return _indicadores(g)
    fig = figura(g)
    # responsive ajusta a largura; sem altura fixa no contêiner, o gráfico colapsa
    filhos = [html.Figcaption(g["titulo"]),
              dcc.Graph(id={"tipo": "grafico", "capitulo": cid, "i": i}, figure=fig,
                        style={"height": f"{fig.layout.height}px"},
                        config={"displayModeBar": False, "responsive": True})]
    if g.get("drill"):
        filhos.append(html.Button("Voltar aos níveis", id=f"{cid.lower()}-voltar", className="voltar"))
    return html.Figure(filhos, **{"aria-label": g["titulo"]})


def _tabela(t: dict, rotulo: str) -> html.Details:
    return html.Details([
        html.Summary(f"Ver os números: {rotulo.lower()}"),
        html.Table([html.Caption(rotulo), html.Thead(html.Tr([html.Th(c) for c in t["colunas"]])),
                    html.Tbody([html.Tr([html.Td(v) for v in linha]) for linha in t["linhas"]])])])


def secao(c: dict) -> html.Section:
    cabecalho = html.Div(" · ".join([c["id"], c["rotulo"], *([c["recorte"]] if c.get("recorte") else [])]),
                         className="capitulo-rotulo")
    if "aviso" in c:
        return html.Section(id=c["id"], className="capitulo", children=[
            cabecalho, html.P(c["aviso"], className="aviso")])
    return html.Section(id=c["id"], className="capitulo", children=[
        cabecalho,
        html.H2(c["titulo"]),
        *([html.P(c["subtitulo"], className="subtitulo")] if c.get("subtitulo") else []),
        html.Div(className="graficos", children=[_grafico(c["id"], i, g) for i, g in enumerate(c["graficos"])]),
        html.P([html.B("Decisão: "), c["decisao"]], className="decisao"),
        _tabela(c["tabela"], c["rotulo"]),
        html.P(c["nota"], className="nota"),
    ])
