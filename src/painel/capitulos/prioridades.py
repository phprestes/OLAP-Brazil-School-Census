"""Q5: que escolas de anos finais apoiar primeiro."""
from painel.capitulos.comum import edicao_ideb, tabela
from painel.formato import numero, porcentagem

# com menos escolas, as medianas caem sobre as próprias escolas e não separam um grupo
MIN_ESCOLAS = 4
# acima disso, só as de maior abandono ganham nome; ficam espalhadas no eixo y e não colidem
MAX_ROTULOS = 5
# fração do eixo y abaixo da qual dois nomes se sobrepõem
DISTANCIA = 0.06


def _com_nome(prioritarias, teto: float) -> set:
    """As de maior abandono, pulando as que ficariam na mesma altura de um nome já posto."""
    escolhidas, alturas = set(), []
    for i, y in prioritarias["taxaabandono"].sort_values(ascending=False).items():
        if len(escolhidas) == MAX_ROTULOS:
            break
        if all(abs(y - a) >= DISTANCIA * teto for a in alturas):
            escolhidas.add(i)
            alturas.append(y)
    return escolhidas


def _titulo(n: int, med_ideb, med_abandono) -> str:
    quem = ("Nenhuma escola de anos finais combina" if n == 0 else
            "1 escola de anos finais combina" if n == 1 else f"{n} escolas de anos finais combinam")
    return (f"{quem} IDEB abaixo da mediana ({numero(med_ideb, 1)}) "
            f"e abandono acima da mediana ({porcentagem(med_abandono, 1)})")


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q5"].sort_values(["ideb", "taxaabandono"], ascending=[True, False])
    edicao = int(q["ano"].max())
    if len(q) < MIN_ESCOLAS:
        return {"aviso": f"Há só {len(q)} {'escola' if len(q) == 1 else 'escolas'} de anos finais com IDEB "
                         f"{edicao} em {onde['municipio']}; com menos de {MIN_ESCOLAS} escolas, a mediana "
                         "não separa um grupo prioritário."}
    med_ideb, med_abandono = q["ideb"].median(), q["taxaabandono"].median()
    prioritaria = (q["ideb"] < med_ideb) & (q["taxaabandono"] > med_abandono)
    rotuladas = _com_nome(q[prioritaria], q["taxaabandono"].max())
    pontos = [{"x": float(e["ideb"]), "y": float(e["taxaabandono"]), "rotulo": e["nomeescola"],
               "destaque": bool(p), "nome_visivel": i in rotuladas, "tamanho": float(e["qtmatriculas"]),
               "detalhe": [f"Rede {e['dependencia'].lower()}",
                           f"Distorção {porcentagem(e['taxadistorcao'], 1)}",
                           f"{porcentagem(e['pc_fora_grupo1'])} das docências fora do grupo 1",
                           f"{numero(e['qtmatriculas'])} matrículas"]}
              for (i, e), p in zip(q.iterrows(), prioritaria)]
    return {
        "recorte": f"{onde['municipio']} · anos finais · IDEB {edicao}",
        "titulo": _titulo(int(prioritaria.sum()), med_ideb, med_abandono),
        "subtitulo": "Área do ponto: matrículas. Formação docente no tooltip e na tabela.",
        "decisao": "Quais escolas apoiar primeiro com reforço, formação continuada e busca ativa.",
        "graficos": [{"tipo": "dispersao", "titulo": "IDEB × taxa de abandono, por escola",
                      "eixoX": "IDEB", "eixoY": "Abandono (%)", "pontos": pontos,
                      "referencias": {"x": float(med_ideb), "y": float(med_abandono)}}],
        "tabela": tabela(q, {"nomeescola": ("Escola", None), "dependencia": ("Rede", None),
                             "ideb": ("IDEB", 1), "taxaabandono": ("Abandono (%)", 1),
                             "taxadistorcao": ("Distorção (%)", 1),
                             "pc_fora_grupo1": ("Docências fora do grupo 1 (%)", 1)}),
        "nota": f"Q5, drill-across: atendimentoEscolar × desempenhoEscolar × formacaoDocente por escola, "
                f"etapa e ano. {edicao_ideb(q, ano)}.",
    }
