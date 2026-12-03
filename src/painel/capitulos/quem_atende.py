"""Q4: que rede atende cada etapa, e como isso muda no tempo."""
from painel.capitulos.comum import na_ordem_das_redes, rede, tabela, valores
from painel.formato import lista, minusculo


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q4a"].copy()
    redes = [n.lower() for n in na_ordem_das_redes(c.capitalize() for c in q.columns
                                                   if c in {"municipal", "estadual", "federal", "privada"})]
    q[redes] = q[redes].astype(float).fillna(0)
    maioria = {}
    for _, e in q.iterrows():
        total = e[redes].sum()
        lider = max(redes, key=lambda c: e[c])
        # a EJA atende outro público; o título fala só da educação regular, como no relatório
        if total and e[lider] > total / 2 and not e["etapadetalhada"].startswith("EJA"):
            maioria.setdefault(lider, []).append(minusculo(e["etapadetalhada"]))
    frases = [f"a {nome} em {lista(etapas)}" for nome, etapas in maioria.items()]
    titulo = ("Rede com mais da metade das matrículas: " + "; ".join(frases)) if frases else \
        "Nenhuma rede tem mais da metade das matrículas de uma etapa"
    graficos = [{"tipo": "empilhadas", "titulo": "Participação de cada rede nas matrículas (%)",
                 "categorias": list(q["etapadetalhada"]),
                 "series": [{**rede(c.capitalize()),
                             "valores": [float(v) for v in 100 * q[c] / q[redes].sum(axis=1)]}
                            for c in redes]}]
    q4b = r.get("Q4b")
    if q4b is not None and not q4b.empty:
        t = q4b.set_index("dependencia").dropna(axis=1, how="all")
        graficos.append({"tipo": "linhas", "titulo": "Matrículas nos anos finais por rede", "casas": 0,
                         "ano_destaque": ano,
                         "paineis": [{"x": [int(a) for a in t.columns],
                                      "series": [{**rede(nome), "valores": valores(linha)}
                                                 for nome, linha in t.loc[na_ordem_das_redes(t.index)].iterrows()]}]})
    return {
        "recorte": f"{onde['municipio']} · {int(q['ano'].max())}",
        "titulo": titulo,
        "decisao": "Repartir responsabilidades entre município e estado, etapa por etapa.",
        "graficos": graficos,
        "tabela": tabela(r["Q4a"], {"etapadetalhada": ("Etapa", None),
                                    **{c: (c.capitalize(), 0) for c in redes}}),
        "nota": f"Q4, pivot: as mesmas matrículas por etapa × rede e por rede × ano; a EJA fica fora do título. "
                f"{int(r['Q4a']['ano'].max())}.",
    }
