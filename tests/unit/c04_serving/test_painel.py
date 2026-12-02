import io
import json
import re

import pandas as pd
import pytest

from censo_dw.c04_serving import painel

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
    "Q4b": """dependencia,2024,2025
Estadual,8100,8146
Municipal,850,881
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


@pytest.fixture
def resultados():
    return {k: pd.read_csv(io.StringIO(v)) for k, v in CSV.items()}


def _por_id(capitulos):
    return {c["id"]: c for c in capitulos}


def test_capitulos_na_ordem_da_narrativa(resultados):
    assert [c["id"] for c in painel.capitulos(resultados)] == \
        ["Q1", "Q6", "Q4", "Q2", "Q5", "Q3", "Q7", "Q8"]


def test_todo_capitulo_tem_titulo_decisao_grafico_e_tabela(resultados):
    for c in painel.capitulos(resultados):
        assert c["titulo"] and c["decisao"] and c["nota"]
        assert c["graficos"] and c["tabela"]["linhas"]


def test_consulta_ausente_nao_derruba_o_painel(resultados):
    del resultados["Q7"]
    assert "Q7" not in _por_id(painel.capitulos(resultados))


def test_numeros_no_formato_brasileiro():
    assert painel.numero(49004) == "49.004"
    assert painel.numero(1.456, 2) == "1,46"
    assert painel.porcentagem(57.3) == "57%"


def test_titulo_do_retrato_vem_dos_dados(resultados):
    titulo = _por_id(painel.capitulos(resultados))["Q1"]["titulo"]
    assert titulo == "São Carlos tem 400 matrículas na educação básica em 2025, 75% delas no ensino fundamental"


def test_titulo_de_vagas_aponta_a_menor_cobertura(resultados):
    c = _por_id(painel.capitulos(resultados))["Q6"]
    assert c["titulo"] == "A creche atende 57% das crianças de 0 a 3 anos em São Carlos"
    barras = c["graficos"][0]
    assert barras["destaque"] == [True, True, False]          # abaixo de 100%


def test_titulo_do_fluxo_aponta_a_rede_acima_da_uf(resultados):
    titulo = _por_id(painel.capitulos(resultados))["Q2"]["titulo"]
    assert titulo == ("Na rede estadual, o abandono nos anos finais do município (1,2%) "
                      "supera o da UF (1,0%) em 2025")


def test_escolas_prioritarias_abaixo_da_mediana_de_ideb_e_acima_da_de_abandono(resultados):
    c = _por_id(painel.capitulos(resultados))["Q5"]
    assert c["titulo"].startswith("2 escolas de anos finais combinam IDEB abaixo da mediana")
    destacadas = [p["rotulo"] for p in c["graficos"][0]["pontos"] if p["destaque"]]
    assert destacadas == ["ESCOLA A", "ESCOLA <C>"]


def test_infraestrutura_omite_perfis_com_poucas_escolas_so_no_grafico(resultados):
    c = _por_id(painel.capitulos(resultados))["Q8"]
    assert all("não informada" not in cat for cat in c["graficos"][0]["categorias"])
    assert any("não informada" in str(linha[2]) for linha in c["tabela"]["linhas"])


def test_cor_fixa_por_rede(resultados):
    cores = {}
    for c in painel.capitulos(resultados):
        for g in c["graficos"]:
            for s in g.get("series", []):
                if s["nome"] in painel.CORES_REDE:
                    cores.setdefault(s["nome"], set()).add(s["cor"])
    assert cores and all(len(v) == 1 for v in cores.values())


def test_html_embute_os_dados_sem_abrir_tags(resultados, tmp_path):
    destino = painel.gerar(resultados, tmp_path / "painel.html")
    html = destino.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>")
    dados = re.search(r'<script id="dados" type="application/json">(.*?)</script>', html, re.S).group(1)
    assert "<C>" not in dados and "\\u003cC\\u003e" in dados
    assert json.loads(dados)[0]["id"] == "Q1"


def test_le_os_csvs_da_pasta_de_resultados(resultados, tmp_path):
    for nome, df in resultados.items():
        df.to_csv(tmp_path / f"{nome}.csv", index=False)
    destino = painel.executar(tmp_path, tmp_path / "painel.html")
    assert destino.exists()


def test_titulo_de_quem_atende_lista_as_etapas_de_cada_rede(resultados):
    resultados["Q4a"] = pd.read_csv(io.StringIO("""ano,etapadetalhada,municipal,estadual,federal,privada
2025,Creche,80,,,20
2025,Pré-escola,70,,,30
2025,EJA fundamental,90,10,,
2025,Anos finais,10,70,,20
"""))
    titulo = _por_id(painel.capitulos(resultados))["Q4"]["titulo"]
    assert titulo == "A rede municipal lidera em creche, pré-escola e EJA fundamental; a estadual, em anos finais"
