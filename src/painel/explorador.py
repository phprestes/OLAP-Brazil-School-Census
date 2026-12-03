"""Explorador do cubo: consulta livre sobre uma estrela, com as regras de agregação do modelo.

Regras e limites em docs/05-consultas.md, "Explorador do cubo".
"""
from dataclasses import asdict, dataclass, field, replace

import pandas as pd
import plotly.graph_objects as go
import psycopg
from dash import ALL, Input, Output, State, ctx, dcc, html, no_update

from painel import figuras
from painel.banco import SEM_BANCO
from painel.estilo import CONTEXTO, CORES_REDE, PALETA_CATEGORICA
from painel.formato import numero
from painel.cubo import ATRIBUTOS, ESTRELAS, FILHO, MEDIDAS, PAI, Atributo, atributos, chave, medidas


class ForaDoCatalogo(ValueError):
    """Estado que o catálogo não aceita; nada é executado."""


class Recusada(ValueError):
    """Agregação que o modelo proíbe; a mensagem diz como resolver."""


@dataclass
class Consulta:
    estrela: int
    medida: str
    linhas: str
    colunas: str | None = None
    filtros: dict[str, list[str]] = field(default_factory=dict)

    def como_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def de_dict(cls, d: dict) -> "Consulta":
        return cls(d["estrela"], d["medida"], d["linhas"], d.get("colunas"),
                   {k: list(v) for k, v in (d.get("filtros") or {}).items()})


# como explicar cada atributo que uma medida exige fixo
_FIXAR = {
    "etapa.etapaDetalhada": ("etapas", "a etapa", "uma etapa"),
    "tempo.ano": ("anos", "o ano", "um ano"),
    "grupoAdequacao.grupo": ("grupos de adequação", "o grupo", "um grupo"),
}


def fixos(c: Consulta) -> set[str]:
    eixos = {c.linhas, *([c.colunas] if c.colunas else [])}
    return eixos | {a for a, v in c.filtros.items() if len(v) == 1}


def _atributo(estrela: int, aid) -> Atributo:
    if not isinstance(aid, str) or aid not in ATRIBUTOS or ATRIBUTOS[aid].dimensao not in ESTRELAS[estrela].dimensoes:
        raise ForaDoCatalogo(f"atributo fora da estrela {estrela}: {aid!r}")
    return ATRIBUTOS[aid]


def _validar(c: Consulta):
    if not isinstance(c.estrela, int) or c.estrela not in ESTRELAS:
        raise ForaDoCatalogo(f"estrela desconhecida: {c.estrela!r}")
    if not isinstance(c.medida, str) or c.medida not in MEDIDAS or MEDIDAS[c.medida].estrela != c.estrela:
        raise ForaDoCatalogo(f"medida fora da estrela {c.estrela}: {c.medida!r}")
    _atributo(c.estrela, c.linhas)
    if c.colunas is not None:
        _atributo(c.estrela, c.colunas)
        if c.colunas == c.linhas:
            raise ForaDoCatalogo("linhas e colunas iguais")
    if not isinstance(c.filtros, dict):
        raise ForaDoCatalogo("filtros inválidos")
    for aid, valores in c.filtros.items():
        _atributo(c.estrela, aid)
        if not isinstance(valores, list) or not valores or not all(isinstance(v, str) for v in valores):
            raise ForaDoCatalogo(f"valores inválidos no filtro {aid}")
    m = MEDIDAS[c.medida]
    for aid in m.fixar:
        if aid not in fixos(c):
            plural, artigo, um = _FIXAR[aid]
            medida = m.rotulo[0].lower() + m.rotulo[1:]
            raise Recusada(f"Não dá para agregar {medida} entre {plural}: ponha {artigo} nas linhas ou nas "
                           f"colunas, ou filtre {um} só.")


