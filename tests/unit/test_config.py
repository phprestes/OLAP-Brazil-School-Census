from datetime import date
from pathlib import Path

import pytest

from censo_dw.config import carregar

RAIZ = Path(__file__).resolve().parents[2]




def test_periodo_do_yaml_vira_lista_de_anos(cfg):
    assert cfg.anos == [2022, 2023, 2024, 2025]


def test_anos_e_dados_podem_ser_sobrescritos(tmp_path):
    c = carregar(anos="2023-2024", dados=tmp_path)
    assert c.anos == [2023, 2024]
    assert c.arquivos == tmp_path / "01_bronze" / "arquivos"
    assert c.bronze == tmp_path / "01_bronze" / "tabelas"
    assert c.silver == tmp_path / "02_silver"
    assert c.gold == tmp_path / "03_gold" / "parquet"
    assert c.gold_csv == tmp_path / "03_gold" / "csv"


def test_um_ano_so(cfg):
    assert carregar(anos="2024").anos == [2024]


def test_pasta_de_dados_relativa_e_resolvida_pela_raiz(cfg):
    assert cfg.dados == RAIZ / "data"
    assert cfg.usa_dados_reais


def test_data_de_referencia_e_a_ultima_quarta_de_maio(cfg):
    assert cfg.data_referencia_censo(2024) == date(2024, 5, 29)
    assert cfg.data_referencia_censo(2022) == date(2022, 5, 25)


def test_data_de_referencia_informada_no_yaml_prevalece(tmp_path):
    c = carregar()
    c.datas_referencia_censo[2024] = date(2024, 5, 22)
    assert c.data_referencia_censo(2024) == date(2024, 5, 22)


def test_fase_por_ano(cfg):
    assert cfg.fase(2019) == "pré-pandemia"
    assert cfg.fase(2020) == "pandemia"
    assert cfg.fase(2021) == "pandemia"
    assert cfg.fase(2022) == "pós-pandemia"


def test_faixa_escolar(cfg):
    assert cfg.faixa_escolar(0) == "0-3"
    assert cfg.faixa_escolar(5) == "4-5"
    assert cfg.faixa_escolar(14) == "11-14"
    assert cfg.faixa_escolar(17) == "15-17"
    with pytest.raises(ValueError):
        cfg.faixa_escolar(18)


def test_url_f1_usa_excecao_de_2025(cfg):
    assert cfg.url_f1(2024).endswith("microdados_censo_escolar_2024.zip")
    assert cfg.url_f1(2025).endswith("microdados_censo_escolar_2025_.zip")


def test_url_f2_padrao_e_excecoes(cfg):
    assert cfg.url_f2("rendimento", 2023) == (
        "https://download.inep.gov.br/informacoes_estatisticas/indicadores_educacionais/"
        "2023/tx_rend_escolas_2023.zip")
    assert cfg.url_f2("rendimento", 2017).endswith("/2017/TAXA_REND_2017_ESCOLAS.zip")
    assert cfg.url_f2("distorcao", 2015).endswith("/2015/distorcao_idade_serie/tdi_escolas_2015.zip")


def test_afd_nao_existe_antes_de_2016(cfg):
    assert cfg.url_f2("afd", 2015) is None
    assert cfg.url_f2("afd", 2016).endswith("/2016/AFD_2016_ESCOLAS.zip")


def test_mapas_do_yaml_ficam_disponiveis(cfg):
    assert cfg.etapas_f1["FUND_AF"] == "Anos finais"
    assert cfg.rendimento["3_CAT_MED"] == ("taxaAbandono", "Ensino médio")
    assert cfg.dependencia[4] == "Privada"
    assert cfg.grupos_adequacao[5] == "Sem curso superior completo"
    assert cfg.etapas[5] == ("EJA fundamental", "EJA", None)
    assert cfg.data_censo_demografico == date(2022, 7, 31)


def test_sql_e_scripts_ficam_em_src():
    from censo_dw.config import SQL
    assert SQL == RAIZ / "src" / "sql"
    assert (SQL / "01_criar_tabelas.sql").exists()
    assert sorted(p.name for p in (RAIZ / "src" / "pipeline").glob("0*.py")) == [
        "01_extrair.py", "02_bronze.py", "03_silver.py", "04_gold.py", "05_carregar.py",
        "06_validar.py", "07_consultas.py"]


def test_painel_e_um_app_separado_fora_do_pipeline():
    from censo_dw import cli
    assert "painel" not in cli.PASSOS
    assert (RAIZ / "src" / "painel" / "compose.yaml").exists()


def test_certificado_intermediario_em_config(cfg):
    assert cfg.bruto["http"]["certificado_intermediario"] == "config/rnp.pem"
    assert (RAIZ / "config" / "rnp.pem").exists()


def test_tudo_segue_o_makefile_e_nao_recria_as_tabelas():
    from censo_dw import cli
    assert "banco" not in cli.passos_de("tudo")
    assert cli.passos_de("tudo") == ["extrair", "bronze", "silver", "gold", "carregar", "validar", "consultas"]


def test_apendice_do_relatorio_em_config(cfg):
    assert cfg.apendice == RAIZ / "docs" / "relatorio" / "02" / "consultas"
