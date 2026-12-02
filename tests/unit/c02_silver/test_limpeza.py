from pyspark.sql import functions as F

from censo_dw.c02_silver.limpeza import idade_sidra, mapear, normalizar_nome, numero


def _valores(spark, valores, expr):
    df = spark.createDataFrame([(v,) for v in valores], "v string")
    return [r[0] for r in df.select(expr(F.col("v"))).collect()]


def test_numero_converte_ausencias_em_nulo(spark, cfg):
    conv = lambda c: numero(c, cfg)
    assert _valores(spark, ["--", "***", "ND", "-", "", None], conv) == [None] * 6


def test_numero_troca_virgula_decimal_e_descarta_88888(spark, cfg):
    conv = lambda c: numero(c, cfg)
    assert _valores(spark, ["3,5", " 12 ", "88888", "0"], conv) == [3.5, 12.0, None, 0.0]


def test_normalizar_nome(spark):
    assert _valores(spark, ["  Escola   Um ", "escola dois", None], normalizar_nome) == \
        ["ESCOLA UM", "ESCOLA DOIS", ""]


def test_mapear_codigo_desconhecido_vira_nulo(spark):
    df = spark.createDataFrame([(1.0,), (2.0,), (9.0,), (None,)], "v double")
    r = [x[0] for x in df.select(mapear(F.col("v"), {1: "Urbana", 2: "Rural"})).collect()]
    assert r == ["Urbana", "Rural", None, None]


def test_idade_sidra_so_idades_simples(spark):
    rotulos = ["Menos de 1 ano", "1 ano", "12 anos", "Total", "0 a 4 anos",
               "Menos de 1 mês", "2 meses", "100 anos ou mais"]
    assert _valores(spark, rotulos, idade_sidra) == [0, 1, 12, None, None, None, None, None]