def _de(estrela: int, dims: set[str]) -> str:
    e = ESTRELAS[estrela]
    partes = [f"FROM {e.fato} f"]
    partes += [f"JOIN {d} ON {d}.{chave(d)} = f.{chave(d)}" for d in e.dimensoes if d in dims]
    if e.peso_atendimento:
        # peso das médias das estrelas 2 e 3: a linha de atendimento da mesma escola, etapa e ano
        partes.append("JOIN atendimentoEscolar p ON p.chaveTempo = f.chaveTempo "
                      "AND p.chaveEscola = f.chaveEscola AND p.chaveEtapa = f.chaveEtapa")
    return "\n".join(partes)


def _agregacao(medida: str) -> str:
    m = MEDIDAS[medida]
    x = f"f.{m.coluna}"
    if m.peso is None:
        return f"SUM({x})"
    so = f"FILTER (WHERE {x} IS NOT NULL AND {m.peso} IS NOT NULL)"
    return f"SUM({x} * {m.peso}) {so} / NULLIF(SUM({m.peso}) {so}, 0)"


def gerar_sql(c: Consulta) -> tuple[str, dict]:
    _validar(c)
    lin = ATRIBUTOS[c.linhas]
    col = ATRIBUTOS[c.colunas] if c.colunas else None
    usados = [lin, *([col] if col else []), *(ATRIBUTOS[a] for a in c.filtros)]
    onde, params = [], {}
    for i, (aid, valores) in enumerate(c.filtros.items()):
        onde.append(f"({ATRIBUTOS[aid].expr})::text = ANY(%(f{i})s)")
        params[f"f{i}"] = list(valores)
    grupos = f"({lin.expr}" + (f", {col.expr})" if col else ")")
    sql = "\n".join([
        f"SELECT {lin.expr} AS linha, {col.expr if col else 'NULL'} AS coluna,",
        f"       GROUPING({lin.expr}) AS g_linha, {f'GROUPING({col.expr})' if col else '1'} AS g_coluna,",
        f"       {_agregacao(c.medida)} AS valor,",
        f"       {lin.ordem or 'NULL'} AS o_linha, {(col.ordem if col else None) or 'NULL'} AS o_coluna",
        _de(c.estrela, {a.dimensao for a in usados}),
        *(["WHERE " + "\n  AND ".join(onde)] if onde else []),
        f"GROUP BY CUBE {grupos}",
    ])
    return sql, params


def sql_valores(estrela: int, atributo: str) -> str:
    if estrela not in ESTRELAS:
        raise ForaDoCatalogo(f"estrela desconhecida: {estrela!r}")
    a = _atributo(estrela, atributo)
    return "\n".join([f"SELECT ({a.expr})::text AS valor", _de(estrela, {a.dimensao}),
                      f"GROUP BY {a.expr}", f"ORDER BY {a.ordem or 'MIN(' + a.expr + ')'}, 1"])


def inicial(ano: int) -> Consulta:
    return Consulta(1, "qtMatriculas", "etapa.nivel", "escola.dependencia", {"tempo.ano": [str(ano)]})


def _na_estrela(estrela: int, aid: str | None) -> bool:
    return aid in ATRIBUTOS and ATRIBUTOS[aid].dimensao in ESTRELAS[estrela].dimensoes


def aplicar(c: Consulta, evento: str, valor=None) -> Consulta:
    """O estado depois de uma ação do usuário; nunca altera c."""
    filtros = {k: list(v) for k, v in c.filtros.items()}
    if evento == "estrela":
        linhas = c.linhas if _na_estrela(valor, c.linhas) else atributos(valor)[0].id
        colunas = c.colunas if _na_estrela(valor, c.colunas) and c.colunas != linhas else None
        return Consulta(valor, medidas(valor)[0].id, linhas, colunas,
                        {k: v for k, v in filtros.items() if _na_estrela(valor, k)})
    if evento == "medida":
        return replace(c, medida=valor, filtros=filtros)
    if evento == "linhas":
        return replace(c, linhas=valor, colunas=None if valor == c.colunas else c.colunas, filtros=filtros)
    if evento == "colunas":
        return c if valor == c.linhas else replace(c, colunas=valor, filtros=filtros)
    if evento == "girar":
        return c if c.colunas is None else replace(c, linhas=c.colunas, colunas=c.linhas, filtros=filtros)
    if evento == "descer":
        filho = FILHO.get(c.linhas)
        if filho is None or not _na_estrela(c.estrela, filho) or filho == c.colunas:
            return c
        return replace(c, linhas=filho, filtros={**filtros, c.linhas: [str(valor)]})
    if evento == "subir":
        pai = PAI.get(c.linhas)
        if pai is None or pai == c.colunas:
            return c
        filtros.pop(pai, None)
        return replace(c, linhas=pai, filtros=filtros)
    if evento == "filtro":
        aid, valores = valor
        if valores:
            filtros[aid] = [str(v) for v in valores]
        else:
            filtros.pop(aid, None)
        return replace(c, filtros=filtros)
    if evento == "remover":
        filtros.pop(valor, None)
        return replace(c, filtros=filtros)
    return c


