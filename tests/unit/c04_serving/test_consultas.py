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
                            "matriculas_por_sala": [30.0, 20.0], "matriculas_por_multimidia": [30.0, None]}),
        "Q8": pd.DataFrame({"ano": [2025] * 2, "dependencia": redes,
                            "perfil": ["com biblioteca / com banda larga"] * 2, "escolas_ideb": [30, 40],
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




def test_eixo_de_anos_so_com_inteiros():
    import matplotlib.pyplot as plt

    from censo_dw.c04_serving.consultas import eixo_de_anos
    _, ax = plt.subplots()
    ax.plot([2022, 2023, 2024, 2025], [1, 2, 3, 4])
    eixo_de_anos(ax, [2022, 2023, 2024, 2025])
    assert [t.get_text() for t in ax.get_xticklabels()] == ["2022", "2023", "2024", "2025"]
    plt.close("all")


def test_numeros_no_formato_brasileiro():
    from censo_dw.c04_serving.consultas import num
    assert num(49004) == "49.004"
    assert num(1.456, 2) == "1,46"
    assert num(None) == "–"


def test_nome_da_escola_legivel():
    from censo_dw.c04_serving.consultas import nome_escola
    assert nome_escola("MARIVALDO CARLOS DEGAN PROFESSOR") == "Prof. Marivaldo Carlos Degan"
    assert nome_escola("DALILA GALLI PROFESSORA EMEB") == "Dalila Galli Professora Emeb"
    assert nome_escola("PROFESSOR JOAO BATISTA GASPARIN") == "Prof. Joao Batista Gasparin"
    assert nome_escola("GABRIEL FELIX DO AMARAL PROFESSOR") == "Prof. Gabriel Felix do Amaral"


def test_participacao_cita_so_as_etapas_regulares():
    from censo_dw.c04_serving.consultas import titulo_participacao
    df = pd.DataFrame({"ano": [2025] * 4, "etapadetalhada": ["Creche", "Pré-escola", "Anos finais", "EJA médio"],
                       "municipal": [64.0, 79.0, 7.0, None], "estadual": [1.0, 1.0, 66.0, 100.0],
                       "federal": [None] * 4, "privada": [35.0, 20.0, 27.0, None]})
    assert titulo_participacao(df) == ("Rede com mais da metade das matrículas: a municipal em creche e pré-escola; "
                                       "a estadual em anos finais")


def test_prioritarias_na_metade_pior_dos_dois_criterios():
    from censo_dw.c04_serving.consultas import prioritarias
    df = pd.DataFrame({"ideb": [4.0, 4.5, 6.0, 6.5, 5.0], "taxaabandono": [3.0, 0.0, 2.0, 0.0, 1.0]})
    assert list(prioritarias(df).index) == [0]


def test_titulo_da_escolarizacao_cita_as_etapas_abaixo_de_100():
    from censo_dw.c04_serving.consultas import titulo_escolarizacao
    df = pd.DataFrame({"ano": [2022] * 3, "faixa": ["0-3", "4-5", "6-10"],
                       "taxa_escolarizacao_bruta": [57.3, 90.9, 105.0]})
    assert titulo_escolarizacao(df) == (
        "Em 2022, as matrículas equivaliam a 57% das crianças de 0 a 3 anos e a 91% das de 4 a 5 anos; "
        "nas demais etapas, passam de 100%")


def test_titulo_da_distorcao_diz_desde_quando_o_municipio_supera_o_estado():
    from censo_dw.c04_serving.consultas import titulo_fluxo
    df = pd.DataFrame({"nivel": ["Município", "UF"] * 4, "ano": [2022, 2022, 2023, 2023, 2024, 2024, 2025, 2025],
                       "dependencia": ["Municipal"] * 8,
                       "distorcao": [10.2, 10.7, 11.0, 9.2, 9.5, 7.9, 7.7, 7.1], "abandono": [0.0] * 8})
    assert titulo_fluxo(df) == ("Na rede municipal, a parcela de alunos atrasados nos anos finais cai, "
                                "mas fica acima da média do estado desde 2023")


def test_infraestrutura_ignora_perfis_com_poucas_escolas_e_resume_cada_rede():
    from censo_dw.c04_serving.consultas import perfis_validos, titulo_infraestrutura
    df = pd.DataFrame({
        "dependencia": ["Municipal"] * 3 + ["Estadual"] * 3,
        "perfil": ["com biblioteca / com banda larga", "sem biblioteca / sem banda larga",
                   "sem biblioteca / banda larga não informada"] * 2,
        "escolas_ideb": [339, 31, 50, 126, 144, 2], "ideb_medio": [5.24, 4.94, 5.5, 5.18, 5.21, 5.0],
        "abandono": [0.5, 0.9, 0.0, 1.7, 1.3, 4.0]})
    assert len(perfis_validos(df)) == 4
    assert titulo_infraestrutura(df) == ("Nas redes municipais do estado, escolas sem banda larga têm IDEB menor; "
                                         "na estadual, o IDEB quase não muda entre os perfis")


def test_tabela_latex_formata_numeros_e_escapa_texto():
    from censo_dw.c04_serving.consultas import tabela_latex
    df = pd.DataFrame({"ano": [2025, 2025], "etapa_detalhada": ["Pré & creche", "Creche"],
                       "matriculas": [49004, 1], "taxa": [57.3, 2.0], "federal": [None, 66.0],
                       "redes": [3759.0, 1.0]})
    tex = tabela_latex(df)
    assert r"ano & etapa\_detalhada & matriculas & taxa & federal & redes \\" in tex
    assert r"2025 & Pré \& creche & 49.004 & 57,3 & – & 3.759 \\" in tex
    assert r"2025 & Creche & 1 & 2,0 & 66 & 1 \\" in tex
    assert tex.startswith(r"\begin{tabular}{rlrrrr}")


def test_tabela_latex_omite_colunas_vazias():
    from censo_dw.c04_serving.consultas import tabela_latex
    df = pd.DataFrame({"dependencia": ["Estadual"], "2015": [None], "2025": [8146.0]})
    assert "2015" not in tabela_latex(df)


def test_sql_de_cada_bloco_com_o_comentario_da_operacao(tmp_path):
    from censo_dw.c04_serving.consultas import sql_por_consulta
    arq = tmp_path / "c.sql"
    arq.write_text("\\set ano NULL\n\n-- " + "-" * 30 + "\n-- Q1a  ROLL-UP no território\n-- " + "-" * 30 +
                   "\nSELECT 1;\n\n-- " + "-" * 30 + "\n-- Q2   ROLL-UP\n-- " + "-" * 30 + "\nSELECT 2;\n",
                   encoding="utf-8")
    blocos = sql_por_consulta(arq)
    assert list(blocos) == ["Q1a", "Q2"]
    assert blocos["Q1a"] == "-- Q1a  ROLL-UP no território\nSELECT 1;"


def test_apendice_grava_sql_e_tabela_de_cada_consulta(tmp_path):
    from censo_dw.c04_serving.consultas import gerar_apendice
    r = _resultados()
    gerar_apendice(r, tmp_path)
    assert {p.name for p in tmp_path.glob("Q1a.*")} == {"Q1a.sql", "Q1a.tex"}
    assert (tmp_path / "recorte.sql").read_text(encoding="utf-8").startswith("\\if :{?cod_municipio}")
