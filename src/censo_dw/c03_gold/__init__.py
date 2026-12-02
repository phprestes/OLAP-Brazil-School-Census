"""Camada gold (T4–T5): lê a silver e grava dimensões e fatos com chaves artificiais
em 03_gold/parquet, mais um CSV por tabela em 03_gold/csv para o \\copy."""
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from censo_dw.config import Config
from censo_dw.c03_gold import dimensoes as T4
from censo_dw.c03_gold import fatos as T5
from censo_dw.c03_gold.saida import salvar_csv
from censo_dw.log import log


def executar(cfg: Config, spark: SparkSession):
    def ler(nome: str) -> DataFrame:
        return spark.read.parquet(str(cfg.silver / nome))

    def gravar(df: DataFrame, nome: str):
        df.write.mode("overwrite").parquet(str(cfg.gold / nome))
        n = salvar_csv(spark.read.parquet(str(cfg.gold / nome)), cfg.gold_csv, nome)
        log.info("  gold/%s: %d linhas", nome, n)

    log.info("T4 dimensões")
    tempo, tempo_ano, chave_demografico = T4.dim_tempo(cfg, spark)
    etapa, faixa, grupo = (T4.dim_etapa(cfg, spark), T4.dim_faixa_etaria(cfg, spark),
                           T4.dim_grupo_adequacao(cfg, spark))
    escolas = ler("censo_escola").cache()
    loc = T4.dim_localizacao(ler("ibge_municipio")).cache()
    dim_infra, chaves_infra = T4.dim_infraestrutura(escolas, cfg)
    dim_escola, chaves_escola = T4.dim_escola(escolas)
    for df, nome in ((tempo, "tempo"), (etapa, "etapa"), (faixa, "faixaEtaria"),
                     (grupo, "grupoAdequacao"), (loc, "localizacao"),
                     (dim_infra, "infraestrutura"), (dim_escola, "escola")):
        gravar(df, nome)

    log.info("T5 fatos")
    etapa_k = etapa.select(F.col("etapaDetalhada").alias("etapa"), "chaveEtapa")
    grupo_k = grupo.select("grupo", "chaveGrupoAdequacao")
    base = T5.chaves_escola_ano(escolas, loc, chaves_escola, chaves_infra).cache()
    etapas = ler("censo_etapa").cache()
    gravar(T5.fato_atendimento(etapas, ler("indicador_taxas"), base, tempo_ano, etapa_k),
           "atendimentoEscolar")
    gravar(T5.fato_desempenho(ler("ideb_escola"), base, tempo_ano, etapa_k), "desempenhoEscolar")
    gravar(T5.fato_formacao(ler("indicador_afd"), base, tempo_ano, etapa_k, grupo_k), "formacaoDocente")
    gravar(T5.fato_infraestrutura_escola(escolas, etapas, base, tempo_ano, cfg), "infraestruturaEscola")
    gravar(T5.fato_populacao(ler("ibge_populacao"), loc, faixa, chave_demografico), "populacao")

    # totais das fontes, carregados à parte (esquema conferencia) para o C2
    gravar(ler("conferencia_matriculas"), "conferenciaMatriculas")
    gravar(ler("conferencia_populacao"), "conferenciaPopulacao")
