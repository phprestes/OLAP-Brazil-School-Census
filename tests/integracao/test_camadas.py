"""Camadas bronze, silver e gold (E2 a T5) sobre os dados sintéticos de tests/sinteticos.py."""
import pandas as pd
import pytest

from censo_dw import c02_silver, c03_gold
from censo_dw.c01_bronze import ingestao
from censo_dw.config import carregar
from tests.sinteticos import gerar


SILVER = {"censo_escola", "censo_etapa", "indicador_taxas", "indicador_afd", "ideb_escola",
          "ibge_municipio", "ibge_populacao", "conferencia_matriculas", "conferencia_populacao"}


@pytest.fixture(scope="module")
def cfg(spark, tmp_path_factory):
    pasta = tmp_path_factory.mktemp("dados")
    gerar(pasta)
    c = carregar(dados=pasta, anos="2022-2024")
    ingestao.executar(c, spark)
    c02_silver.executar(c, spark)
    c03_gold.executar(c, spark)
    return c


@pytest.fixture(scope="module")
def gold_csv(cfg):
    return {p.stem: pd.read_csv(p) for p in cfg.gold_csv.glob("*.csv")}


def test_silver_persistida_em_parquet(cfg, spark):
    assert {p.name for p in cfg.silver.iterdir() if p.is_dir()} == SILVER
    escola = spark.read.parquet(str(cfg.silver / "censo_escola"))
    assert dict(escola.dtypes)["temBiblioteca"] == "boolean"
    assert escola.filter("coEntidade = 33000001").count() == 0      # recorte SP


def test_gold_em_parquet_e_csv(cfg, gold_csv):
    assert {p.name for p in cfg.gold.iterdir() if p.is_dir()} == set(gold_csv)


def test_gera_um_csv_por_tabela_e_as_conferencias(gold_csv):
    assert set(gold_csv) == {"tempo", "escola", "localizacao", "etapa", "infraestrutura",
                             "grupoAdequacao", "faixaEtaria", "atendimentoEscolar",
                             "desempenhoEscolar", "formacaoDocente", "populacao",
                             "infraestruturaEscola", "conferenciaMatriculas",
                             "conferenciaPopulacao"}


@pytest.mark.parametrize("tabela, chave", [
    ("atendimentoEscolar", ["chaveTempo", "chaveEscola", "chaveLocalizacao", "chaveEtapa",
                            "chaveInfraestrutura"]),
    ("desempenhoEscolar", ["chaveTempo", "chaveEscola", "chaveEtapa"]),
    ("formacaoDocente", ["chaveTempo", "chaveEscola", "chaveEtapa", "chaveGrupoAdequacao"]),
    ("infraestruturaEscola", ["chaveTempo", "chaveEscola"]),
    ("populacao", ["chaveLocalizacao", "chaveFaixaEtaria"]),
])
def test_fatos_nao_vazios_e_com_grao_unico(gold_csv, tabela, chave):
    df = gold_csv[tabela]
    assert len(df) > 0
    assert not df.duplicated(chave).any()


def test_recorte_sp_exclui_escola_do_rio(gold_csv):
    assert 33000001 not in set(gold_csv["escola"]["coEntidade"])


def test_escola_que_mudou_de_rede_tem_duas_versoes(gold_csv):
    versoes = gold_csv["escola"].query("coEntidade == 35000004")
    assert sorted(versoes["dependencia"]) == ["Estadual", "Municipal"]


def test_fatos_apontam_para_a_data_do_censo(gold_csv):
    tempo = gold_csv["tempo"].set_index("chaveTempo")
    datas = set(tempo.loc[gold_csv["atendimentoEscolar"]["chaveTempo"].unique(), "data"])
    assert datas == {"2022-05-25", "2023-05-31", "2024-05-29"}
    assert set(tempo.loc[gold_csv["populacao"]["chaveTempo"].unique(), "data"]) == {"2022-07-31"}


def test_taxas_so_nas_etapas_com_rendimento(gold_csv):
    etapa = gold_csv["etapa"].set_index("chaveEtapa")["etapaDetalhada"]
    f = gold_csv["atendimentoEscolar"]
    com_taxa = f[f["taxaAprovacao"].notna()]["chaveEtapa"].map(etapa)
    assert set(com_taxa) <= {"Anos iniciais", "Anos finais", "Ensino médio"}


def test_populacao_de_0_a_17_anos(gold_csv):
    assert gold_csv["populacao"]["chaveFaixaEtaria"].nunique() == 18


def test_conferencias(gold_csv):
    m = gold_csv["conferenciaMatriculas"]
    assert list(m.columns) == ["codMunicipio", "ano", "nivel", "matriculas"]
    assert set(m["nivel"]) == {"Educação infantil", "Ensino fundamental"}
    p = gold_csv["conferenciaPopulacao"]
    assert list(p.columns) == ["codMunicipio", "faixa", "pessoas"]
    assert set(p["faixa"]) == {"0-4", "5-9", "10-14"}