def operacao(antes: Consulta, depois: Consulta) -> str:
    """O nome da operação OLAP que leva de um estado ao outro."""
    if antes.estrela != depois.estrela:
        return "troca de estrela"
    if antes.medida != depois.medida:
        return "troca de medida"
    if (antes.linhas, antes.colunas) == (depois.colunas, depois.linhas):
        return "pivot"
    if depois.linhas == FILHO.get(antes.linhas) and antes.linhas in depois.filtros:
        return "drill-down"
    if depois.linhas == PAI.get(antes.linhas):
        return "roll-up"
    if (antes.linhas, antes.colunas) != (depois.linhas, depois.colunas):
        return "troca de eixo"
    mudou = [a for a in {*antes.filtros, *depois.filtros} if antes.filtros.get(a) != depois.filtros.get(a)]
    if not mudou:
        return ""
    if all(a not in depois.filtros for a in mudou):
        return "filtro removido"
    return "dice" if any(len(depois.filtros.get(a, [])) > 1 for a in mudou) else "slice"


def descrever(c: Consulta) -> str:
    m = MEDIDAS[c.medida]
    eixos = " × ".join(ATRIBUTOS[a].rotulo for a in [c.linhas, c.colunas] if a)
    texto = f"{m.rotulo} ({'soma' if m.peso is None else 'média ponderada'}) de {ESTRELAS[c.estrela].fato} por {eixos}"
    filtros = [f"{ATRIBUTOS[a].rotulo} = {v[0]}" if len(v) == 1 else f"{ATRIBUTOS[a].rotulo} em {', '.join(v)}"
               for a, v in c.filtros.items()]
    return texto + (", onde " + "; ".join(filtros) if filtros else "")


MAX_LINHAS, MAX_COLUNAS = 200, 12
# o gráfico tem menos espaço que a tabela; 8 é o máximo de cores categóricas distintas
MAX_CATEGORIAS, MAX_SERIES = 30, 8
TOTAL, NAO_INFORMADO = "Total", "Não informado"


@dataclass
class Pivo:
    linhas: list[str]
    colunas: list[str]
    valores: list[list[float | None]]
    omitidas_linhas: int = 0
    omitidas_colunas: int = 0


def _rotulo(v) -> str:
    return NAO_INFORMADO if v is None or (isinstance(v, float) and pd.isna(v)) else str(v)


def _num(v) -> float | None:
    return None if v is None or pd.isna(v) else float(v)


def _eixo(df: pd.DataFrame, valor: str, g: str, ordem: str, g_outro: str, limite: int) -> tuple[list[str], int]:
    """Os rótulos de um eixo na ordem natural, até o limite, ficando os de maior total."""
    d = df[df[g] == 0]
    total = {_rotulo(r[valor]): (_num(r["valor"]) or 0.0) for _, r in d[d[g_outro] == 1].iterrows()}
    ordem_de = {}
    for _, r in d.iterrows():
        ordem_de.setdefault(_rotulo(r[valor]), _num(r[ordem]))
    rotulos = list(ordem_de)
    omitidas = max(0, len(rotulos) - limite)
    if omitidas:
        rotulos = sorted(rotulos, key=lambda x: -total.get(x, 0.0))[:limite]
    # ordem natural quando existe; senão alfabética; "Não informado" por último
    rotulos.sort(key=lambda x: (x == NAO_INFORMADO, ordem_de[x] is None, ordem_de[x] or 0, x))
    return rotulos, omitidas


