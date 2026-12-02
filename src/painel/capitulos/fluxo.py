"""Q2: o abandono nos anos finais do município é pior que o da UF, rede a rede?"""
from painel.capitulos.comum import ano_da_serie, contexto, destaque, intervalo, tabela, valores
from painel.formato import porcentagem


def montar(r: dict, ano: int, onde: dict) -> dict:
    mun, uf = onde["municipio"], onde["uf"]
    q = r["Q2"]
    ref = ano_da_serie(q, ano)
    recorte = q[q["ano"] == ref].pivot(index="dependencia", columns="nivel", values="abandono").dropna()
    redes = list(q[q["nivel"] == "Município"]["dependencia"].unique())
    # comparado na casa decimal do título, para não chamar de maior o que aparece igual
    diferenca = ((recorte["Município"].round(1) - recorte["UF"].round(1)).sort_values(ascending=False)
                 if {"Município", "UF"} <= set(recorte.columns) else recorte.iloc[0:0, 0])
    if not len(diferenca):
        titulo = f"Não há abandono nos anos finais de {mun} e de {uf} para comparar em {ref}"
    elif diferenca.iloc[0] > 0:
        rede = diferenca.index[0]
        titulo = (f"Na rede {rede.lower()}, o abandono nos anos finais de {mun} "
                  f"({porcentagem(recorte.loc[rede, 'Município'], 1)}) supera o de {uf} "
                  f"({porcentagem(recorte.loc[rede, 'UF'], 1)}) em {ref}")
    elif diferenca.iloc[0] == 0:
        titulo = f"Em nenhuma rede o abandono nos anos finais de {mun} supera o de {uf} em {ref}"
    else:
        titulo = f"Em todas as redes, o abandono nos anos finais de {mun} fica abaixo do de {uf} em {ref}"
    anos = sorted(q["ano"].unique())
    paineis = []
    for rede in redes:
        d = q[q["dependencia"] == rede].pivot(index="ano", columns="nivel", values="abandono").reindex(anos)
        paineis.append({"titulo": rede, "x": [int(a) for a in anos],
                        "series": [{**destaque("Município"), "valores": valores(d.get("Município", []))},
                                   {**contexto("UF"), "valores": valores(d.get("UF", []))}]})
    return {
        "recorte": f"{mun} e {uf} · anos finais · {intervalo(anos)}",
        "titulo": titulo,
        "decisao": "Em que rede concentrar a busca ativa e o reforço para conter o abandono.",
        "graficos": [{"tipo": "linhas", "titulo": "Taxa de abandono nos anos finais (%)", "paineis": paineis,
                      "casas": 1, "sufixo": "%", "ano_destaque": ano}],
        "tabela": tabela(q.sort_values(["dependencia", "ano", "nivel"]),
                         {"dependencia": ("Rede", None), "ano": ("Ano", None), "nivel": ("Nível", None),
                          "abandono": ("Abandono (%)", 2), "distorcao": ("Distorção (%)", 2)}),
        "nota": "Q2, roll-up: taxas das escolas agregadas ao município e à UF, média ponderada pelas matrículas.",
    }
