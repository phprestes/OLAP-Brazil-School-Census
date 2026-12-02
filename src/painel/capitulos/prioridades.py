"""Q5: que escolas de anos finais apoiar primeiro."""
from painel.capitulos.comum import edicao_ideb, tabela
from painel.formato import numero, porcentagem


def montar(r: dict, ano: int) -> dict:
    q = r["Q5"].sort_values(["ideb", "taxaabandono"], ascending=[True, False])
    med_ideb, med_abandono = q["ideb"].median(), q["taxaabandono"].median()
    prioritaria = (q["ideb"] < med_ideb) & (q["taxaabandono"] > med_abandono)
    pontos = [{"x": float(e["ideb"]), "y": float(e["taxaabandono"]), "rotulo": e["nomeescola"],
               "destaque": bool(p), "cor": float(e["pc_fora_grupo1"]), "tamanho": float(e["qtmatriculas"]),
               "detalhe": [f"Rede {e['dependencia'].lower()}",
                           f"Distorção {porcentagem(e['taxadistorcao'], 1)}",
                           f"{porcentagem(e['pc_fora_grupo1'])} das docências fora do grupo 1",
                           f"{numero(e['qtmatriculas'])} matrículas"]}
              for (_, e), p in zip(q.iterrows(), prioritaria)]
    return {
        "titulo": (f"{int(prioritaria.sum())} escolas de anos finais combinam IDEB abaixo da mediana "
                   f"({numero(med_ideb, 1)}) e abandono acima da mediana ({porcentagem(med_abandono, 1)})"),
        "decisao": "Quais escolas apoiar primeiro com reforço, formação continuada e busca ativa.",
        "graficos": [{"tipo": "dispersao", "titulo": "IDEB × taxa de abandono, por escola",
                      "eixoX": "IDEB", "eixoY": "Abandono (%)", "eixoCor": "Docências fora do grupo 1 (%)",
                      "pontos": pontos,
                      "referencias": {"x": float(med_ideb), "y": float(med_abandono)}}],
        "tabela": tabela(q, {"nomeescola": ("Escola", None), "dependencia": ("Rede", None),
                             "ideb": ("IDEB", 1), "taxaabandono": ("Abandono (%)", 1),
                             "taxadistorcao": ("Distorção (%)", 1),
                             "pc_fora_grupo1": ("Docências fora do grupo 1 (%)", 1)}),
        "nota": f"Q5, drill-across: atendimentoEscolar × desempenhoEscolar × formacaoDocente por escola, "
                f"etapa e ano. {edicao_ideb(q, ano)}.",
    }