def pivotar(df: pd.DataFrame, c: Consulta) -> Pivo:
    if df.empty or not (df["g_linha"] == 0).any():
        return Pivo([], [], [])
    m = MEDIDAS[c.medida]
    sem_total_linha, sem_total_coluna = c.linhas in m.fixar, c.colunas in m.fixar
    linhas, omit_l = _eixo(df, "linha", "g_linha", "o_linha", "g_coluna", MAX_LINHAS)
    colunas, omit_c = _eixo(df, "coluna", "g_coluna", "o_coluna", "g_linha", MAX_COLUNAS) if c.colunas else ([], 0)
    celula = {}
    for _, r in df.iterrows():
        lin = TOTAL if r["g_linha"] == 1 else _rotulo(r["linha"])
        col = TOTAL if r["g_coluna"] == 1 else _rotulo(r["coluna"])
        celula[(lin, col)] = _num(r["valor"])

    def valor(lin, col):
        # um total que colapsa um atributo que a medida exige fixo não tem sentido
        if (lin == TOTAL and sem_total_linha) or (col == TOTAL and sem_total_coluna):
            return None
        return celula.get((lin, col))

    lins, cols = [*linhas, TOTAL], [*colunas, TOTAL]
    return Pivo(lins, cols, [[valor(lin, col) for col in cols] for lin in lins], omit_l, omit_c)


def _cor(c: Consulta, nome: str, i: int) -> str:
    if c.colunas == "escola.dependencia":
        return CORES_REDE.get(nome, CONTEXTO)
    return PALETA_CATEGORICA[i % len(PALETA_CATEGORICA)]


def _maiores(indices, total, limite: int) -> list[int]:
    """Os índices de maior total, até o limite, na ordem original."""
    indices = list(indices)
    if len(indices) <= limite:
        return indices
    return sorted(sorted(indices, key=lambda i: -(total(i) or 0.0))[:limite])


def grafico(p: Pivo, c: Consulta) -> go.Figure:
    m = MEDIDAS[c.medida]
    linhas = _maiores(range(len(p.linhas) - 1), lambda i: p.valores[i][-1], MAX_CATEGORIAS)
    categorias = [p.linhas[i] for i in linhas]
    if c.colunas:
        cols = _maiores(range(len(p.colunas) - 1), lambda j: p.valores[-1][j], MAX_SERIES)
        series = [{"nome": p.colunas[j], "cor": _cor(c, p.colunas[j], k), "valores": [p.valores[i][j] for i in linhas]}
                  for k, j in enumerate(cols)]
    else:
        series = [{"nome": m.rotulo, "cor": CONTEXTO, "valores": [p.valores[i][-1] for i in linhas]}]
    if c.linhas == "tempo.ano":
        fig = figuras.linhas({"paineis": [{"titulo": "", "x": [int(a) for a in categorias], "series": series}],
                              "casas": m.casas})
    else:
        fig = figuras.agrupadas({"categorias": categorias, "series": series, "casas": m.casas})
    # uma série só: o título já a nomeia
    return fig.update_layout(showlegend=bool(c.colunas))


def _celula(v, casas: int) -> str:
    return "–" if v is None else numero(v, casas)


