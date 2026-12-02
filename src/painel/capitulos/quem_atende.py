"""Q4: que rede atende cada etapa, e como isso muda no tempo."""
from painel.capitulos.comum import rede, tabela, valores
from painel.formato import lista, minusculo


def montar(r: dict, ano: int) -> dict:
    q = r["Q4a"].fillna(0)
    redes = [c for c in ["municipal", "estadual", "federal", "privada"] if c in q.columns]
    dominante = {}
    for _, e in q.iterrows():
        dominante.setdefault(max(redes, key=lambda c: e[c]), []).append(minusculo(e["etapadetalhada"]))
    partes = [f"{'A rede ' if i == 0 else 'a '}{nome}{' lidera em ' if i == 0 else ', em '}{lista(etapas)}"
              for i, (nome, etapas) in enumerate(dominante.items())]
    graficos = [{"tipo": "empilhadas", "titulo": "Participação de cada rede nas matrículas (%)",
                 "categorias": list(q["etapadetalhada"]),
                 "series": [{**rede(c.capitalize()),
                             "valores": [float(v) for v in 100 * q[c] / q[redes].sum(axis=1)]}
                            for c in redes]}]
    q4b = r.get("Q4b")
    if q4b is not None and not q4b.empty:
        t = q4b.pivot(index="dependencia", columns="ano", values="matriculas").sort_index(axis=1)
        graficos.append({"tipo": "linhas", "titulo": "Matrículas nos anos finais por rede", "casas": 0,
                         "ano_destaque": ano,
                         "paineis": [{"x": [int(a) for a in t.columns],
                                      "series": [{**rede(nome), "valores": valores(linha)}
                                                 for nome, linha in t.iterrows()]}]})
    return {
        "titulo": "; ".join(partes),
        "decisao": "Repartir responsabilidades entre município e estado, etapa por etapa.",
        "graficos": graficos,
        "tabela": tabela(r["Q4a"], {"etapadetalhada": ("Etapa", None),
                                    **{c: (c.capitalize(), 0) for c in redes}}),
        "nota": f"Q4, pivot: as mesmas matrículas por etapa × rede e por rede × ano. "
                f"{int(r['Q4a']['ano'].max())}.",
    }
