"""Paleta e layout Plotly comuns a todos os gráficos."""

# a mesma rede tem sempre a mesma cor; paleta validada para daltonismo
CORES_REDE = {"Estadual": "#257de0", "Municipal": "#f47230", "Privada": "#00b894", "Federal": "#f2a600"}
# ordem fixa das séries que não são redes; os 4 primeiros são os de CORES_REDE (validada com o skill dataviz)
PALETA_CATEGORICA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
DESTAQUE = "#6a4ce2"
CONTEXTO = "#b4b4b4"
TEXTO = "#191919"
TEXTO_2 = "#666666"
GRADE = "#e7e7e7"


def cor(nome: str) -> str:
    return CORES_REDE.get(nome, {"destaque": DESTAQUE}.get(nome, CONTEXTO))


def layout_base() -> dict:
    return {
        "separators": ",.",
        "font": {"family": "system-ui, -apple-system, Segoe UI, sans-serif", "size": 12, "color": TEXTO_2},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "margin": {"l": 8, "r": 8, "t": 28, "b": 8},
        "hoverlabel": {"bgcolor": "white", "font": {"color": TEXTO}},
        "legend": {"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
        # ",~f" com separators ",." dá 10.000 e 1,5, em vez de 10k
        "xaxis": {"gridcolor": GRADE, "zeroline": False, "automargin": True, "tickformat": ",~f"},
        "yaxis": {"gridcolor": GRADE, "zeroline": False, "automargin": True, "tickformat": ",~f"},
        "barcornerradius": 4,
    }
