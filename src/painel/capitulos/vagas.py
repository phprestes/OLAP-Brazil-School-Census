"""Q6: que parte de cada faixa de idade a etapa correspondente atende."""
from painel.capitulos.comum import tabela
from painel.formato import porcentagem

SUJEITO_ETAPA = {"Creche": "A creche atende", "Pré-escola": "A pré-escola atende",
                 "Anos iniciais": "Os anos iniciais atendem", "Anos finais": "Os anos finais atendem",
                 "Ensino médio": "O ensino médio atende"}


def _faixa(faixa: str) -> str:
    return faixa.replace("-", " a ")


def _publico(faixa: str) -> str:
    fim = int(faixa.split("-")[1])
    return "crianças" if fim <= 10 else "adolescentes" if fim <= 14 else "jovens"


def montar(r: dict, ano: int) -> dict:
    q = r["Q6"]
    menor = q.loc[q["taxa_escolarizacao_bruta"].idxmin()]
    mun, censo = menor["municipio"], int(menor["ano"])
    sujeito = SUJEITO_ETAPA.get(menor["etapadetalhada"], f"{menor['etapadetalhada']} atende")
    return {
        "titulo": (f"{sujeito} {porcentagem(menor['taxa_escolarizacao_bruta'])} das "
                   f"{_publico(menor['faixa'])} de {_faixa(menor['faixa'])} anos em {mun}"),
        "subtitulo": "Abaixo de 100%, a cobertura é incompleta; acima, a etapa recebe alunos atrasados "
                     "ou de outros municípios.",
        "decisao": "Onde abrir vagas primeiro, e acompanhar as metas de atendimento do PNE.",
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
