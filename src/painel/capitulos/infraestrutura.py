"""Q8: IDEB e abandono por perfil de infraestrutura (biblioteca × banda larga) e rede, na UF."""
from painel.capitulos.comum import REDES, edicao_ideb, rede, tabela, valores
from painel.formato import porcentagem

# perfis com poucas escolas ficam só na tabela, para não parecerem tendência
MIN_ESCOLAS = 10
COMPLETO, NENHUM = "com biblioteca / com banda larga", "sem biblioteca / sem banda larga"
CURTO = {COMPLETO: "Biblioteca e banda larga", "com biblioteca / sem banda larga": "Só biblioteca",
         "sem biblioteca / com banda larga": "Só banda larga", NENHUM: "Nenhum dos dois"}


def _curto(perfil: str) -> str:
    return CURTO.get(perfil, perfil[0].upper() + perfil[1:])


def _comparacoes(grafico) -> list[tuple[str, str, float, float]]:
    """(rede, sentido, abandono com os dois, abandono sem nenhum) nas redes que têm os dois perfis."""
    saida = []
    for nome in ["Municipal", "Estadual"]:
        d = grafico[grafico["dependencia"] == nome].set_index("perfil")
        if COMPLETO in d.index and NENHUM in d.index:
            com, sem = d.loc[COMPLETO, "abandono"], d.loc[NENHUM, "abandono"]
            sentido = "menor" if round(com, 1) < round(sem, 1) else "maior" if round(com, 1) > round(sem, 1) \
                else "igual"
            saida.append((nome.lower(), sentido, com, sem))
    return saida


def _titulo(comparacoes, uf: str, edicao: int) -> str:
    par = lambda c: f"{porcentagem(c[2], 1)} contra {porcentagem(c[3], 1)}"  # noqa: E731
    if not comparacoes:
        return f"Em {uf}, IDEB e abandono nos anos finais por perfil de infraestrutura, {edicao}"
    if len(comparacoes) == 1:
        c = comparacoes[0]
        return (f"Em {uf}, na rede {c[0]}, escolas com biblioteca e banda larga têm abandono {c[1]}: "
                f"{porcentagem(c[2], 1)}, contra {porcentagem(c[3], 1)} nas que não têm nenhum dos dois")
    (r1, s1, *_), (r2, s2, *_) = comparacoes
    if s1 == s2:
        return (f"Em {uf}, escolas com biblioteca e banda larga têm abandono {s1} nas redes {r1} "
                f"({par(comparacoes[0])}) e {r2} ({par(comparacoes[1])})")
    return (f"Em {uf}, escolas com biblioteca e banda larga têm abandono {s1} na rede {r1} "
            f"({par(comparacoes[0])}), mas {s2} na {r2} ({par(comparacoes[1])})")


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q8"]
    edicao = int(q["ano"].max())
    grafico = q[q["escolas_ideb"] >= MIN_ESCOLAS]
    ordem = list(CURTO)
    perfis = sorted(grafico["perfil"].unique(), key=lambda p: (ordem.index(p) if p in ordem else len(ordem), p))
    redes = [nome for nome in REDES if nome in set(grafico["dependencia"])]

    def painel(coluna, titulo, casas, sufixo=""):
        d = grafico.pivot(index="perfil", columns="dependencia", values=coluna).reindex(perfis)
        return {"tipo": "agrupadas", "titulo": titulo, "categorias": [_curto(p) for p in perfis], "casas": casas,
                "sufixo": sufixo, "series": [{**rede(nome), "valores": valores(d[nome])} for nome in redes]}
    return {
        "recorte": f"{onde['uf']} · anos finais · IDEB {edicao}",
        "titulo": _titulo(_comparacoes(grafico), onde["uf"], edicao),
        "subtitulo": f"Todas as escolas de {onde['uf']}, não só as do município. Comparação descritiva: "
                     "o perfil acompanha o resultado, mas não prova a causa.",
        "decisao": "Onde investir em infraestrutura primeiro.",
        "graficos": [painel("abandono", "Taxa de abandono (%)", 2, "%"), painel("ideb_medio", "IDEB médio", 2)],
        "tabela": tabela(q, {"ano": ("Ano", None), "dependencia": ("Rede", None), "perfil": ("Perfil", None),
                             "escolas_ideb": ("Escolas", 0), "ideb_medio": ("IDEB médio", 2),
                             "abandono": ("Abandono (%)", 2)}),
        "nota": f"Q8, drill-across: atendimentoEscolar × desempenhoEscolar pela dimensão infraestrutura, na UF. "
                f"{edicao_ideb(q, ano)}. Perfis com menos de {MIN_ESCOLAS} escolas só na tabela.",
    }