def _tabela(p: Pivo, c: Consulta) -> html.Table:
    m = MEDIDAS[c.medida]
    filho = FILHO.get(c.linhas)
    desce = filho is not None and _na_estrela(c.estrela, filho) and filho != c.colunas

    def cabeca(rotulo):
        if desce and rotulo not in (TOTAL, NAO_INFORMADO):
            return html.Th(html.Button(rotulo, id={"tipo": "exp-descer", "valor": rotulo}, className="exp-descer",
                                       title=f"Detalhar {rotulo} ({ATRIBUTOS[filho].rotulo})"))
        return html.Th(rotulo)

    titulo = ATRIBUTOS[c.linhas].rotulo + (f" \\ {ATRIBUTOS[c.colunas].rotulo}" if c.colunas else "")
    return html.Table(className="exp-tabela", children=[
        html.Thead(html.Tr([html.Th(titulo), *[html.Th(col) for col in p.colunas]])),
        html.Tbody([html.Tr([cabeca(lin), *[html.Td(_celula(v, m.casas)) for v in linha]],
                            className="total" if lin == TOTAL else None)
                    for lin, linha in zip(p.linhas, p.valores)]),
    ])


def _aviso(texto: str) -> html.P:
    return html.P(texto, className="aviso")


def saida(db, c: Consulta) -> list:
    try:
        sql, params = gerar_sql(c)
    except Recusada as e:
        return [html.P(descrever(c), className="exp-descricao"), _aviso(str(e))]
    except ForaDoCatalogo:
        return [_aviso("Consulta inválida.")]
    try:
        df = db.consultar(sql, params)
    except psycopg.Error:
        return [_aviso(SEM_BANCO)]
    p = pivotar(df, c)
    cabecalho = [html.P(descrever(c), className="exp-descricao")]
    if not p.linhas:
        return [*cabecalho, _aviso("Sem dados para esta combinação.")]
    avisos = []
    if MEDIDAS[c.medida].soma_anos and len(c.filtros.get("tempo.ano", [])) != 1:
        avisos.append("Somar anos conta registros de vários Censos, não alunos distintos.")
    omitidas = [f"{n} {nome}" for n, nome in [(p.omitidas_linhas, "linhas"), (p.omitidas_colunas, "colunas")] if n]
    if omitidas:
        avisos.append(f"{' e '.join(omitidas)} omitidas (as de menor total); os totais incluem todas.")
    if len(p.linhas) - 1 > MAX_CATEGORIAS or len(p.colunas) - 1 > MAX_SERIES:
        avisos.append(f"O gráfico mostra até {MAX_CATEGORIAS} linhas e {MAX_SERIES} colunas; a tabela tem as demais.")
    fig = grafico(p, c)
    return [
        *cabecalho, *map(_aviso, avisos),
        html.Figure(dcc.Graph(id={"tipo": "exp-grafico", "i": 0}, figure=fig, style={"height": f"{fig.layout.height}px"},
                              config={"displayModeBar": False, "responsive": True})),
        html.Div(_tabela(p, c), className="exp-rolagem"),
        html.Details([html.Summary("Ver o SQL gerado"), html.Pre(sql, className="exp-sql"),
                      html.Pre(f"parâmetros: {params}", className="exp-sql")]),
    ]


def _opcoes(itens) -> list[dict]:
    return [{"label": i.rotulo, "value": i.id} for i in itens]


def _filtro_em_texto(aid: str, valores: list[str]) -> str:
    rotulo = ATRIBUTOS[aid].rotulo
    return f"{rotulo} = {valores[0]}" if len(valores) == 1 else f"{rotulo} em {', '.join(valores)}"


def controles(c: Consulta) -> dict:
    """Opções dos controles e etiquetas dos filtros ativos para o estado c."""
    return {
        "estrelas": [{"label": f"{e.id}. {e.rotulo}", "value": e.id} for e in ESTRELAS.values()],
        "medidas": _opcoes(medidas(c.estrela)),
        "atributos": _opcoes(atributos(c.estrela)),
        "etiquetas": [html.Span(className="exp-etiqueta", children=[
            _filtro_em_texto(a, v),
            html.Button("×", id={"tipo": "exp-remover", "atributo": a}, className="exp-remover",
                        title="Remover o filtro")]) for a, v in c.filtros.items()],
    }


_SIMPLES = {"exp-estrela": "estrela", "exp-medida": "medida", "exp-linhas": "linhas", "exp-colunas": "colunas"}


