"""Q7: onde faltam salas e equipamentos multimídia."""
from painel.capitulos.comum import na_ordem_das_redes, tabela
from painel.formato import numero

# diferenças menores que esta, em turmas por sala, contam como empate
TOLERANCIA = 0.05


def _barras(df, coluna, titulo, casas, destaque):
    return {"tipo": "barras", "titulo": titulo, "categorias": list(df["dependencia"]),
            "valores": [float(v) for v in df[coluna]], "destaque": destaque, "casas": casas}


def _titulo(q, ano: int, topo) -> str:
    lideres, resto = q[topo], q[~topo].dropna(subset=["turmas_por_sala"])
    nomes = " e ".join(r.lower() for r in lideres["dependencia"])
    titulo = (f"Na{'s redes' if len(lideres) > 1 else ' rede'} {nomes}, há "
              f"{numero(lideres['turmas_por_sala'].mean(), 1)} turma por sala em uso em {ano}")
    if len(resto) > 1:
        titulo += f"; nas demais, de {numero(resto['turmas_por_sala'].min(), 1)} a " \
                  f"{numero(resto['turmas_por_sala'].max(), 1)}"
    elif len(resto) == 1:
        titulo += f"; na {resto['dependencia'].iloc[0].lower()}, {numero(resto['turmas_por_sala'].iloc[0], 1)}"
    return titulo


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q7"].set_index("dependencia").loc[lambda d: na_ordem_das_redes(d.index)].reset_index()
    ano = int(q["ano"].max())
    ocupacao = q.dropna(subset=["turmas_por_sala"])
    if ocupacao.empty:
        raise ValueError("nenhuma rede informou salas utilizadas")
    topo = q["turmas_por_sala"] >= ocupacao["turmas_por_sala"].max() - TOLERANCIA
    sem_equip = sorted(set(q["dependencia"]) - set(q.dropna(subset=["matriculas_por_multimidia"])["dependencia"]))
    return {
        "recorte": f"{onde['municipio']} · {ano}",
        "titulo": _titulo(q, ano, topo),
        "subtitulo": "Uma sala atende mais de um turno, por isso turmas por sala é a leitura principal.",
        "decisao": "Onde faltam salas e equipamentos multimídia, e em qual rede investir.",
        "graficos": [_barras(q, "turmas_por_sala", "Turmas por sala em uso", 2, [bool(t) for t in topo]),
                     _barras(q, "matriculas_por_sala", "Matrículas por sala em uso", 1, [False] * len(q))],
        "tabela": tabela(q, {"dependencia": ("Rede", None), "turmas": ("Turmas", 0), "salas": ("Salas", 0),
                             "turmas_por_sala": ("Turmas por sala", 2),
                             "matriculas_por_sala": ("Matrículas por sala", 1), "multimidia": ("Equipamentos", 0),
                             "matriculas_por_multimidia": ("Matrículas por equipamento", 1)}),
        "nota": "Q7, drill-across: atendimentoEscolar × infraestruturaEscola por rede, tempo e localizacao."
                + (f" Sem equipamento multimídia informado: {', '.join(sem_equip)}." if sem_equip else ""),
    }
