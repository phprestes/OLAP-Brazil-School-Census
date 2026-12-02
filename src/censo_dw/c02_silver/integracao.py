"""T2: conflitos de nome, de valores e de layout entre fontes e anos."""
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from censo_dw.config import Config
from censo_dw.log import log
from censo_dw.c02_silver.despivotagem import col
from censo_dw.c02_silver.limpeza import numero


def juntar_tabelas_f1(tabelas: dict[str, DataFrame], medidas: list[str]) -> DataFrame:
    """2025 em diante: tabela de escolas + tabelas de matrícula, turma e docente,
    juntadas por CO_ENTIDADE, reconstroem o layout da tabela única."""
    escola = tabelas["escola"]
    for nome, t in tabelas.items():
        if nome == "escola":
            continue
        cols = [c for c in medidas if c in t.columns and c not in escola.columns]
        escola = escola.join(t.select("CO_ENTIDADE", *cols), "CO_ENTIDADE", "left")
    return escola


def selecionar_colunas(df: DataFrame, usar: list[str], rotulo: str) -> DataFrame:
    faltam = [c for c in usar if c not in df.columns]
    if faltam:
        log.warning("%s: colunas ausentes (ficarão nulas): %s", rotulo, faltam)
    return df.select(*[col(c) if c in df.columns else F.lit(None).cast("string").alias(c) for c in usar])


def recortar_f1(df: DataFrame, cfg: Config, ufs: list[int], municipios: list[int]) -> DataFrame:
    """Tipa os códigos naturais e aplica o recorte territorial."""
    df = (df.withColumn("ano", numero(col("NU_ANO_CENSO"), cfg).cast("int"))
            .withColumn("coEntidade", numero(col("CO_ENTIDADE"), cfg).cast("int"))
            .withColumn("codMunicipio", numero(col("CO_MUNICIPIO"), cfg).cast("int"))
            .drop("NU_ANO_CENSO", "CO_ENTIDADE", "CO_MUNICIPIO"))
    if ufs:
        df = df.filter(F.floor(F.col("codMunicipio") / 100000).cast("int").isin(ufs))
    if municipios:
        df = df.filter(F.col("codMunicipio").isin(municipios))
    return df


def codigo_escola(df: DataFrame, colunas_codigo: list[str], cfg: Config) -> DataFrame:
    """CO_ENTIDADE (F1, F2) e ID_ESCOLA (F3) viram coEntidade; linhas sem código
    numérico (títulos e notas de rodapé das planilhas) são descartadas."""
    origem = next((c for c in colunas_codigo if c in df.columns), None)
    if origem is None:
        raise ValueError(f"coluna de código da escola não encontrada: {colunas_codigo}")
    df = df.withColumnRenamed(origem, "coEntidade")
    df = df.withColumn("coEntidade", numero(F.col("coEntidade"), cfg).cast("int"))
    return df.filter(F.col("coEntidade").isNotNull())


def ligar_ao_censo(df: DataFrame, base: DataFrame, tempo_ano: DataFrame, fonte: str) -> DataFrame:
    """Liga linhas de F2/F3 às chaves do Censo do mesmo ano. Escolas fora do recorte
    são ignoradas; escolas do recorte sem Censo no ano são descartadas com aviso."""
    total = df.count()
    conhecidas = df.join(base.select("coEntidade").distinct(), "coEntidade", "left_semi").cache()
    n_conhecidas = conhecidas.count()
    if total > n_conhecidas:
        log.info("%s: %d linhas de escolas fora do Censo carregado (recorte) ignoradas",
                 fonte, total - n_conhecidas)
    ligado = conhecidas.join(base, ["coEntidade", "ano"]).cache()
    n = ligado.count()
    if n < n_conhecidas:
        log.warning("%s: %d de %d linhas de escolas sem registro no Censo do mesmo ano, descartadas",
                    fonte, n_conhecidas - n, n_conhecidas)
    return ligado.join(tempo_ano, "ano")
