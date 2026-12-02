from censo_dw.c02_silver.limpeza import limpar_escola, municipios_ibge, populacao_por_idade


def _f1(spark, cfg, linhas):
    cols = cfg.colunas_escola[2:3] + cfg.colunas_escola[4:] + list(cfg.infraestrutura) \
        + list(cfg.medidas_infraestrutura)
    esquema = "coEntidade int, ano int, codMunicipio int, " + ", ".join(f"{c} string" for c in cols)
    return spark.createDataFrame([(l[0], l[1], 3548906, *[l[2].get(c) for c in cols]) for l in linhas],
                                 esquema)


def test_escola_limpa_com_rotulos_indicadores_e_medidas(spark, cfg):
    bruto = {"NO_ENTIDADE": " Escola   A", "TP_DEPENDENCIA": "4", "TP_LOCALIZACAO": "2",
             "IN_BIBLIOTECA": "1", "IN_INTERNET": "0", "QT_SALAS_UTILIZADAS": "12",
             "QT_EQUIP_TV": "88888"}
    r = limpar_escola(_f1(spark, cfg, [(7, 2024, bruto)]), cfg).first()
    assert (r.coEntidade, r.ano, r.codMunicipio, r.nomeEscola, r.zona, r.dependencia, r.esfera) == \
        (7, 2024, 3548906, "ESCOLA A", "Rural", "Privada", "Privada")
    assert (r.temBiblioteca, r.temInternet, r.temQuadra) == (True, False, None)
    assert (r.qtSalasUtilizadas, r.qtEquipTv) == (12, None)


def test_esfera_publica_para_redes_publicas(spark, cfg):
    r = limpar_escola(_f1(spark, cfg, [(7, 2024, {"TP_DEPENDENCIA": "3"})]), cfg).first()
    assert (r.dependencia, r.esfera) == ("Municipal", "Pública")


def test_municipios_com_regiao_imediata_quando_falta_microrregiao(spark):
    json = ['{"id": 3548906, "nome": "São Carlos", "microrregiao": {"mesorregiao": '
            '{"UF": {"sigla": "SP", "regiao": {"nome": "Sudeste"}}}}}',
            '{"id": 1100015, "nome": "Alta Floresta", "microrregiao": null, '
            '"regiao-imediata": {"regiao-intermediaria": {"UF": {"sigla": "RO", '
            '"regiao": {"nome": "Norte"}}}}}']
    m = municipios_ibge(spark.read.json(spark.sparkContext.parallelize(json)))
    r = {x.codMunicipio: (x.municipio, x.uf, x.regiao) for x in m.collect()}
    assert r == {3548906: ("São Carlos", "SP", "Sudeste"), 1100015: ("Alta Floresta", "RO", "Norte")}


def test_populacao_idades_simples_ate_17_e_sexo_total(spark, cfg):
    linhas = [("Valor", "Município (Código)", "Idade", "Sexo"),
              ("100", "3548906", "Menos de 1 ano", "Total"),
              ("50", "3548906", "Menos de 1 ano", "Homens"),
              ("200", "3548906", "17 anos", "Total"),
              ("300", "3548906", "18 anos", "Total"),
              ("999", "3548906", "Total", "Total")]
    pop = spark.createDataFrame(linhas, "V string, D1C string, D4N string, D6N string")
    r = sorted(tuple(x) for x in populacao_por_idade(pop, cfg).collect())
    assert r == [(3548906, 0, 100), (3548906, 17, 200)]
