"""Gráficos Plotly e seções Dash a partir dos capítulos."""
from html import escape

import plotly.graph_objects as go
from dash import dcc, html
from plotly.subplots import make_subplots

from painel.estilo import CONTEXTO, DESTAQUE, TEXTO_2, layout_base


def _formato(g: dict, eixo: str) -> str:
    return f"%{{{eixo}:,.{g.get('casas', 0)}f}}{g.get('sufixo', '')}"


def _layout(fig: go.Figure, altura: int, **extra) -> go.Figure:
    fig.update_layout(**layout_base(), height=altura, **extra)
    return fig


def barras(g: dict) -> go.Figure:
    cores = [DESTAQUE if d else CONTEXTO for d in g.get("destaque", [False] * len(g["valores"]))]
    fig = go.Figure(go.Bar(x=g["valores"], y=g["categorias"], orientation="h", marker_color=cores,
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
    _layout(fig, 90 + 24 * alturas + 12 * len(g["categorias"]), barmode=modo)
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
    # como na figura do relatório: cor = docências fora do grupo 1, área = matrículas
    fig = go.Figure()
    maior = max(p["tamanho"] for p in g["pontos"])
    for prioritaria, borda, nome in [(True, DESTAQUE, "Prioritárias"), (False, CONTEXTO, "Demais escolas")]:
        pts = [p for p in g["pontos"] if p["destaque"] == prioritaria]
        fig.add_trace(go.Scatter(
            x=[p["x"] for p in pts], y=[p["y"] for p in pts], mode="markers", name=nome,
            marker={"color": [p["cor"] for p in pts], "coloraxis": "coloraxis",
                    "size": [p["tamanho"] for p in pts], "sizemode": "area",
                    "sizeref": 2 * maior / 30 ** 2, "sizemin": 4,
                    "line": {"color": borda, "width": 2.5 if prioritaria else 0.5}},
            # o tooltip do Plotly interpreta HTML; o nome da escola vem dos dados
            text=["<br>".join([f"<b>{escape(p['rotulo'])}</b>", *map(escape, p["detalhe"])]) for p in pts],
            hovertemplate=f"%{{text}}<br>{g['eixoX']} %{{x:,.1f}}, {g['eixoY']} %{{y:,.1f}}<extra></extra>"))
    ref = g["referencias"]
    fig.add_vline(x=ref["x"], line_dash="dot", line_color=TEXTO_2)
    fig.add_hline(y=ref["y"], line_dash="dot", line_color=TEXTO_2)
    _layout(fig, 420, coloraxis={"colorscale": "Viridis", "colorbar": {"title": {"text": g["eixoCor"]}}})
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
    return html.Figure(filhos)


def _tabela(t: dict) -> html.Details:
    return html.Details([
        html.Summary("Ver os números"),
        html.Table([html.Thead(html.Tr([html.Th(c) for c in t["colunas"]])),
                    html.Tbody([html.Tr([html.Td(v) for v in linha]) for linha in t["linhas"]])])])


def secao(c: dict) -> html.Section:
    cabecalho = html.Div(f"{c['id']} · {c['rotulo']}", className="capitulo-rotulo")
    if "aviso" in c:
        return html.Section(id=c["id"], className="capitulo", children=[
            cabecalho, html.P(c["aviso"], className="aviso")])
    return html.Section(id=c["id"], className="capitulo", children=[
        cabecalho,
        html.H2(c["titulo"]),
        *([html.P(c["subtitulo"], className="subtitulo")] if c.get("subtitulo") else []),
        html.Div(className="graficos", children=[_grafico(c["id"], i, g) for i, g in enumerate(c["graficos"])]),
        html.P([html.B("Decisão: "), c["decisao"]], className="decisao"),
        _tabela(c["tabela"]),
        html.P(c["nota"], className="nota"),
    ])
