import pytest

from censo_dw.c02_silver.despivotagem import (TAXAS, afd_longo, f1_por_etapa, ideb_por_edicao,
                                                  taxas_por_etapa)


def _f1(spark, cfg, linhas):
    """linhas: dicts com coEntidade, ano, codMunicipio e QT_* (texto, como na bronze)."""
    cols = [f"QT_{m}_{s}" for m in ("MAT", "TUR", "DOC") for s in cfg.etapas_f1]
    dados = [(l["coEntidade"], l["ano"], l["codMunicipio"], *[l.get(c) for c in cols]) for l in linhas]
    esquema = "coEntidade int, ano int, codMunicipio int, " + ", ".join(f"{c} string" for c in cols)
    return spark.createDataFrame(dados, esquema)


def test_f1_vira_uma_linha_por_etapa_com_matricula(spark, cfg):
    f1 = _f1(spark, cfg, [{"coEntidade": 1, "ano": 2024, "codMunicipio": 3548906,
                           "QT_MAT_FUND_AF": "120", "QT_TUR_FUND_AF": "4", "QT_DOC_FUND_AF": "9",
                           "QT_MAT_MED": "0", "QT_MAT_INF_CRE": "--"}])
    r = f1_por_etapa(f1, cfg).collect()
    assert [(x.etapa, x.qtMatriculas, x.qtTurmas, x.qtDocentes) for x in r] == \
        [("Anos finais", 120, 4, 9)]


def test_taxas_juntam_rendimento_e_distorcao(spark, cfg):
    rend = spark.createDataFrame([(1, "90,0", "7,5", "2,5", "--")],
                                 "coEntidade int, `1_CAT_FUN_AF` string, `2_CAT_FUN_AF` string, "
                                 "`3_CAT_FUN_AF` string, `1_CAT_MED` string")
    dist = spark.createDataFrame([(1, "15,2"), (2, "30")], "coEntidade int, FUN_AF_CAT_0 string")
    t = taxas_por_etapa([(rend, cfg.rendimento, 2024), (dist, cfg.distorcao, 2024)], cfg, spark)
    linhas = {(r.coEntidade, r.etapa): r for r in t.collect()}
    af = linhas[(1, "Anos finais")]
    assert (af.ano, af.taxaAprovacao, af.taxaReprovacao, af.taxaAbandono, af.taxaDistorcao) == \
        (2024, 90.0, 7.5, 2.5, 15.2)
    assert linhas[(2, "Anos finais")].taxaAprovacao is None
    assert (1, "Ensino médio") not in linhas          # só "--": sem dado, sem linha
    assert t.columns == ["coEntidade", "etapa", "ano"] + TAXAS


def test_taxas_sem_coluna_conhecida_e_erro(spark, cfg):
    df = spark.createDataFrame([(1, "3")], "coEntidade int, OUTRA string")
    with pytest.raises(ValueError, match="nenhuma coluna conhecida"):
        taxas_por_etapa([(df, cfg.rendimento, 2024)], cfg, spark)


def test_taxas_sem_planilhas_devolve_vazio(spark, cfg):
    assert taxas_por_etapa([], cfg, spark).count() == 0


def test_afd_por_etapa_e_grupo_sem_educacao_infantil(spark, cfg):
    df = spark.createDataFrame([(1, "60", "40", "--", "50")],
                               "coEntidade int, FUN_AF_CAT_1 string, FUN_AF_CAT_2 string, "
                               "FUN_AF_CAT_3 string, INF_CAT_1 string")
    r = sorted((x.etapa, x.grupo, x.pcDocencias, x.ano) for x in afd_longo(df, 2023, cfg).collect())
    assert r == [("Anos finais", 1, 60.0, 2023), ("Anos finais", 2, 40.0, 2023)]


def test_afd_sem_colunas_e_erro(spark, cfg):
    df = spark.createDataFrame([(1, "60")], "coEntidade int, INF_CAT_1 string")
    with pytest.raises(ValueError):
        afd_longo(df, 2023, cfg)


def test_ideb_so_edicoes_do_periodo_e_com_resultado(spark, cfg):
    df = spark.createDataFrame(
        [(1, "5,1", "250", "6,0", "0,85", "4,9", "-", "-", "-", "0,9", "-"),
         (2, "-", "-", "-", "-", "-", "4,0", "200", "5,0", "0,8", "4,0")],
        "coEntidade int, VL_OBSERVADO_2023 string, VL_NOTA_MATEMATICA_2023 string, "
        "VL_NOTA_MEDIA_2023 string, VL_INDICADOR_REND_2023 string, VL_OBSERVADO_2019 string, "
        "VL_OBSERVADO_2025 string, VL_NOTA_MATEMATICA_2025 string, VL_NOTA_MEDIA_2025 string, "
        "VL_INDICADOR_REND_2025 string, VL_NOTA_PORTUGUES_2025 string")
    r = {(x.coEntidade, x.ano): x for x in ideb_por_edicao(df, "Anos finais", cfg).collect()}
    assert set(r) == {(1, 2023), (1, 2025), (2, 2025)}   # 2019 fora do período; 2/2023 vazio
    assert (r[(1, 2023)].ideb, r[(1, 2023)].notaPortugues, r[(1, 2023)].etapa) == \
        (5.1, None, "Anos finais")
