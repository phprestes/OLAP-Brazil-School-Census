"""Q3: quantas turmas cada rede mantém nos anos finais e no médio."""
from painel.capitulos.comum import ano_da_serie, intervalo, na_ordem_das_redes, rede, tabela, valores
from painel.formato import lista, minusculo, numero


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q3"]
    ref = ano_da_serie(q, ano)
    recorte = q[q["ano"] == ref].groupby("dependencia")["turmas"].sum().sort_values(ascending=False)
    anos = sorted(q["ano"].unique())
    paineis = []
    for etapa in q["etapadetalhada"].unique():
        d = q[q["etapadetalhada"] == etapa].pivot(index="ano", columns="dependencia", values="turmas").reindex(anos)
        paineis.append({"titulo": etapa, "x": [int(a) for a in anos],
                        "series": [{**rede(nome), "valores": valores(d[nome])} for nome in na_ordem_das_redes(d.columns)]})
    etapas = lista([minusculo(e) for e in q["etapadetalhada"].unique()])
    return {
        "recorte": f"{onde['municipio']} · redes públicas · {intervalo(anos)}",
        "titulo": (f"A rede {recorte.index[0].lower()} mantém {numero(recorte.iloc[0])} das "
                   f"{numero(recorte.sum())} turmas públicas (estaduais e municipais) de {etapas} "
                   f"em {onde['municipio']}, {ref}"),
        "decisao": "Quantos professores contratar e quantas turmas abrir em cada rede.",
        "graficos": [{"tipo": "linhas", "titulo": "Turmas por rede", "paineis": paineis, "casas": 0,
                      "ano_destaque": ano}],
        "tabela": tabela(q.sort_values(["etapadetalhada", "dependencia", "ano"]),
                         {"etapadetalhada": ("Etapa", None), "dependencia": ("Rede", None), "ano": ("Ano", None),
                          "turmas": ("Turmas", 0), "vinculos_docentes": ("Vínculos docentes", 0)}),
        "nota": "Q3, slice and dice: anos finais e médio, só as redes estadual e municipal.",
    }
