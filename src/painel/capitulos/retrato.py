"""Q1: quantas matrículas há e em que nível elas se concentram."""
from painel.capitulos.comum import tabela
from painel.formato import numero, porcentagem


def montar(r: dict, ano: int, onde: dict) -> dict:
    q1a, q1b = r["Q1a"], r["Q1b"]
    mun, ano = onde["municipio"], int(q1a["ano"].max())
    niveis = q1b[q1b["nivel"].notna() & q1b["etapadetalhada"].isna()]
    # indicadores na ordem escolar das barras, não na alfabética da Q1a
    ordem = {n: i for i, n in enumerate(niveis["nivel"])}
    local = q1a[q1a["territorio"] == mun].sort_values("nivel", key=lambda s: s.map(ordem).fillna(len(ordem)))
    total = local["matriculas"].sum()
    maior = local.loc[local["matriculas"].idxmax()]
    uf = q1a[q1a["territorio"].str.len() == 2]
    indicadores = [{"rotulo": f"Matrículas em {mun}, {ano}", "valor": numero(total)}]
    for _, n in local.iterrows():
        par = uf[uf["nivel"] == n["nivel"]]
        detalhe = (f"{porcentagem(100 * par['matriculas'].iloc[0] / uf['matriculas'].sum())} na UF"
                   if len(par) else "")
        indicadores.append({"rotulo": n["nivel"], "valor": porcentagem(100 * n["matriculas"] / total),
                            "detalhe": detalhe})
    etapas = q1b.dropna(subset=["etapadetalhada"])
    drill = {n: {"categorias": list(d["etapadetalhada"]), "valores": [float(v) for v in d["matriculas"]]}
             for n, d in etapas.groupby("nivel", sort=False)}
    return {
        "recorte": f"{mun} · {ano}",
        "titulo": (f"{mun} tem {numero(total)} matrículas na educação básica em {ano}, "
                   f"{porcentagem(100 * maior['matriculas'] / total)} delas no {maior['nivel'].lower()}"),
        "decisao": "Planejar vagas e turmas por etapa: onde a demanda se concentra hoje.",
        "graficos": [
            {"tipo": "indicadores", "itens": indicadores},
            {"tipo": "barras", "titulo": "Matrículas por nível (clique num nível para ver as etapas)",
             "categorias": list(niveis["nivel"]), "valores": [float(v) for v in niveis["matriculas"]],
             "destaque": list(niveis["matriculas"] == niveis["matriculas"].max()), "casas": 0,
             "drill": drill},
        ],
        "tabela": tabela(etapas, {"nivel": ("Nível", None), "etapadetalhada": ("Etapa", None),
                                  "matriculas": ("Matrículas", 0)}),
        "nota": f"Q1, drill-down e roll-up: localizacao (município → UF) e etapa (nível → etapa). {ano}.",
    }
