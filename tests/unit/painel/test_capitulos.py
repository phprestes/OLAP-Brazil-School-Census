import io

import pandas as pd
import pytest

from painel import capitulos
from painel.estilo import CORES_REDE

CSV = {
    "Q1a": """ano,nivel,territorio,matriculas
2025,Educação infantil,Total carregado,2000
2025,Educação infantil,SP,2000
2025,Educação infantil,São Carlos,100
2025,Ensino fundamental,Total carregado,6000
2025,Ensino fundamental,SP,6000
2025,Ensino fundamental,São Carlos,300
""",
    "Q1b": """ano,nivel,etapadetalhada,matriculas
2025,Educação infantil,Creche,60
2025,Educação infantil,Pré-escola,40
2025,Educação infantil,,100
2025,Ensino fundamental,Anos iniciais,180
2025,Ensino fundamental,Anos finais,120
2025,Ensino fundamental,,300
2025,,,400
""",
    "Q2": """nivel,ano,dependencia,abandono,distorcao
Município,2024,Estadual,0.8,6.0
UF,2024,Estadual,0.9,9.0
Município,2025,Estadual,1.2,6.5
UF,2025,Estadual,1.0,9.1
Município,2025,Municipal,0.1,5.0
UF,2025,Municipal,0.7,8.0
""",
    "Q3": """ano,dependencia,etapadetalhada,turmas,vinculos_docentes
2024,Estadual,Anos finais,260,800
2025,Estadual,Anos finais,258,790
2025,Municipal,Anos finais,30,60
2025,Estadual,Ensino médio,218,700
""",
    "Q4a": """ano,etapadetalhada,municipal,estadual,federal,privada
2025,Creche,80,,,20
2025,Anos finais,10,70,,20
""",
    "Q4b": """dependencia,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025
Estadual,,,,,,,,,,8100,8146
Municipal,,,,,,,,,,850,881
""",
    "Q5": """ano,nomeescola,dependencia,ideb,taxaabandono,taxadistorcao,pc_fora_grupo1,qtmatriculas
2025,ESCOLA A,Estadual,4.0,4.0,8.0,40.0,300
2025,ESCOLA B,Estadual,6.5,0.0,5.0,20.0,200
2025,ESCOLA <C>,Municipal,4.5,2.5,7.0,30.0,250
2025,ESCOLA D,Estadual,6.0,0.2,4.0,25.0,280
""",
    "Q6": """ano,municipio,uf,etapadetalhada,faixa,matriculas,pessoas,taxa_escolarizacao_bruta
2022,São Carlos,SP,Creche,0-3,6084,10626,57.3
2022,São Carlos,SP,Pré-escola,4-5,5529,6082,90.9
2022,São Carlos,SP,Anos iniciais,6-10,15770,15013,105.0
""",
    "Q7": """ano,dependencia,turmas,matriculas,salas,multimidia,turmas_por_sala,matriculas_por_sala,matriculas_por_multimidia
2025,Estadual,704,20548,482,116,1.46,42.6,177.1
2025,Federal,19,389,31,0,0.61,12.5,
2025,Municipal,836,15044,576,64,1.45,26.1,235.1
""",
    "Q8": """ano,dependencia,perfil,escolas_ideb,ideb_medio,abandono
2025,Municipal,com biblioteca / com banda larga,339,5.24,0.56
2025,Municipal,sem biblioteca / sem banda larga,31,4.94,0.94
2025,Municipal,sem biblioteca / banda larga não informada,2,5.47,0.0
2025,Estadual,com biblioteca / com banda larga,126,5.18,1.75
""",
}


ANO = 2025


@pytest.fixture
def resultados():
    return {k: pd.read_csv(io.StringIO(v)) for k, v in CSV.items()}


def _por_id(lista):
    return {c["id"]: c for c in lista}


def _montar(resultados, ano=ANO):
    return _por_id(capitulos.montar(resultados, ano))


