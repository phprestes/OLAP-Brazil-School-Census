"""Q3: quantas turmas cada rede mantém nos anos finais e no médio."""
from painel.capitulos.comum import ano_da_serie, rede, tabela, valores
from painel.formato import lista, minusculo, numero


def montar(r: dict, ano: int) -> dict:
    q = r["Q3"]
    ref = ano_da_serie(q, ano)
    recorte = q[q["ano"] == ref].groupby("dependencia")["turmas"].sum().sort_values(ascending=False)
    anos = sorted(q["ano"].unique())
    paineis = []
    for etapa in q["etapadetalhada"].unique():
        d = q[q["etapadetalhada"] == etapa].pivot(index="ano", columns="dependencia", values="turmas").reindex(anos)
        paineis.append({"titulo": etapa, "x": [int(a) for a in anos],
                        "series": [{**rede(nome), "valores": valores(d[nome])} for nome in d.columns]})
    etapas = lista([minusculo(e) for e in q["etapadetalhada"].unique()])
    return {
        "titulo": (f"A rede {recorte.index[0].lower()} mantém {numero(recorte.iloc[0])} das "
                   f"{numero(recorte.sum())} turmas de {etapas} em {ref}"),
        "decisao": "Quantos professores contratar e quantas turmas abrir em cada rede.",
        "graficos": [{"tipo": "linhas", "titulo": "Turmas por rede", "paineis": paineis, "casas": 0,
                      "ano_destaque": ano}],
        "tabela": tabela(q.sort_values(["etapadetalhada", "dependencia", "ano"]),
                         {"etapadetalhada": ("Etapa", None), "dependencia": ("Rede", None), "ano": ("Ano", None),
                          "turmas": ("Turmas", 0), "vinculos_docentes": ("Vínculos docentes", 0)}),
        "nota": "Q3, slice and dice: um município, anos finais e médio, redes estadual e municipal.",
    }
