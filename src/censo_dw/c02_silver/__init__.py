"""Camada silver (T1–T3): lê a bronze e grava em 02_silver tabelas limpas,
integradas e despivotadas, já no recorte de config/pipeline.yaml."""
from functools import reduce

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from censo_dw.config import Config
from censo_dw.log import log
from censo_dw.c02_silver import despivotagem as T3
from censo_dw.c02_silver.integracao import (codigo_escola, juntar_tabelas_f1, recortar_f1,
                                        selecionar_colunas)
from censo_dw.c02_silver.limpeza import (colunas_sidra, limpar_escola, linhas_sidra, municipios_ibge,
                                     numero, populacao_por_idade)

GRUPOS_SIDRA = {"0 a 4 anos": "0-4", "5 a 9 anos": "5-9", "10 a 14 anos": "10-14"}


def _colunas_f1(cfg: Config) -> tuple[list[str], list[str]]:
    medidas = [f"QT_{m}_{s}" for m in ("MAT", "TUR", "DOC") for s in cfg.etapas_f1]
    medidas += list(cfg.totais_nivel_f1)
    usar = (cfg.colunas_escola + list(cfg.infraestrutura) + list(cfg.medidas_infraestrutura)
            + medidas)
    return usar, medidas


def ler_f1(cfg: Config, spark: SparkSession) -> DataFrame:
    """F1 de todos os anos no layout da tabela única, já no recorte."""
    usar, medidas = _colunas_f1(cfg)
    partes = []
    for ano in cfg.anos:
        unica = cfg.bronze / "F1" / f"ano={ano}"
        tabelas = cfg.bronze / "F1_tabelas" / f"ano={ano}"
        if unica.exists():
            df = spark.read.parquet(str(unica))
        elif tabelas.exists():
            df = juntar_tabelas_f1({t.name: spark.read.parquet(str(t))
                                    for t in sorted(tabelas.iterdir()) if t.is_dir()}, medidas)
        else:
            log.warning("F1 de %d não está na bronze; ano ignorado", ano)
            continue
        partes.append(selecionar_colunas(df, usar, f"F1 {ano}"))
    if not partes:
        raise SystemExit("Nenhum ano de F1 na bronze; rode o passo 02_bronze.")
    return recortar_f1(reduce(DataFrame.unionByName, partes), cfg, cfg.ufs, cfg.municipios)


def ler_planilha(cfg: Config, spark: SparkSession, pasta: str, nome: str,
                 colunas_codigo: list[str]) -> DataFrame | None:
    destino = cfg.bronze / pasta / nome
    if not destino.exists():
        log.warning("%s/%s não está na bronze", pasta, nome)
        return None
    return codigo_escola(spark.read.parquet(str(destino)), colunas_codigo, cfg)


def _taxas(cfg, spark):
    planilhas = []
    for ano in cfg.anos:
        for tipo, mapa in (("rendimento", cfg.rendimento), ("distorcao", cfg.distorcao)):
            df = ler_planilha(cfg, spark, "F2", f"{tipo}_{ano}", cfg.f2["colunas_codigo_escola"])
            if df is not None:
                planilhas.append((df, mapa, ano))
    return T3.taxas_por_etapa(planilhas, cfg, spark)


def _afd(cfg, spark):
    partes = []
    for ano in cfg.anos:
        if cfg.url_f2("afd", ano) is None:
            continue
        df = ler_planilha(cfg, spark, "F2", f"afd_{ano}", cfg.f2["colunas_codigo_escola"])
        if df is not None:
            partes.append(T3.afd_longo(df, ano, cfg))
    if partes:
        return reduce(DataFrame.unionByName, partes)
    return spark.createDataFrame([], "coEntidade int, etapa string, grupo int, pcDocencias double, ano int")


