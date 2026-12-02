"""T4: dimensões. Chaves artificiais numeradas numa ordem fixa, iguais a cada execução."""
from datetime import date, timedelta

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from censo_dw.config import Config


def chave_artificial(df: DataFrame, nome: str, ordem: list) -> DataFrame:
    return df.withColumn(nome, F.row_number().over(Window.orderBy(*ordem)))


def dim_tempo(cfg: Config, spark: SparkSession):
    """Calendário diário; devolve a dimensão, (ano -> chave da data do Censo) e a
    chave da data do Censo Demográfico."""
    demografico = cfg.data_censo_demografico
    inicio = date(min(cfg.anos + [demografico.year]), 1, 1)
    fim = date(max(cfg.anos + [demografico.year]), 12, 31)
    linhas, d = [], inicio
    while d <= fim:
        linhas.append((len(linhas) + 1, d, d.day, d.month, (d.month - 1) // 3 + 1,
                       (d.month - 1) // 6 + 1, d.year, cfg.fase(d.year)))
        d += timedelta(days=1)
    tempo = spark.createDataFrame(linhas, "chaveTempo int, data date, dia int, mes int, "
                                          "trimestre int, semestre int, ano int, fase string")
    por_data = {l[1]: l[0] for l in linhas}
    tempo_ano = spark.createDataFrame(
        [(a, por_data[cfg.data_referencia_censo(a)]) for a in cfg.anos], "ano int, chaveTempo int")
    return tempo, tempo_ano, por_data[demografico]


def dim_etapa(cfg: Config, spark: SparkSession) -> DataFrame:
    return spark.createDataFrame([(i + 1, *e) for i, e in enumerate(cfg.etapas)],
                                 "chaveEtapa int, etapaDetalhada string, nivel string, "
                                 "faixaEtariaReferencia string")


def dim_faixa_etaria(cfg: Config, spark: SparkSession) -> DataFrame:
    etapa_da_faixa = {faixa: etapa for etapa, _, faixa in cfg.etapas if faixa}
    linhas = [(i + 1, i, cfg.faixa_escolar(i), etapa_da_faixa.get(cfg.faixa_escolar(i)))
              for i in range(cfg.idade_maxima + 1)]
    return spark.createDataFrame(linhas, "chaveFaixaEtaria int, idade int, faixaEscolar string, "
                                         "etapaReferencia string")


def dim_grupo_adequacao(cfg: Config, spark: SparkSession) -> DataFrame:
    return spark.createDataFrame([(i + 1, g, d) for i, (g, d) in enumerate(cfg.grupos_adequacao.items())],
                                 "chaveGrupoAdequacao int, grupo int, descricao string")


def dim_localizacao(municipios: DataFrame) -> DataFrame:
    loc = chave_artificial(municipios.withColumn("pais", F.lit("Brasil")), "chaveLocalizacao",
                           ["codMunicipio"])
    return loc.select("chaveLocalizacao", "codMunicipio", "municipio", "uf", "regiao", "pais")


def dim_infraestrutura(escolas: DataFrame, cfg: Config):
    """Bugiganga: uma linha por combinação dos indicadores (nulo = não informado).
    Devolve a dimensão e a chave de cada (escola, ano)."""
    flags = list(cfg.infraestrutura.values())
    marca = [F.when(F.col(f), "S").when(~F.col(f), "N").otherwise("?") for f in flags]
    ind = escolas.select("coEntidade", "ano", *flags).withColumn("_combo", F.concat(*marca))
    combos = chave_artificial(ind.select("_combo", *flags).dropDuplicates(["_combo"]),
                              "chaveInfraestrutura", ["_combo"])
    dim = combos.select("chaveInfraestrutura", *flags)
    chaves = ind.join(combos.select("_combo", "chaveInfraestrutura"), "_combo") \
                .select("coEntidade", "ano", "chaveInfraestrutura")
    return dim, chaves


def dim_escola(escolas: DataFrame):
    """SCD tipo 2: nova versão quando nome, zona ou dependência mudam.
    Devolve a dimensão e a versão vigente em cada (escola, ano)."""
    attrs = ["nomeEscola", "zona", "dependencia", "esfera"]
    e = escolas.select("coEntidade", "ano", *attrs)
    w = Window.partitionBy("coEntidade").orderBy("ano")
    e = e.withColumn("_assin", F.concat_ws("|", *[F.coalesce(F.col(a), F.lit("")) for a in attrs]))
    anterior = F.lag("_assin").over(w)
    e = e.withColumn("_mudou", (anterior.isNull() | (anterior != F.col("_assin"))).cast("int"))
    e = e.withColumn("_versao", F.sum("_mudou").over(w.rowsBetween(Window.unboundedPreceding, 0)))
    versoes = chave_artificial(e.filter(F.col("_mudou") == 1), "chaveEscola", ["coEntidade", "ano"])
    dim = versoes.select("chaveEscola", "coEntidade", *attrs)
    chaves = e.join(versoes.select("coEntidade", "_versao", "chaveEscola"), ["coEntidade", "_versao"]) \
              .select("coEntidade", "ano", "chaveEscola")
    return dim, chaves
