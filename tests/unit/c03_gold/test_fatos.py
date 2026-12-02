import logging

from censo_dw.c03_gold.fatos import (fato_atendimento, fato_infraestrutura_escola,
                                          fato_populacao)


def _etapa(spark):
    return spark.createDataFrame([("Anos finais", 4), ("Creche", 1)], "etapa string, chaveEtapa int")


def _base(spark):
    return spark.createDataFrame([(1, 2024, 3548906, 10, 100, 1000)],
                                 "coEntidade int, ano int, codMunicipio int, chaveEscola int, "
                                 "chaveLocalizacao int, chaveInfraestrutura int")


def test_atendimento_liga_taxas_e_avisa_rendimento_sem_matricula(spark, caplog):
    etapas = spark.createDataFrame([(1, 2024, 3548906, "Anos finais", 100, 4, 8),
                                    (1, 2024, 3548906, "Creche", 30, 2, 3)],
                                   "coEntidade int, ano int, codMunicipio int, etapa string, "
                                   "qtMatriculas int, qtTurmas int, qtDocentes int")
    taxas = spark.createDataFrame([(1, "Anos finais", 2024, 90.0, 5.0, 5.0, 12.0),
                                   (1, "Ensino médio", 2024, 80.0, 10.0, 10.0, 20.0)],
                                  "coEntidade int, etapa string, ano int, taxaAprovacao double, "
                                  "taxaReprovacao double, taxaAbandono double, taxaDistorcao double")
    tempo_ano = spark.createDataFrame([(2024, 6)], "ano int, chaveTempo int")
    with caplog.at_level(logging.INFO, logger="censo_dw"):
        d = fato_atendimento(etapas, taxas, _base(spark), tempo_ano, _etapa(spark))
        r = {x.chaveEtapa: x for x in d.collect()}
    assert d.columns[:5] == ["chaveTempo", "chaveEscola", "chaveLocalizacao", "chaveEtapa",
                             "chaveInfraestrutura"]
    assert (r[4].qtMatriculas, r[4].taxaAbandono, r[4].chaveTempo) == (100, 5.0, 6)
    assert r[1].taxaAprovacao is None
    assert "1 linhas de rendimento/distorção sem matrícula no Censo" in caplog.text


def test_infraestrutura_so_escolas_com_matricula(spark, cfg):
    cols = list(cfg.medidas_infraestrutura.values())
    f1 = spark.createDataFrame([(1, 2024, 20, 1, 2, 3, None), (2, 2024, 5, 0, 0, 0, 0)],
                               "coEntidade int, ano int, " + ", ".join(f"{c} int" for c in cols))
    etapas = spark.createDataFrame([(1, 2024)], "coEntidade int, ano int")
    tempo_ano = spark.createDataFrame([(2024, 6)], "ano int, chaveTempo int")
    r = fato_infraestrutura_escola(f1, etapas, _base(spark), tempo_ano, cfg).collect()
    assert [(x.chaveEscola, x.qtSalasUtilizadas, x.qtEquipMultimidia) for x in r] == [(10, 20, None)]


def test_populacao_recebe_chaves(spark):
    pop = spark.createDataFrame([(3548906, 0, 100), (3548906, 17, 200), (9999999, 1, 5)],
                                "codMunicipio int, idade int, qtPessoas int")
    loc = spark.createDataFrame([(3548906, 1)], "codMunicipio int, chaveLocalizacao int")
    faixa = spark.createDataFrame([(0, 1), (17, 18)], "idade int, chaveFaixaEtaria int")
    r = fato_populacao(pop, loc, faixa, 943)
    assert r.columns == ["chaveTempo", "chaveLocalizacao", "chaveFaixaEtaria", "qtPessoas"]
    assert sorted(tuple(x) for x in r.collect()) == [(943, 1, 1, 100), (943, 1, 18, 200)]
