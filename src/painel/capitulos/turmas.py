"""Q3: como variam os vínculos de professores e as turmas da rede estadual."""
from painel.capitulos.comum import ano_da_serie, intervalo, na_ordem_das_redes, rede, tabela, valores
from painel.formato import lista, numero

FOCO = "Estadual"


def _variacao(v0, v1) -> str:
    d = (v1 - v0) / v0 * 100 if v0 else 0
    return f"{'+' if d > 0 else '−' if d < 0 else ''}{numero(abs(d))}%"


def _em(etapa: str) -> str:
    return ("nos " if etapa.startswith("Anos") else "no ") + etapa.lower().replace("ensino ", "")


def _titulo(q, ref: int, mun: str) -> str:
    nome = FOCO if FOCO in set(q["dependencia"]) else q["dependencia"].iloc[0]
    d = q[(q["dependencia"] == nome) & (q["ano"] <= ref)].sort_values("ano")
    etapas = list(dict.fromkeys(d["etapadetalhada"]))
    anos = sorted(d["ano"].unique())
    sujeito = f"Na rede {nome.lower()} de {mun}"
    if len(anos) == 1:
        partes = []
        for i, (e, g) in enumerate(d.groupby("etapadetalhada", sort=False)):
            v, t = numero(g["vinculos_docentes"].iloc[-1]), numero(g["turmas"].iloc[-1])
            partes.append(f"{v} vínculos de professores e {t} turmas {_em(e)}" if i == 0 else f"{v} e {t} {_em(e)}")
        return f"{sujeito}, {'; '.join(partes)}, em {anos[0]}"
    vinculos, turmas = [], []
    for e in etapas:
        g = d[d["etapadetalhada"] == e]
        vinculos.append(f"{_variacao(g['vinculos_docentes'].iloc[0], g['vinculos_docentes'].iloc[-1])} {_em(e)}")
        turmas.append(_variacao(g["turmas"].iloc[0], g["turmas"].iloc[-1]))
    return (f"{sujeito}, de {anos[0]} a {anos[-1]}, os vínculos de professores variaram "
            f"{lista(vinculos)}; as turmas, {lista(turmas)}")


def _grafico(q, coluna: str, titulo: str, anos, ano: int) -> dict:
    paineis = []
    for etapa in q["etapadetalhada"].unique():
        d = q[q["etapadetalhada"] == etapa].pivot(index="ano", columns="dependencia", values=coluna).reindex(anos)
        paineis.append({"titulo": etapa, "x": [int(a) for a in anos],
                        "series": [{**rede(nome), "valores": valores(d[nome])}
                                   for nome in na_ordem_das_redes(d.columns)]})
    return {"tipo": "linhas", "titulo": titulo, "paineis": paineis, "casas": 0, "ano_destaque": ano}


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q3"]
    anos = sorted(q["ano"].unique())
    return {
        "recorte": f"{onde['municipio']} · redes públicas · {intervalo(anos)}",
        "titulo": _titulo(q, ano_da_serie(q, ano), onde["municipio"]),
        "decisao": "Quantos professores contratar e quantas turmas abrir em cada rede.",
        "graficos": [_grafico(q, "vinculos_docentes", "Vínculos de professores por rede", anos, ano),
                     _grafico(q, "turmas", "Turmas por rede", anos, ano)],
        "tabela": tabela(q.sort_values(["etapadetalhada", "dependencia", "ano"]),
                         {"etapadetalhada": ("Etapa", None), "dependencia": ("Rede", None), "ano": ("Ano", None),
                          "turmas": ("Turmas", 0), "vinculos_docentes": ("Vínculos docentes", 0)}),
        "nota": "Q3, slice and dice: anos finais e médio, só as redes estadual e municipal. Um professor que dá "
                "aula em duas etapas conta um vínculo em cada uma.",
    }
