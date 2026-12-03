"""Q8: IDEB e abandono por perfil de infraestrutura (biblioteca × banda larga) e rede, na UF."""
from painel.capitulos.comum import edicao_ideb, rede, tabela, valores

# perfis com poucas escolas ficam só na tabela, para não parecerem tendência
MIN_ESCOLAS = 10
# diferença de IDEB abaixo da qual o título trata os perfis como iguais
QUASE_IGUAL = 0.1
REDES = ["Estadual", "Municipal"]
COMPLETO, NENHUM = "com biblioteca / com banda larga", "sem biblioteca / sem banda larga"
CURTO = {COMPLETO: "Biblioteca e banda larga", "com biblioteca / sem banda larga": "Só biblioteca",
         "sem biblioteca / com banda larga": "Só banda larga", NENHUM: "Nenhum dos dois"}


def perfis_validos(q):
    return q[(q["escolas_ideb"] >= MIN_ESCOLAS) & ~q["perfil"].str.contains("não informada")
             & q["dependencia"].isin(REDES)]


def _curto(perfil: str) -> str:
    return CURTO.get(perfil, perfil[0].upper() + perfil[1:])


def _frase(g) -> str:
    if g.empty or g["ideb_medio"].max() - g["ideb_medio"].min() < QUASE_IGUAL:
        return "o IDEB quase não muda entre os perfis"
    com = g[g["perfil"].str.endswith("com banda larga")]["ideb_medio"].mean()
    sem = g[g["perfil"].str.endswith("sem banda larga")]["ideb_medio"].mean()
    if com != com or sem != sem or abs(com - sem) < QUASE_IGUAL:
        return "o IDEB varia entre os perfis, mas não com a banda larga"
    return f"escolas sem banda larga têm IDEB {'menor' if sem < com else 'maior'}"


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q8"]
    edicao = int(q["ano"].max())
    grafico = perfis_validos(q)
    ordem = list(CURTO)
    perfis = sorted(grafico["perfil"].unique(), key=lambda p: (ordem.index(p) if p in ordem else len(ordem), p))
    redes = [nome for nome in REDES if nome in set(grafico["dependencia"])]
    por_rede = lambda nome: grafico[grafico["dependencia"] == nome]  # noqa: E731

    def painel(coluna, titulo, casas, sufixo=""):
        d = grafico.pivot(index="perfil", columns="dependencia", values=coluna).reindex(perfis)
        return {"tipo": "agrupadas", "titulo": titulo, "categorias": [_curto(p) for p in perfis], "casas": casas,
                "sufixo": sufixo, "series": [{**rede(nome), "valores": valores(d[nome])} for nome in redes]}
    return {
        "recorte": f"{onde['uf']} · anos finais · IDEB {edicao}",
        "titulo": f"Nas redes municipais de {onde['uf']}, {_frase(por_rede('Municipal'))}; "
                  f"na estadual, {_frase(por_rede('Estadual'))}",
        "subtitulo": f"Todas as escolas de {onde['uf']}, não só as do município. Comparação descritiva: "
                     "o perfil acompanha o resultado, mas não prova a causa.",
        "decisao": "Onde investir em infraestrutura primeiro.",
        "graficos": [painel("ideb_medio", "IDEB médio", 2), painel("abandono", "Taxa de abandono (%)", 2, "%")],
        "tabela": tabela(q, {"ano": ("Ano", None), "dependencia": ("Rede", None), "perfil": ("Perfil", None),
                             "escolas_ideb": ("Escolas", 0), "ideb_medio": ("IDEB médio", 2),
                             "abandono": ("Abandono (%)", 2)}),
        "nota": f"Q8, drill-across: atendimentoEscolar × desempenhoEscolar pela dimensão infraestrutura, na UF. "
                f"{edicao_ideb(q, ano)}. Só na tabela: perfis com menos de {MIN_ESCOLAS} escolas, banda larga "
                "não informada e redes federal e privada.",
    }