def test_capitulos_na_ordem_da_narrativa(resultados):
    assert [c["id"] for c in capitulos.montar(resultados, ANO)] == \
        ["Q1", "Q6", "Q4", "Q2", "Q5", "Q3", "Q7", "Q8"]


def test_todo_capitulo_tem_titulo_decisao_grafico_e_tabela(resultados):
    for c in capitulos.montar(resultados, ANO):
        assert c["rotulo"] and c["titulo"] and c["decisao"] and c["nota"]
        assert c["graficos"] and c["tabela"]["linhas"]


def test_consulta_vazia_vira_aviso_sem_derrubar_o_painel(resultados):
    resultados["Q7"] = resultados["Q7"].iloc[0:0]
    c = _montar(resultados)["Q7"]
    assert c["aviso"] and "titulo" not in c


def test_erro_num_capitulo_vira_aviso(resultados):
    resultados["Q7"]["turmas_por_sala"] = float("nan")
    assert _montar(resultados)["Q7"]["aviso"]


def test_titulo_do_retrato_vem_dos_dados(resultados):
    assert _montar(resultados)["Q1"]["titulo"] == \
        "São Carlos tem 400 matrículas na educação básica em 2025, 75% delas no ensino fundamental"


def test_retrato_permite_drill_down_do_nivel_para_a_etapa(resultados):
    barras = _montar(resultados)["Q1"]["graficos"][1]
    assert barras["categorias"] == ["Educação infantil", "Ensino fundamental"]
    assert {n: d["categorias"] for n, d in barras["drill"].items()} == {
        "Educação infantil": ["Creche", "Pré-escola"],
        "Ensino fundamental": ["Anos iniciais", "Anos finais"]}
    assert barras["drill"]["Ensino fundamental"]["valores"] == [180.0, 120.0]


def test_titulo_de_vagas_cita_as_etapas_abaixo_de_100_como_taxa_bruta(resultados):
    c = _montar(resultados)["Q6"]
    assert c["titulo"] == ("Em 2022, as matrículas em São Carlos equivaliam a 57% das crianças de 0 a 3 anos "
                           "na creche e a 91% das de 4 a 5 anos na pré-escola")
    assert c["graficos"][0]["destaque"] == [True, True, False]


def test_vagas_sem_etapa_abaixo_de_100(resultados):
    resultados["Q6"]["taxa_escolarizacao_bruta"] = [140.0, 101.0, 105.0]
    c = _montar(resultados)["Q6"]
    assert c["titulo"] == ("Em 2022, as matrículas em São Carlos superavam a população na idade "
                           "de todas as etapas")
    assert not any(c["graficos"][0]["destaque"])


def test_vagas_avisa_que_fica_em_2022(resultados):
    assert "não se aplica" in _montar(resultados, 2024)["Q6"]["nota"]


def test_titulo_do_fluxo_aponta_a_rede_acima_da_uf(resultados):
    assert _montar(resultados)["Q2"]["titulo"] == (
        "Na rede estadual, o abandono nos anos finais de São Carlos (1,2%) supera o de SP (1,0%) em 2025")


def test_fluxo_com_empate_nao_diz_que_fica_abaixo(resultados):
    q = resultados["Q2"]
    q.loc[(q["nivel"] == "Município") & (q["ano"] == 2025) & (q["dependencia"] == "Estadual"), "abandono"] = 1.0
    assert _montar(resultados)["Q2"]["titulo"] == \
        "Em nenhuma rede o abandono nos anos finais de São Carlos supera o de SP em 2025"


def test_fluxo_com_todas_as_redes_abaixo(resultados):
    q = resultados["Q2"]
    q.loc[(q["nivel"] == "Município") & (q["ano"] == 2025) & (q["dependencia"] == "Estadual"), "abandono"] = 0.5
    assert _montar(resultados)["Q2"]["titulo"] == \
        "Em todas as redes, o abandono nos anos finais de São Carlos fica abaixo do de SP em 2025"


