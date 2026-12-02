from datetime import date

from censo_dw.c03_gold.dimensoes import (dim_escola, dim_etapa, dim_faixa_etaria,
                                               dim_grupo_adequacao, dim_infraestrutura,
                                               dim_localizacao, dim_tempo)


def test_tempo_e_calendario_diario_do_periodo(spark, cfg):
    tempo, tempo_ano, chave_demografico = dim_tempo(cfg, spark)
    assert tempo.count() == 1461                       # 2022 a 2025
    assert tempo.columns == ["chaveTempo", "data", "dia", "mes", "trimestre", "semestre",
                             "ano", "fase"]
    r = tempo.filter("data = DATE'2024-08-15'").first()
    assert (r.dia, r.mes, r.trimestre, r.semestre, r.ano, r.fase) == \
        (15, 8, 3, 2, 2024, "pós-pandemia")
    chaves = {x.ano: x.chaveTempo for x in tempo_ano.collect()}
    datas = {x.chaveTempo: x.data for x in tempo.collect()}
    assert datas[chaves[2024]] == date(2024, 5, 29)
    assert datas[chave_demografico] == date(2022, 7, 31)


def test_tempo_inclui_2022_mesmo_com_periodo_posterior(spark):
    from censo_dw.config import carregar
    tempo, _, chave = dim_tempo(carregar(anos="2024"), spark)
    assert tempo.agg({"data": "min"}).first()[0] == date(2022, 1, 1)
    assert chave is not None


def test_dimensoes_fixas(spark, cfg):
    etapa = dim_etapa(cfg, spark)
    assert etapa.count() == 7
    assert etapa.filter("etapaDetalhada = 'Anos finais'").first().faixaEtariaReferencia == "11-14"
    faixa = dim_faixa_etaria(cfg, spark)
    assert faixa.count() == 18
    r = faixa.filter("idade = 4").first()
    assert (r.faixaEscolar, r.etapaReferencia) == ("4-5", "Pré-escola")
    assert dim_grupo_adequacao(cfg, spark).count() == 5


def test_localizacao_numera_municipios_por_codigo(spark):
    m = spark.createDataFrame([(3548906, "São Carlos", "SP", "Sudeste"),
                               (1100015, "Alta Floresta", "RO", "Norte")],
                              "codMunicipio int, municipio string, uf string, regiao string")
    loc = {r.codMunicipio: r for r in dim_localizacao(m).collect()}
    assert (loc[1100015].chaveLocalizacao, loc[3548906].chaveLocalizacao) == (1, 2)
    assert loc[3548906].pais == "Brasil"
    assert dim_localizacao(m).columns == ["chaveLocalizacao", "codMunicipio", "municipio", "uf",
                                          "regiao", "pais"]


def _escola(spark, cfg, linhas):
    """Linhas de censo_escola (silver): (coEntidade, ano, dict de atributos)."""
    attrs = ["nomeEscola", "zona", "dependencia", "esfera"]
    flags = list(cfg.infraestrutura.values())
    esquema = ("coEntidade int, ano int, " + ", ".join(f"{a} string" for a in attrs) + ", "
               + ", ".join(f"{f} boolean" for f in flags))
    return spark.createDataFrame([(l[0], l[1], *[l[2].get(a) for a in attrs + flags]) for l in linhas],
                                 esquema)


def test_infraestrutura_uma_linha_por_combinacao(spark, cfg):
    tudo = {c: True for c in cfg.infraestrutura.values()}
    sem_bib = dict(tudo, temBiblioteca=False)
    sem_info = dict(tudo, temBiblioteca=None)
    escolas = _escola(spark, cfg, [(1, 2023, tudo), (2, 2023, tudo), (1, 2024, sem_bib), (3, 2024, sem_info)])
    dim, chaves = dim_infraestrutura(escolas, cfg)
    assert dim.count() == 3
    k = {(r.coEntidade, r.ano): r.chaveInfraestrutura for r in chaves.collect()}
    assert k[(1, 2023)] == k[(2, 2023)] != k[(1, 2024)]
    linha = dim.filter(f"chaveInfraestrutura = {k[(3, 2024)]}").first()
    assert linha.temBiblioteca is None and linha.temQuadra is True


def test_escola_scd2_cria_versao_quando_cadastro_muda(spark, cfg):
    base = {"nomeEscola": "ESCOLA A", "zona": "Urbana", "dependencia": "Municipal", "esfera": "Pública"}
    estadual = dict(base, dependencia="Estadual")
    privada = dict(base, dependencia="Privada", esfera="Privada")
    escolas = _escola(spark, cfg, [(7, 2022, base), (7, 2023, base), (7, 2024, estadual), (8, 2022, privada)])
    dim, chaves = dim_escola(escolas)
    linhas = sorted((r.chaveEscola, r.coEntidade, r.nomeEscola, r.dependencia, r.esfera)
                    for r in dim.collect())
    assert linhas == [(1, 7, "ESCOLA A", "Municipal", "Pública"),
                      (2, 7, "ESCOLA A", "Estadual", "Pública"),
                      (3, 8, "ESCOLA A", "Privada", "Privada")]
    k = {(r.coEntidade, r.ano): r.chaveEscola for r in chaves.collect()}
    assert (k[(7, 2022)], k[(7, 2023)], k[(7, 2024)], k[(8, 2022)]) == (1, 1, 2, 3)
    assert dim.columns == ["chaveEscola", "coEntidade", "nomeEscola", "zona", "dependencia", "esfera"]