def traduzir(gatilho, entradas: dict) -> tuple | None:
    """O evento de aplicar() que corresponde ao controle que disparou o callback."""
    if isinstance(gatilho, dict):
        tipo = gatilho.get("tipo")
        if tipo == "exp-remover":
            return ("remover", gatilho.get("atributo"))
        if tipo == "exp-descer":
            return ("descer", gatilho.get("valor"))
        if tipo == "exp-grafico":
            # barras horizontais: a categoria clicada está no eixo y
            pontos = (entradas.get("clique") or {}).get("points") or []
            return ("descer", str(pontos[0]["y"])) if pontos else None
        return None
    if gatilho in _SIMPLES:
        return (_SIMPLES[gatilho], entradas[_SIMPLES[gatilho]])
    if gatilho in ("exp-girar", "exp-subir"):
        return ("girar" if gatilho == "exp-girar" else "subir", None)
    if gatilho == "exp-filtro-valores" and entradas.get("filtro_atributo"):
        return ("filtro", (entradas["filtro_atributo"], list(entradas.get("filtro_valores") or [])))
    return None


def _valores(db, estrela: int, atributo: str) -> list[str]:
    try:
        df = db.consultar(sql_valores(estrela, atributo))
    except (psycopg.Error, ForaDoCatalogo):
        return []
    return [str(v) for v in df["valor"].dropna()] if not df.empty else []


def opcoes_de_valores(db, c: Consulta, atributo: str | None) -> list[dict]:
    if not atributo or c.estrela not in ESTRELAS or not _na_estrela(c.estrela, atributo):
        return []
    valores = _valores(db, c.estrela, atributo)
    # o filtro ativo fica nas opções mesmo sem dado, para o Dropdown não apagá-lo
    valores += [v for v in c.filtros.get(atributo, []) if v not in valores]
    return [{"label": v, "value": v} for v in valores]


def ajustar_ano(c: Consulta, anos: list[str]) -> Consulta:
    """Mantém só os anos filtrados que a estrela tem; sem nenhum, usa o último dela."""
    filtrados = c.filtros.get("tempo.ano")
    if not filtrados or not anos:
        return c
    presentes = [a for a in filtrados if a in anos]
    return replace(c, filtros={**c.filtros, "tempo.ano": presentes or [anos[-1]]})


def _rotulado(rotulo: str, componente) -> html.Label:
    return html.Label([rotulo, componente])


def layout(ano: int) -> html.Section:
    c = inicial(ano)
    ctl = controles(c)
    return html.Section(className="explorador", children=[
        html.P("Escolha a estrela, a medida e os atributos das linhas e das colunas; filtre qualquer atributo. "
               "Clique num valor das linhas para descer na hierarquia. Cada medida segue a regra de agregação do "
               "modelo, e o SQL gerado fica no fim da página.", className="subtitulo"),
        html.Div(className="exp-controles", children=[
            _rotulado("Estrela", dcc.Dropdown(id="exp-estrela", options=ctl["estrelas"], value=c.estrela,
                                              clearable=False)),
            _rotulado("Medida", dcc.Dropdown(id="exp-medida", options=ctl["medidas"], value=c.medida,
                                             clearable=False)),
            _rotulado("Linhas", dcc.Dropdown(id="exp-linhas", options=ctl["atributos"], value=c.linhas,
                                             clearable=False)),
            _rotulado("Colunas", dcc.Dropdown(id="exp-colunas", options=ctl["atributos"], value=c.colunas,
                                              placeholder="nenhuma")),
            html.Div(className="exp-botoes", children=[
                html.Button("Girar (pivot)", id="exp-girar", className="voltar"),
                html.Button("Subir (roll-up)", id="exp-subir", className="voltar")]),
        ]),
        html.Div(className="exp-controles", children=[
            _rotulado("Filtrar por", dcc.Dropdown(id="exp-filtro-atributo", options=ctl["atributos"],
                                                  placeholder="escolha um atributo")),
            _rotulado("Valores (um: slice; vários: dice)", dcc.Dropdown(id="exp-filtro-valores", options=[],
                                                                        value=[], multi=True)),
        ]),
        html.Div(ctl["etiquetas"], id="exp-filtros-ativos", className="exp-filtros-ativos"),
        html.P(id="exp-operacao", className="exp-operacao"),
        dcc.Store(id="exp-consulta", data=c.como_dict()),
        dcc.Loading(html.Div(id="exp-saida"), type="dot"),
    ])