def test_fluxo_usa_o_ano_escolhido(resultados):
    assert _montar(resultados, 2024)["Q2"]["titulo"].endswith("em 2024")


def test_series_destacam_o_ano_escolhido(resultados):
    c = _montar(resultados, 2024)
    assert c["Q2"]["graficos"][0]["ano_destaque"] == 2024
    assert c["Q3"]["graficos"][0]["ano_destaque"] == 2024
    assert c["Q4"]["graficos"][1]["ano_destaque"] == 2024


def test_quem_atende_mostra_a_q4b_sem_os_anos_vazios(resultados):
    linhas = _montar(resultados)["Q4"]["graficos"][1]["paineis"][0]
    assert linhas["x"] == [2024, 2025]
    assert {s["nome"]: s["valores"] for s in linhas["series"]} == {
        "Estadual": [8100.0, 8146.0], "Municipal": [850.0, 881.0]}


def test_escolas_prioritarias_abaixo_da_mediana_de_ideb_e_acima_da_de_abandono(resultados):
    c = _montar(resultados)["Q5"]
    assert c["titulo"].startswith("2 escolas de anos finais combinam IDEB abaixo da mediana")
    assert [p["rotulo"] for p in c["graficos"][0]["pontos"] if p["destaque"]] == ["ESCOLA A", "ESCOLA <C>"]
    assert c["graficos"][0]["pontos"][0]["tamanho"] == 300.0


def test_prioritarias_no_singular_e_nenhuma(resultados):
    q = resultados["Q5"]
    q.loc[q["nomeescola"] == "ESCOLA <C>", "taxaabandono"] = 0.1
    assert _montar(resultados)["Q5"]["titulo"].startswith("1 escola de anos finais combina IDEB abaixo")
    q["taxaabandono"] = 0.0
    assert _montar(resultados)["Q5"]["titulo"].startswith("Nenhuma escola de anos finais combina IDEB abaixo")


def test_prioritarias_com_poucas_escolas_viram_aviso(resultados):
    resultados["Q5"] = resultados["Q5"].iloc[:3]
    c = _montar(resultados)["Q5"]
    assert "titulo" not in c and "escolas" in c["aviso"]


def test_ideb_de_edicao_anterior_ao_ano_escolhido_aparece_na_nota(resultados):
    c = _montar(resultados, 2026)
    assert "Edição 2025 do IDEB, a última até 2026" in c["Q5"]["nota"]
    assert "Edição 2025 do IDEB, a última até 2026" in c["Q8"]["nota"]


def test_infraestrutura_omite_perfis_com_poucas_escolas_so_no_grafico(resultados):
    c = _montar(resultados)["Q8"]
    assert c["graficos"][0]["categorias"] == ["Biblioteca e banda larga", "Nenhum dos dois"]
    assert any("não informada" in str(linha[2]) for linha in c["tabela"]["linhas"])


def test_cor_fixa_por_rede(resultados):
    cores = {}
    for c in capitulos.montar(resultados, ANO):
        for g in c["graficos"]:
            series = g.get("series", []) + [s for p in g.get("paineis", []) for s in p["series"]]
            for s in series:
                if s["nome"] in CORES_REDE:
                    cores.setdefault(s["nome"], set()).add(s["cor"])
    assert cores and all(v == {CORES_REDE[k]} for k, v in cores.items())


def test_titulo_de_quem_atende_lista_as_etapas_de_cada_rede(resultados):
    resultados["Q4a"] = pd.read_csv(io.StringIO("""ano,etapadetalhada,municipal,estadual,federal,privada
2025,Creche,80,,,20
2025,Pré-escola,70,,,30
2025,EJA fundamental,90,10,,
2025,Anos finais,10,70,,20
"""))
    assert _montar(resultados)["Q4"]["titulo"] == \
        "A rede municipal lidera em creche, pré-escola e EJA fundamental; a estadual, em anos finais"


def test_aviso_do_ideb_explica_a_falta_de_edicao(resultados):
    resultados["Q5"] = resultados["Q5"].iloc[0:0]
    assert "IDEB" in _montar(resultados, 2022)["Q5"]["aviso"]


