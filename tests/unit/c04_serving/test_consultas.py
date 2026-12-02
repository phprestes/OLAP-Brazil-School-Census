import pandas as pd

from censo_dw.c04_serving.consultas import GRAFICOS, gerar_graficos


def _resultados():
    redes = ["Estadual", "Municipal"]
    return {
        "Q1a": pd.DataFrame({"ano": [2024] * 2, "nivel": ["Ensino fundamental"] * 2,
                             "territorio": ["SP", "São Carlos"], "matriculas": [100, 10]}),
        "Q1b": pd.DataFrame({"ano": [2024] * 2, "nivel": ["Ensino fundamental"] * 2,
                             "etapadetalhada": ["Anos iniciais", None], "matriculas": [6, 10]}),
        "Q2": pd.DataFrame({"nivel": ["UF", "Município"], "ano": [2024] * 2, "dependencia": redes,
                            "abandono": [1.0, 2.0], "distorcao": [10.0, 12.0]}),
        "Q3": pd.DataFrame({"ano": [2023, 2024], "dependencia": redes,
                            "etapadetalhada": ["Anos finais"] * 2, "turmas": [5, 6],
                            "vinculos_docentes": [9, 9]}),
        "Q4a": pd.DataFrame({"ano": [2024], "etapadetalhada": ["Anos finais"], "municipal": [1],
                             "estadual": [2], "federal": [None], "privada": [3]}),
        "Q4b": pd.DataFrame({"dependencia": redes, "2023": [1, 2], "2024": [2, 3], "2025": [None, None]}),
        "Q5": pd.DataFrame({"ano": [2023] * 2, "nomeescola": ["A", "B"], "dependencia": redes,
                            "ideb": [4.0, 5.0], "taxaabandono": [1.0, 2.0], "taxadistorcao": [5.0, 6.0],
                            "pc_fora_grupo1": [10.0, 20.0], "qtmatriculas": [100, 200]}),
        "Q6": pd.DataFrame({"ano": [2022], "municipio": ["São Carlos"], "uf": ["SP"],
                            "etapadetalhada": ["Creche"], "faixa": ["0-3"], "matriculas": [50],
                            "pessoas": [100], "taxa_escolarizacao_bruta": [50.0]}),
        "Q7": pd.DataFrame({"ano": [2024] * 2, "dependencia": redes, "turmas_por_sala": [1.5, 1.2],
                            "matriculas_por_multimidia": [30.0, None]}),
        "Q8": pd.DataFrame({"ano": [2025] * 2, "dependencia": redes,
                            "perfil": ["com biblioteca / com banda larga"] * 2, "escolas_ideb": [3, 4],
                            "ideb_medio": [5.0, 5.5], "abandono": [1.0, 0.5]}),
    }


def test_um_grafico_por_consulta(tmp_path):
    gerar_graficos(_resultados(), tmp_path)
    assert {p.stem for p in tmp_path.glob("*.png")} == set(GRAFICOS)


def test_consulta_vazia_nao_gera_grafico(tmp_path):
    r = _resultados()
    r["Q6"] = r["Q6"].iloc[0:0]
    gerar_graficos(r, tmp_path)
    assert not (tmp_path / "Q6.png").exists()


def test_rotulo_de_serie_composta():
    from censo_dw.c04_serving.consultas import rotulo
    assert rotulo(("Estadual", "Anos finais")) == "Estadual – Anos finais"
    assert rotulo("Estadual") == "Estadual"


def test_eixo_de_anos_so_com_inteiros():
    import matplotlib.pyplot as plt

    from censo_dw.c04_serving.consultas import eixo_de_anos
    _, ax = plt.subplots()
    ax.plot([2022, 2023, 2024, 2025], [1, 2, 3, 4])
    eixo_de_anos(ax, [2022, 2023, 2024, 2025])
    assert [t.get_text() for t in ax.get_xticklabels()] == ["2022", "2023", "2024", "2025"]
    plt.close("all")
