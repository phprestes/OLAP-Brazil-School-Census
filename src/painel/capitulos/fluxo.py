"""Q2: a parcela de alunos atrasados da rede municipal fica acima da média da UF?"""
from painel.capitulos.comum import ano_da_serie, contexto, destaque, intervalo, na_ordem_das_redes, tabela, valores
from painel.estilo import CORES_REDE

FOCO = "Municipal"


def _titulo(q, ref: int, mun: str, uf: str) -> str:
    serie = lambda nivel: (q[(q["nivel"] == nivel) & (q["dependencia"] == FOCO) & (q["ano"] <= ref)]  # noqa: E731
                           .set_index("ano")["distorcao"].dropna())
    m, u = serie("Município"), serie("UF")
    anos = sorted(set(m.index) & set(u.index))
    if not anos:
        return f"Alunos atrasados (distorção idade-série) e abandono nos anos finais de {mun}, por rede"
    sujeito = f"Na rede municipal de {mun}, a parcela de alunos atrasados nos anos finais"
    sentido = ("cai" if m[anos[-1]] < m[anos[0]] else "sobe") if len(anos) > 1 else ""
    if m[anos[-1]] <= u[anos[-1]]:
        return f"{sujeito} {sentido + ' e ' if sentido else ''}fica abaixo da média de {uf} em {anos[-1]}"
    desde = anos[-1]
    for a in reversed(anos):
        if m[a] <= u[a]:
            break
        desde = a
    quando = f"desde {desde}" if desde != anos[-1] else f"em {desde}"
    return f"{sujeito} {sentido + ', mas ' if sentido else ''}fica acima da média de {uf} {quando}"


def _grafico(q, coluna: str, titulo: str, anos, ano: int) -> dict:
    redes = na_ordem_das_redes(q[q["nivel"] == "Município"]["dependencia"].unique())
    paineis = []
    for rede in sorted(redes, key=lambda r: r != FOCO):
        d = q[q["dependencia"] == rede].pivot(index="ano", columns="nivel", values=coluna).reindex(anos)
        local = destaque("Município") if rede == FOCO else {"nome": "Município", "cor": CORES_REDE.get(rede)}
        paineis.append({"titulo": rede, "x": [int(a) for a in anos],
                        "series": [{**local, "valores": valores(d.get("Município", []))},
                                   {**contexto("UF"), "valores": valores(d.get("UF", []))}]})
    return {"tipo": "linhas", "titulo": titulo, "paineis": paineis, "casas": 1, "sufixo": "%", "ano_destaque": ano}


def montar(r: dict, ano: int, onde: dict) -> dict:
    mun, uf = onde["municipio"], onde["uf"]
    q = r["Q2"]
    ref = ano_da_serie(q, ano)
    anos = sorted(q["ano"].unique())
    return {
        "recorte": f"{mun} e {uf} · anos finais · {intervalo(anos)}",
        "titulo": _titulo(q, ref, mun, uf),
        "decisao": "Em que rede concentrar reforço e busca ativa para reduzir o atraso escolar e o abandono.",
        "graficos": [_grafico(q, "distorcao", "Alunos atrasados nos anos finais (%)", anos, ano),
                     _grafico(q, "abandono", "Taxa de abandono nos anos finais (%)", anos, ano)],
        "tabela": tabela(q.sort_values(["dependencia", "ano", "nivel"]),
                         {"dependencia": ("Rede", None), "ano": ("Ano", None), "nivel": ("Nível", None),
                          "distorcao": ("Distorção (%)", 2), "abandono": ("Abandono (%)", 2)}),
        "nota": "Q2, roll-up: taxas das escolas agregadas ao município e à UF, média ponderada pelas matrículas. "
                "Alunos atrasados: distorção idade-série, dois anos ou mais acima da idade da série.",
    }
