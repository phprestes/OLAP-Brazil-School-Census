"""T3: colunas por etapa, grupo ou edição viram linhas."""
import re
from functools import reduce

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from censo_dw.config import Config
from censo_dw.c02_silver.limpeza import numero

TAXAS = ["taxaAprovacao", "taxaReprovacao", "taxaAbandono", "taxaDistorcao"]


def col(nome: str):
    return F.col(f"`{nome}`")


def despivotar(df: DataFrame, ids: list, itens: list[dict]) -> DataFrame:
    """Cada item {campo: expressão} gera uma linha por linha de df (melt)."""
    structs = [F.struct(*[e.alias(k) for k, e in it.items()]) for it in itens]
    return df.select(*ids, F.explode(F.array(*structs)).alias("_i")).select(*ids, "_i.*")


def f1_por_etapa(f1: DataFrame, cfg: Config) -> DataFrame:
    """Uma linha por (escola, etapa, ano); matrícula zero ou nula não gera linha."""
    itens = [{"etapa": F.lit(etapa),
              "qtMatriculas": numero(col(f"QT_MAT_{s}"), cfg).cast("int"),
              "qtTurmas": numero(col(f"QT_TUR_{s}"), cfg).cast("int"),
              "qtDocentes": numero(col(f"QT_DOC_{s}"), cfg).cast("int")}
             for s, etapa in cfg.etapas_f1.items()]
    d = despivotar(f1, ["coEntidade", "ano", "codMunicipio"], itens)
    return d.filter(F.col("qtMatriculas") > 0)


def taxas_por_etapa(planilhas: list[tuple], cfg: Config, spark: SparkSession) -> DataFrame:
    """planilhas: (df, de-para coluna -> (medida, etapa), ano). Devolve uma coluna por taxa;
    a união seguida do pivot equivale à junção externa de rendimento e distorção."""
    longos = []
    for df, mapa, ano in planilhas:
        presentes = {c: v for c, v in mapa.items() if c in df.columns}
        if not presentes:
            raise ValueError(f"planilha de {ano}: nenhuma coluna conhecida; atualize config/pipeline.yaml")
        itens = [{"medida": F.lit(m), "etapa": F.lit(e), "valor": numero(col(c), cfg)}
                 for c, (m, e) in presentes.items()]
        longo = despivotar(df, ["coEntidade"], itens).filter(F.col("valor").isNotNull())
        longos.append(longo.withColumn("ano", F.lit(ano)))
    if not longos:
        return spark.createDataFrame([], "coEntidade int, etapa string, ano int, "
                                         + ", ".join(f"{t} double" for t in TAXAS))
    return (reduce(DataFrame.unionByName, longos)
            .groupBy("coEntidade", "etapa", "ano")
            .pivot("medida", TAXAS).agg(F.first("valor", ignorenulls=True)))


def afd_longo(df: DataFrame, ano: int, cfg: Config) -> DataFrame:
    """Colunas <etapa>_CAT_<grupo> -> (escola, etapa, grupo, ano, pcDocencias)."""
    padrao = re.compile(r"^(" + "|".join(sorted(cfg.etapas_afd, key=len, reverse=True))
                        + r")_CAT_([1-5])$")
    cols = [c for c in df.columns if padrao.match(c)]
    if not cols:
        raise ValueError(f"AFD de {ano}: nenhuma coluna <etapa>_CAT_<grupo>; confira o cabeçalho")
    itens = [{"etapa": F.lit(cfg.etapas_afd[padrao.match(c).group(1)]),
              "grupo": F.lit(int(padrao.match(c).group(2))),
              "pcDocencias": numero(col(c), cfg)} for c in cols]
    return (despivotar(df, ["coEntidade"], itens).withColumn("ano", F.lit(ano))
            .filter(F.col("pcDocencias").isNotNull()))


def ideb_por_edicao(df: DataFrame, etapa: str, cfg: Config) -> DataFrame:
    """Colunas VL_<medida>_<edição> -> uma linha por (escola, etapa, edição) do período."""
    medidas = cfg.f3["medidas"]
    padrao = re.compile(r"^(" + "|".join(medidas) + r")_(\d{4})$")
    cols = [c for c in df.columns if padrao.match(c) and int(padrao.match(c).group(2)) in cfg.anos]
    nomes = list(medidas.values())
    if not cols:
        return None
    itens = [{"medida": F.lit(medidas[padrao.match(c).group(1)]),
              "ano": F.lit(int(padrao.match(c).group(2))),
              "valor": numero(col(c), cfg)} for c in cols]
    return (despivotar(df, ["coEntidade"], itens)
            .groupBy("coEntidade", "ano").pivot("medida", nomes)
            .agg(F.first("valor", ignorenulls=True))
            .filter(F.coalesce(*[F.col(m) for m in nomes]).isNotNull())
            .withColumn("etapa", F.lit(etapa)))
