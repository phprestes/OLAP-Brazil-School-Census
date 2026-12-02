"""Q7: onde faltam salas e equipamentos multimídia."""
from painel.capitulos.comum import na_ordem_das_redes, tabela
from painel.formato import lista, numero

# diferenças menores que esta, em turmas por sala, contam como empate
TOLERANCIA = 0.05


def _barras(df, coluna, titulo, casas, destaque):
    return {"tipo": "barras", "titulo": titulo, "categorias": list(df["dependencia"]),
            "valores": [float(v) for v in df[coluna]], "destaque": destaque, "casas": casas}


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q7"].set_index("dependencia").loc[lambda d: na_ordem_das_redes(d.index)].reset_index()
    ano = int(q["ano"].max())
    ocupacao = q.dropna(subset=["turmas_por_sala"])
    if ocupacao.empty:
        raise ValueError("nenhuma rede informou salas utilizadas")
    topo = q["turmas_por_sala"] >= ocupacao["turmas_por_sala"].max() - TOLERANCIA
    lideres = q[topo]
    redes, valores = lista(list(lideres["dependencia"].str.lower())), lista(
        [numero(v, 2) for v in lideres["turmas_por_sala"]])
    titulo = (f"A rede {redes} tem a maior ocupação das salas: {valores} turmas por sala em {ano}"
              if len(lideres) == 1 else
              f"As redes {redes} têm a maior ocupação das salas: {valores} turmas por sala em {ano}")
    equip = q.dropna(subset=["matriculas_por_multimidia"])
    sem_equip = sorted(set(q["dependencia"]) - set(equip["dependencia"]))
    graficos = [_barras(q, "turmas_por_sala", "Turmas por sala utilizada", 2, [bool(t) for t in topo])]
    if not equip.empty:
        graficos.append(_barras(equip, "matriculas_por_multimidia", "Matrículas por equipamento multimídia",
                                0, [False] * len(equip)))
    return {
        "recorte": f"{onde['municipio']} · {ano}",
        "titulo": titulo,
        "subtitulo": "Uma sala atende mais de um turno, por isso turmas por sala é a leitura principal.",
        "decisao": "Onde faltam salas e equipamentos multimídia, e em qual rede investir.",
        "graficos": graficos,
        "tabela": tabela(q, {"dependencia": ("Rede", None), "turmas": ("Turmas", 0), "salas": ("Salas", 0),
                             "turmas_por_sala": ("Turmas por sala", 2), "multimidia": ("Equipamentos", 0),
                             "matriculas_por_multimidia": ("Matrículas por equipamento", 1)}),
        "nota": "Q7, drill-across: atendimentoEscolar × infraestruturaEscola por rede, tempo e localizacao."
                + (f" Sem equipamento multimídia informado: {', '.join(sem_equip)}." if sem_equip else ""),
    }