def _ideb(cfg, spark):
    partes = []
    for arquivo, etapa in cfg.f3["etapas"].items():
        df = ler_planilha(cfg, spark, "F3", f"ideb_{arquivo}", cfg.f3["colunas_codigo_escola"])
        longo = T3.ideb_por_edicao(df, etapa, cfg) if df is not None else None
        if longo is None and df is not None:
            log.warning("ideb_%s sem edições no período %s", arquivo, cfg.anos)
        if longo is not None:
            partes.append(longo)
    if partes:
        return reduce(DataFrame.unionByName, partes)
    medidas = ", ".join(f"{m} double" for m in cfg.f3["medidas"].values())
    return spark.createDataFrame([], f"coEntidade int, ano int, {medidas}, etapa string")


def conferencia_matriculas(f1: DataFrame, cfg: Config) -> DataFrame:
    """Totais por nível publicados no próprio F1, para o C2 comparar com o DW."""
    itens = [F.struct(F.lit(nivel).alias("nivel"), numero(T3.col(c), cfg).alias("v"))
             for c, nivel in cfg.totais_nivel_f1.items()]
    return (f1.select("codMunicipio", "ano", F.explode(F.array(*itens)).alias("i"))
              .groupBy("codMunicipio", "ano", "i.nivel")
              .agg(F.sum("i.v").cast("long").alias("matriculas"))
              .filter(F.col("matriculas") > 0)
              .select("codMunicipio", "ano", "nivel", "matriculas"))


def conferencia_populacao(pop: DataFrame, cfg: Config) -> DataFrame:
    """Grupos de idade publicados pelo SIDRA (0 a 4, 5 a 9, 10 a 14 anos)."""
    mun, idade, _ = colunas_sidra(pop)
    faixa = F.lit(None).cast("string")
    for rotulo, f in GRUPOS_SIDRA.items():
        faixa = F.when(F.col(idade) == rotulo, f).otherwise(faixa)
    return (linhas_sidra(pop)
            .select(F.col(mun).cast("int").alias("codMunicipio"), faixa.alias("faixa"),
                    numero(F.col("V"), cfg).alias("v"))
            .filter(F.col("faixa").isNotNull())
            .groupBy("codMunicipio", "faixa").agg(F.sum("v").cast("long").alias("pessoas")))


def executar(cfg: Config, spark: SparkSession):
    def gravar(df: DataFrame, nome: str):
        df.write.mode("overwrite").parquet(str(cfg.silver / nome))
        log.info("  silver/%s", nome)

    log.info("T1–T3 silver")
    f1 = ler_f1(cfg, spark).cache()
    gravar(limpar_escola(f1, cfg), "censo_escola")
    gravar(T3.f1_por_etapa(f1, cfg), "censo_etapa")
    gravar(conferencia_matriculas(f1, cfg), "conferencia_matriculas")
    gravar(_taxas(cfg, spark), "indicador_taxas")
    gravar(_afd(cfg, spark), "indicador_afd")
    gravar(_ideb(cfg, spark), "ideb_escola")
    gravar(municipios_ibge(spark.read.parquet(str(cfg.bronze / "F4" / "municipios"))), "ibge_municipio")

    pasta_pop = cfg.bronze / "F4" / "populacao"
    if pasta_pop.exists():
        pop = spark.read.parquet(str(pasta_pop))
        idade, conf = populacao_por_idade(pop, cfg), conferencia_populacao(pop, cfg)
        if cfg.municipios:
            idade = idade.filter(F.col("codMunicipio").isin(cfg.municipios))
            conf = conf.filter(F.col("codMunicipio").isin(cfg.municipios))
    else:
        log.warning("população não está na bronze; ibge_populacao ficará vazia")
        idade = spark.createDataFrame([], "codMunicipio int, idade int, qtPessoas int")
        conf = spark.createDataFrame([], "codMunicipio int, faixa string, pessoas long")
    gravar(idade, "ibge_populacao")
    gravar(conf, "conferencia_populacao")
    f1.unpersist()
