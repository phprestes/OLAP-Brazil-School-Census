"""Q6: quantas matrículas há em cada etapa para a população da idade correspondente."""
from painel.capitulos.comum import tabela
from painel.formato import lista, porcentagem

NA_ETAPA = {"Creche": "na creche", "Pré-escola": "na pré-escola", "Anos iniciais": "nos anos iniciais",
            "Anos finais": "nos anos finais", "Ensino médio": "no ensino médio"}


def _publico(faixa: str) -> str:
    fim = int(faixa.split("-")[1])
    return "das crianças" if fim <= 10 else "dos adolescentes" if fim <= 14 else "dos jovens"


def _partes(abaixo) -> list[str]:
    partes, anterior = [], None
    for _, e in abaixo.iterrows():
        publico = _publico(e["faixa"])
        # "das de 4 a 5 anos" quando o público repete o da parte anterior
        quem = publico if publico != anterior else publico.split()[0]
        partes.append(f"a {porcentagem(e['taxa_escolarizacao_bruta'])} {quem} de "
                      f"{e['faixa'].replace('-', ' a ')} anos "
                      f"{NA_ETAPA.get(e['etapadetalhada'], 'em ' + e['etapadetalhada'])}")
        anterior = publico
    return partes


def montar(r: dict, ano: int, onde: dict) -> dict:
    q = r["Q6"]
    mun, censo = q["municipio"].iloc[0], int(q["ano"].iloc[0])
    abaixo = q[q["taxa_escolarizacao_bruta"] < 100]
    titulo = (f"Em {censo}, as matrículas em {mun} equivaliam {lista(_partes(abaixo))}" if len(abaixo) else
              f"Em {censo}, as matrículas em {mun} superavam a população na idade de todas as etapas")
    return {
        "recorte": f"{mun} · {censo}",
        "titulo": titulo,
        "subtitulo": "Taxa bruta: matrículas da etapa ÷ população da idade. Conta alunos fora da idade e de "
                     "outros municípios; por isso passa de 100% e não mede cobertura exata.",
        "decisao": "Onde abrir vagas primeiro, e acompanhar as metas de atendimento do PNE 2026–2036.",
        "graficos": [{"tipo": "barras", "titulo": "Taxa de escolarização bruta (%)",
                      "categorias": list(q["etapadetalhada"]),
                      "valores": [float(v) for v in q["taxa_escolarizacao_bruta"]],
                      "destaque": [bool(v < 100) for v in q["taxa_escolarizacao_bruta"]],
                      "referencia": {"valor": 100, "rotulo": "100%"}, "casas": 1, "sufixo": "%"}],
        "tabela": tabela(q, {"etapadetalhada": ("Etapa", None), "faixa": ("Idade", None),
                             "matriculas": ("Matrículas", 0), "pessoas": ("População", 0),
                             "taxa_escolarizacao_bruta": ("Taxa (%)", 1)}),
        "nota": (f"Q6, drill-across: atendimentoEscolar × populacao por localizacao e ano. {censo}, "
                 "ano do Censo Demográfico" + (f"; o filtro de ano ({ano}) não se aplica." if ano != censo else ".")),
    }
