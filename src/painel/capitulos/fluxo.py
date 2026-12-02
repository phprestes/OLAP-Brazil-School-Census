"""Q2: o abandono nos anos finais do município é pior que o da UF, rede a rede?"""
from painel.capitulos.comum import ano_da_serie, contexto, destaque, tabela, valores
from painel.formato import porcentagem


def montar(r: dict, ano: int) -> dict:
    q = r["Q2"]
    ref = ano_da_serie(q, ano)
    recorte = q[q["ano"] == ref].pivot(index="dependencia", columns="nivel", values="abandono").dropna()
    redes = list(q[q["nivel"] == "Município"]["dependencia"].unique())
    diferenca = ((recorte["Município"] - recorte["UF"]).sort_values(ascending=False)
                 if {"Município", "UF"} <= set(recorte.columns) else recorte.iloc[0:0, 0])
    if len(diferenca) and diferenca.iloc[0] > 0:
        rede = diferenca.index[0]
        titulo = (f"Na rede {rede.lower()}, o abandono nos anos finais do município "
                  f"({porcentagem(recorte.loc[rede, 'Município'], 1)}) supera o da UF "
                  f"({porcentagem(recorte.loc[rede, 'UF'], 1)}) em {ref}")
    else:
        titulo = f"Em todas as redes, o abandono nos anos finais do município fica abaixo do da UF em {ref}"
    anos = sorted(q["ano"].unique())
    paineis = []
    for rede in redes:
        d = q[q["dependencia"] == rede].pivot(index="ano", columns="nivel", values="abandono").reindex(anos)
        paineis.append({"titulo": rede, "x": [int(a) for a in anos],
                        "series": [{**destaque("Município"), "valores": valores(d.get("Município", []))},
                                   {**contexto("UF"), "valores": valores(d.get("UF", []))}]})
    return {
        "titulo": titulo,
        "decisao": "Em que rede concentrar a busca ativa e o reforço para conter o abandono.",
        "graficos": [{"tipo": "linhas", "titulo": "Taxa de abandono nos anos finais (%)", "paineis": paineis,
                      "casas": 1, "sufixo": "%", "ano_destaque": ano}],
        "tabela": tabela(q.sort_values(["dependencia", "ano", "nivel"]),
                         {"dependencia": ("Rede", None), "ano": ("Ano", None), "nivel": ("Nível", None),
                          "abandono": ("Abandono (%)", 2), "distorcao": ("Distorção (%)", 2)}),
        "nota": "Q2, roll-up: taxas das escolas agregadas ao município e à UF, média ponderada pelas matrículas.",
    }
