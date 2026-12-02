"""T5: tabelas de fatos com os códigos naturais trocados pelas chaves artificiais."""
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from censo_dw.config import Config
from censo_dw.log import log
from censo_dw.c02_silver.despivotagem import TAXAS
from censo_dw.c02_silver.integracao import ligar_ao_censo

CHAVES_ESCOLA = ["chaveTempo", "chaveEscola", "chaveLocalizacao"]
COLUNAS = {
    "atendimentoEscolar": CHAVES_ESCOLA + ["chaveEtapa", "chaveInfraestrutura",
                                           "qtMatriculas", "qtTurmas", "qtDocentes"] + TAXAS,
    "desempenhoEscolar": CHAVES_ESCOLA + ["chaveEtapa", "chaveInfraestrutura", "notaMatematica",
                                          "notaPortugues", "notaPadronizada",
                                          "indicadorRendimento", "ideb"],
    "formacaoDocente": CHAVES_ESCOLA + ["chaveEtapa", "chaveGrupoAdequacao", "pcDocencias"],
    "infraestruturaEscola": CHAVES_ESCOLA + ["chaveInfraestrutura", "qtSalasUtilizadas",
                                             "qtEquipDvd", "qtEquipSom", "qtEquipTv",
                                             "qtEquipMultimidia"],
    "populacao": ["chaveTempo", "chaveLocalizacao", "chaveFaixaEtaria", "qtPessoas"],
}


def chaves_escola_ano(escolas: DataFrame, loc: DataFrame, chaves_escola: DataFrame,
                      chaves_infra: DataFrame) -> DataFrame:
    """Para cada (escola, ano) do Censo: versão da escola, município e infraestrutura."""
    base = escolas.select("coEntidade", "ano", "codMunicipio")
    sem_mun = base.join(loc, "codMunicipio", "left_anti").count()
    if sem_mun:
        log.warning("%d escolas-ano com município fora da lista do IBGE, descartadas", sem_mun)
    return (base.join(loc.select("codMunicipio", "chaveLocalizacao"), "codMunicipio")
                .join(chaves_escola, ["coEntidade", "ano"])
                .join(chaves_infra, ["coEntidade", "ano"]))


def fato_atendimento(etapas: DataFrame, taxas: DataFrame, base: DataFrame,
                     tempo_ano: DataFrame, etapa: DataFrame) -> DataFrame:
    """Matrícula, turmas e docentes de F1 com as taxas de F2 do mesmo ano letivo."""
    chave = ["coEntidade", "etapa", "ano"]
    orfas = (taxas.join(base.select("coEntidade").distinct(), "coEntidade", "left_semi")
                  .join(etapas.select(*chave), chave, "left_anti").count())
    if orfas:
        log.warning("%d linhas de rendimento/distorção sem matrícula no Censo da escola, etapa "
                    "e ano, descartadas", orfas)
    d = (etapas.drop("codMunicipio")
         .join(taxas, chave, "left")
         .join(base.drop("codMunicipio"), ["coEntidade", "ano"])
         .join(tempo_ano, "ano")
         .join(etapa, "etapa"))
    return d.select(*COLUNAS["atendimentoEscolar"])


def fato_desempenho(ideb: DataFrame, base: DataFrame, tempo_ano: DataFrame,
                    etapa: DataFrame) -> DataFrame:
    d = ligar_ao_censo(ideb, base, tempo_ano, "desempenhoEscolar").join(etapa, "etapa")
    return d.select(*COLUNAS["desempenhoEscolar"])


def fato_formacao(afd: DataFrame, base: DataFrame, tempo_ano: DataFrame, etapa: DataFrame,
                  grupo: DataFrame) -> DataFrame:
    d = ligar_ao_censo(afd, base, tempo_ano, "formacaoDocente").join(etapa, "etapa").join(grupo, "grupo")
    return d.select(*COLUNAS["formacaoDocente"])


def fato_infraestrutura_escola(escolas: DataFrame, etapas: DataFrame, base: DataFrame,
                               tempo_ano: DataFrame, cfg: Config) -> DataFrame:
    """Uma linha por escola e ano, só para escolas com matrícula no ano."""
    d = (escolas.select("coEntidade", "ano", *cfg.medidas_infraestrutura.values())
                .join(etapas.select("coEntidade", "ano").distinct(), ["coEntidade", "ano"], "left_semi"))
    d = ligar_ao_censo(d, base, tempo_ano, "infraestruturaEscola")
    return d.select(*COLUNAS["infraestruturaEscola"])


def fato_populacao(pop: DataFrame, loc: DataFrame, faixa: DataFrame, chave_demografico: int) -> DataFrame:
    p = (pop.join(loc.select("codMunicipio", "chaveLocalizacao"), "codMunicipio")
            .join(faixa.select("idade", "chaveFaixaEtaria"), "idade")
            .withColumn("chaveTempo", F.lit(chave_demografico)))
    return p.select(*COLUNAS["populacao"])