def test_infraestrutura_diz_a_uf_e_descreve_as_duas_redes(resultados):
    c = _montar(resultados)["Q8"]
    assert c["titulo"] == ("Em SP, na rede municipal, escolas com biblioteca e banda larga têm abandono menor: "
                           "0,6%, contra 0,9% nas que não têm nenhum dos dois")
    resultados["Q8"] = pd.concat([resultados["Q8"], pd.read_csv(io.StringIO(
        "ano,dependencia,perfil,escolas_ideb,ideb_medio,abandono\n"
        "2025,Estadual,sem biblioteca / sem banda larga,144,5.21,1.27\n"))])
    assert _montar(resultados)["Q8"]["titulo"] == (
        "Em SP, escolas com biblioteca e banda larga têm abandono menor na rede municipal (0,6% contra 0,9%), "
        "mas maior na estadual (1,8% contra 1,3%)")


def test_salas_com_empate_destacam_as_duas_redes(resultados):
    c = _montar(resultados)["Q7"]
    assert c["titulo"] == ("As redes estadual e municipal têm a maior ocupação das salas: "
                           "1,46 e 1,45 turmas por sala em 2025")
    assert c["graficos"][0]["categorias"] == ["Estadual", "Municipal", "Federal"]
    assert c["graficos"][0]["destaque"] == [True, True, False]
    assert not any(c["graficos"][1]["destaque"])


def test_salas_sem_equipamento_informado_omitem_o_segundo_grafico(resultados):
    resultados["Q7"]["matriculas_por_multimidia"] = float("nan")
    assert len(_montar(resultados)["Q7"]["graficos"]) == 1


def test_turmas_deixam_claro_que_sao_so_as_redes_publicas(resultados):
    assert _montar(resultados)["Q3"]["titulo"] == (
        "A rede estadual mantém 476 das 506 turmas públicas (estaduais e municipais) "
        "de anos finais e ensino médio em São Carlos, 2025")


def test_cada_capitulo_diz_o_recorte(resultados):
    c = _montar(resultados)
    assert c["Q5"]["recorte"] == "São Carlos · anos finais · IDEB 2025"
    assert c["Q8"]["recorte"] == "SP · anos finais · IDEB 2025"
    assert c["Q6"]["recorte"] == "São Carlos · 2022"
    assert all("São Carlos" in c[q]["recorte"] for q in ["Q1", "Q2", "Q3", "Q4", "Q7"])


def test_redes_sempre_na_mesma_ordem(resultados):
    c = _montar(resultados)
    ordem = list(CORES_REDE)
    nomes = [[s["nome"] for s in c["Q4"]["graficos"][0]["series"]],
             [s["nome"] for s in c["Q4"]["graficos"][1]["paineis"][0]["series"]],
             *[[s["nome"] for s in p["series"]] for p in c["Q3"]["graficos"][0]["paineis"]]]
    for n in nomes:
        assert n == sorted(n, key=ordem.index)


def test_prioritarias_com_nome_sao_as_de_maior_abandono(resultados, monkeypatch):
    from painel.capitulos import prioridades
    monkeypatch.setattr(prioridades, "MAX_ROTULOS", 1)
    q = resultados["Q5"]
    q.loc[q["nomeescola"] == "ESCOLA <C>", "taxaabandono"] = 5.0
    pontos = _montar(resultados)["Q5"]["graficos"][0]["pontos"]
    assert [p["rotulo"] for p in pontos if p["nome_visivel"]] == ["ESCOLA <C>"]


def test_prioritarias_na_mesma_altura_nao_ganham_dois_nomes(resultados):
    q = resultados["Q5"]
    q.loc[q["nomeescola"] == "ESCOLA <C>", "taxaabandono"] = 4.0
    pontos = _montar(resultados)["Q5"]["graficos"][0]["pontos"]
    assert sum(p["nome_visivel"] for p in pontos) == 1
