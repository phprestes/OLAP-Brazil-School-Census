"""T1: limpeza de valores, nomes e rótulos das fontes."""
from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

from censo_dw.config import Config


def numero(c: Column, cfg: Config) -> Column:
    """Texto da fonte -> double; marcas de ausência e códigos como 88888 viram nulo."""
    s = F.trim(c.cast("string"))
    s = F.when(s.isin(*cfg.nulos), None).otherwise(F.regexp_replace(s, ",", "."))
    v = s.cast("double")
    return F.when(v.isin(*cfg.codigos_nulos), None).otherwise(v)


def mapear(c: Column, mapa: dict) -> Column:
    expr = F.lit(None).cast("string")
    for k, v in mapa.items():
        expr = F.when(c == k, F.lit(v)).otherwise(expr)
    return expr


def normalizar_nome(c: Column) -> Column:
    return F.upper(F.trim(F.regexp_replace(F.coalesce(c.cast("string"), F.lit("")), r"\s+", " ")))


def idade_sidra(c: Column) -> Column:
    """'Menos de 1 ano' -> 0, '12 anos' -> 12; total, grupos e meses -> nulo."""
    t = F.lower(F.trim(c))
    n = F.regexp_extract(t, r"^(\d+)\s+anos?$", 1)
    return F.when(t == "menos de 1 ano", 0).when(n != "", n.cast("int"))


def _bool(c: Column, cfg: Config) -> Column:
    v = numero(c, cfg)
    return F.when(v == 1, True).when(v == 0, False)


def limpar_escola(f1: DataFrame, cfg: Config) -> DataFrame:
    """Cadastro, indicadores IN_* (nulo = não informado) e salas e equipamentos,
    uma linha por (escola, ano). Códigos de F1 viram rótulos."""
    dependencia = mapear(numero(F.col("TP_DEPENDENCIA"), cfg), cfg.dependencia)
    return f1.select(
        "coEntidade", "ano", "codMunicipio",
        normalizar_nome(F.col("NO_ENTIDADE")).alias("nomeEscola"),
        mapear(numero(F.col("TP_LOCALIZACAO"), cfg), cfg.zona).alias("zona"),
        dependencia.alias("dependencia"),
        F.when(dependencia.isNull(), None).when(dependencia == "Privada", "Privada")
         .otherwise("Pública").alias("esfera"),
        *[_bool(F.col(c), cfg).alias(a) for c, a in cfg.infraestrutura.items()],
        *[numero(F.col(c), cfg).cast("int").alias(m) for c, m in cfg.medidas_infraestrutura.items()],
    ).dropDuplicates(["coEntidade", "ano"])


def municipios_ibge(m: DataFrame) -> DataFrame:
    """API de Localidades; sem microrregião, a UF vem da região imediata."""
    def uf(campo):
        return F.coalesce(F.col(f"microrregiao.mesorregiao.UF.{campo}"),
                          F.col(f"`regiao-imediata`.`regiao-intermediaria`.UF.{campo}"))
    return m.select(F.col("id").cast("int").alias("codMunicipio"), F.col("nome").alias("municipio"),
                    uf("sigla").alias("uf"), uf("regiao.nome").alias("regiao"))


def colunas_sidra(pop: DataFrame) -> tuple[str, str, str | None]:
    """Cada lote do SIDRA começa com uma linha de rótulos (V = 'Valor')."""
    rotulos = pop.filter(F.col("V") == "Valor").first().asDict()
    mun = next(k for k, v in rotulos.items() if v == "Município (Código)")
    idade = next(k for k, v in rotulos.items() if v == "Idade")
    sexo = next((k for k, v in rotulos.items() if v == "Sexo"), None)
    return mun, idade, sexo


def linhas_sidra(pop: DataFrame) -> DataFrame:
    _, _, sexo = colunas_sidra(pop)
    p = pop.filter(F.col("V") != "Valor")
    return p.filter(F.col(sexo) == "Total") if sexo else p


def populacao_por_idade(pop: DataFrame, cfg: Config) -> DataFrame:
    mun, idade, _ = colunas_sidra(pop)
    return (linhas_sidra(pop)
            .select(F.col(mun).cast("int").alias("codMunicipio"), idade_sidra(F.col(idade)).alias("idade"),
                    numero(F.col("V"), cfg).alias("qtPessoas"))
            .filter(F.col("idade").isNotNull() & (F.col("idade") <= cfg.idade_maxima))
            .groupBy("codMunicipio", "idade").agg(F.sum("qtPessoas").cast("int").alias("qtPessoas")))
