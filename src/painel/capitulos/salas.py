"""Q7: onde faltam salas e equipamentos multimídia."""
from painel.capitulos.comum import tabela
from painel.formato import numero


def _barras(df, coluna, titulo, casas):
    return {"tipo": "barras", "titulo": titulo, "categorias": list(df["dependencia"]),
            "valores": [float(v) for v in df[coluna]],
            "destaque": list(df[coluna] == df[coluna].max()), "casas": casas}


def montar(r: dict, ano: int) -> dict:
    q = r["Q7"]
    ano = int(q["ano"].max())
    ocupacao = q.dropna(subset=["turmas_por_sala"])
    if ocupacao.empty:
        raise ValueError("nenhuma rede informou salas utilizadas")
    maior = ocupacao.loc[ocupacao["turmas_por_sala"].idxmax()]
    equip = q.dropna(subset=["matriculas_por_multimidia"])
    sem_equip = sorted(set(q["dependencia"]) - set(equip["dependencia"]))
    return {
        "titulo": (f"A rede {maior['dependencia'].lower()} tem a maior ocupação das salas: "
                   f"{numero(maior['turmas_por_sala'], 2)} turmas por sala em {ano}"),
        "subtitulo": "Uma sala atende mais de um turno, por isso turmas por sala é a leitura principal.",
        "decisao": "Onde faltam salas e equipamentos multimídia, e em qual rede investir.",
        "graficos": [_barras(q, "turmas_por_sala", "Turmas por sala utilizada", 2),
                     _barras(equip, "matriculas_por_multimidia", "Matrículas por equipamento multimídia", 0)],
        "tabela": tabela(q, {"dependencia": ("Rede", None), "turmas": ("Turmas", 0), "salas": ("Salas", 0),
                             "turmas_por_sala": ("Turmas por sala", 2), "multimidia": ("Equipamentos", 0),
                             "matriculas_por_multimidia": ("Matrículas por equipamento", 1)}),
        "nota": "Q7, drill-across: atendimentoEscolar × infraestruturaEscola por rede, tempo e localizacao."
                + (f" Sem equipamento multimídia informado: {', '.join(sem_equip)}." if sem_equip else ""),
    }