def _de_store(dados) -> Consulta | None:
    try:
        return Consulta.de_dict(dados)
    except (KeyError, TypeError, AttributeError, ValueError):
        return None


def registrar(app, db) -> None:
    @app.callback(
        Output("exp-consulta", "data"), Output("exp-estrela", "value"),
        Output("exp-medida", "options"), Output("exp-medida", "value"),
        Output("exp-linhas", "options"), Output("exp-linhas", "value"),
        Output("exp-colunas", "options"), Output("exp-colunas", "value"),
        Output("exp-filtro-atributo", "options"), Output("exp-filtro-valores", "options"),
        Output("exp-filtro-valores", "value"),
        Output("exp-filtros-ativos", "children"), Output("exp-operacao", "children"),
        Input("exp-estrela", "value"), Input("exp-medida", "value"), Input("exp-linhas", "value"),
        Input("exp-colunas", "value"), Input("exp-girar", "n_clicks"), Input("exp-subir", "n_clicks"),
        Input("exp-filtro-valores", "value"), Input("exp-filtro-atributo", "value"),
        Input({"tipo": "exp-remover", "atributo": ALL}, "n_clicks"),
        Input({"tipo": "exp-descer", "valor": ALL}, "n_clicks"), Input({"tipo": "exp-grafico", "i": ALL}, "clickData"),
        State("exp-consulta", "data"),
        prevent_initial_call=True)
    def reagir(estrela, medida, linhas, colunas, _girar, _subir, filtro_valores, filtro_atributo, _remover, _descer,
               _cliques, dados):
        gatilho, valor = ctx.triggered_id, ctx.triggered[0]["value"] if ctx.triggered else None
        # botões recém-desenhados disparam com n_clicks vazio; não são cliques
        if (isinstance(gatilho, dict) or gatilho in ("exp-girar", "exp-subir")) and not valor:
            return (no_update,) * 13
        antes = _de_store(dados)
        if gatilho == "exp-filtro-atributo":
            if antes is None:
                return (no_update,) * 13
            # opções e valor juntos: o Dropdown apaga o valor que não está nas opções
            atual = antes.filtros.get(filtro_atributo, []) if filtro_atributo else []
            return (*(no_update,) * 9, opcoes_de_valores(db, antes, filtro_atributo), atual, no_update, no_update)
        evento = traduzir(gatilho, {"estrela": estrela, "medida": medida, "linhas": linhas, "colunas": colunas,
                                    "filtro_atributo": filtro_atributo, "filtro_valores": filtro_valores,
                                    "clique": valor})
        if antes is None or evento is None:
            return (no_update,) * 13
        depois = aplicar(antes, *evento)
        if evento[0] == "estrela" and depois.estrela != antes.estrela:
            depois = ajustar_ano(depois, _valores(db, depois.estrela, "tempo.ano"))
        try:
            gerar_sql(depois)
        except ForaDoCatalogo:
            depois = antes
        except Recusada:
            pass
        ctl = controles(depois)
        mudou = depois != antes
        op = operacao(antes, depois)
        return (depois.como_dict() if mudou else no_update, depois.estrela, ctl["medidas"], depois.medida,
                ctl["atributos"], depois.linhas, ctl["atributos"], depois.colunas, ctl["atributos"],
                opcoes_de_valores(db, depois, filtro_atributo) if evento[0] == "estrela" else no_update,
                depois.filtros.get(filtro_atributo, []) if filtro_atributo else [],
                ctl["etiquetas"], (f"Última operação: {op}" if op else "") if mudou else no_update)

    @app.callback(Output("exp-saida", "children"), Input("exp-consulta", "data"))
    def mostrar(dados):
        c = _de_store(dados)
        return saida(db, c) if c is not None else [_aviso("Consulta inválida.")]
