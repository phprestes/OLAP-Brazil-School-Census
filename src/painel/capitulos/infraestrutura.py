"""Q8: IDEB e abandono por perfil de infraestrutura (biblioteca × banda larga) e rede."""
from painel.capitulos.comum import REDES, edicao_ideb, rede, tabela, valores
from painel.formato import porcentagem

# perfis com poucas escolas ficam só na tabela, para não parecerem tendência
MIN_ESCOLAS = 10
COMPLETO, NENHUM = "com biblioteca / com banda larga", "sem biblioteca / sem banda larga"


def montar(r: dict, ano: int) -> dict:
    q = r["Q8"]
    grafico = q[q["escolas_ideb"] >= MIN_ESCOLAS]
    perfis = sorted(grafico["perfil"].unique())
    redes = [nome for nome in REDES if nome in set(grafico["dependencia"])]

    def painel(coluna, titulo, casas, sufixo=""):
        d = grafico.pivot(index="perfil", columns="dependencia", values=coluna).reindex(perfis)
        return {"tipo": "agrupadas", "titulo": titulo, "categorias": perfis, "casas": casas, "sufixo": sufixo,
                "series": [{**rede(nome), "valores": valores(d[nome])} for nome in redes]}
    titulo = f"IDEB e abandono nos anos finais por perfil de infraestrutura, {int(q['ano'].max())}"
    for nome in ["Municipal", "Estadual"]:
        d = grafico[grafico["dependencia"] == nome].set_index("perfil")
        if COMPLETO in d.index and NENHUM in d.index:
            titulo = (f"Na rede {nome.lower()}, escolas com biblioteca e banda larga têm abandono de "
                      f"{porcentagem(d.loc[COMPLETO, 'abandono'], 1)}, contra "
                      f"{porcentagem(d.loc[NENHUM, 'abandono'], 1)} nas que não têm nenhum dos dois")
            break
    return {
        "titulo": titulo,
        "subtitulo": "Comparação descritiva: o perfil acompanha o resultado, mas não prova a causa.",
        "decisao": "Onde investir em infraestrutura primeiro.",
        "graficos": [painel("ideb_medio", "IDEB médio", 2), painel("abandono", "Taxa de abandono (%)", 2, "%")],
        "tabela": tabela(q, {"ano": ("Ano", None), "dependencia": ("Rede", None), "perfil": ("Perfil", None),
                             "escolas_ideb": ("Escolas", 0), "ideb_medio": ("IDEB médio", 2),
                             "abandono": ("Abandono (%)", 2)}),
        "nota": f"Q8, drill-across: atendimentoEscolar × desempenhoEscolar pela dimensão infraestrutura, na UF. "
                f"{edicao_ideb(q, ano)}. Perfis com menos de {MIN_ESCOLAS} escolas só na tabela.",
    }
