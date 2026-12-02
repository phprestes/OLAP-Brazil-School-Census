import logging

from censo_dw.c02_silver.integracao import (codigo_escola, juntar_tabelas_f1, ligar_ao_censo,
                                                recortar_f1)


def test_tabelas_de_2025_sao_juntadas_pelo_codigo_da_escola(spark):
    escola = spark.createDataFrame([("1", "A"), ("2", "B")], "CO_ENTIDADE string, NO_ENTIDADE string")
    mat = spark.createDataFrame([("1", "10", "x")], "CO_ENTIDADE string, QT_MAT_MED string, NO_ENTIDADE string")
    tur = spark.createDataFrame([("2", "3")], "CO_ENTIDADE string, QT_TUR_MED string")
    df = juntar_tabelas_f1({"escola": escola, "matricula": mat, "turma": tur},
                           ["QT_MAT_MED", "QT_TUR_MED"])
    r = {x.CO_ENTIDADE: x for x in df.collect()}
    assert (r["1"].NO_ENTIDADE, r["1"].QT_MAT_MED, r["1"].QT_TUR_MED) == ("A", "10", None)
    assert r["2"].QT_TUR_MED == "3"


def test_recorte_tipa_codigos_e_filtra_uf_e_municipio(spark, cfg):
    df = spark.createDataFrame([("2024", "1", "3548906"), ("2024", "2", "3304557"),
                                ("2024", "3", "3550308")],
                               "NU_ANO_CENSO string, CO_ENTIDADE string, CO_MUNICIPIO string")
    assert sorted(r.coEntidade for r in recortar_f1(df, cfg, [35], []).collect()) == [1, 3]
    r = recortar_f1(df, cfg, [35], [3548906]).collect()
    assert [(x.coEntidade, x.ano, x.codMunicipio) for x in r] == [(1, 2024, 3548906)]


def test_codigo_da_escola_renomeado_e_rodape_descartado(spark, cfg):
    df = spark.createDataFrame([("35000001", "x"), ("Fonte: INEP", "y"), (None, "z")],
                               "ID_ESCOLA string, v string")
    r = codigo_escola(df, ["CO_ENTIDADE", "ID_ESCOLA"], cfg).collect()
    assert [(x.coEntidade, x.v) for x in r] == [(35000001, "x")]


def _base(spark):
    return spark.createDataFrame([(1, 2023, 10, 100, 1000), (1, 2024, 11, 100, 1000)],
                                 "coEntidade int, ano int, chaveEscola int, chaveLocalizacao int, "
                                 "chaveInfraestrutura int")


def test_ligar_ao_censo_avisa_escola_sem_censo_no_ano(spark, caplog):
    tempo_ano = spark.createDataFrame([(2023, 5), (2024, 6), (2025, 7)], "ano int, chaveTempo int")
    fato = spark.createDataFrame([(1, 2023, 4.0), (1, 2025, 5.0), (9, 2023, 6.0)],
                                 "coEntidade int, ano int, ideb double")
    with caplog.at_level(logging.INFO, logger="censo_dw"):
        r = ligar_ao_censo(fato, _base(spark), tempo_ano, "desempenho").collect()
    assert [(x.chaveEscola, x.chaveTempo, x.ideb) for x in r] == [(10, 5, 4.0)]
    texto = caplog.text
    assert "1 linhas de escolas fora do Censo carregado" in texto
    assert "1 de 2 linhas de escolas sem registro no Censo do mesmo ano" in texto
