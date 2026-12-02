"""Camada bronze (E2): arquivos originais (CSV, XLSX, JSON) viram Parquet, tudo como texto e sem alterar valores."""
import re
import shutil
from pathlib import Path

import pandas as pd
from pyspark.sql import DataFrame, SparkSession

from censo_dw.config import Config
from censo_dw.log import log

INVALIDOS = re.compile(r"[ ,;{}()\n\t=]+")
FONTES = ("f1", "f2", "f3", "f4")


def atualizado(destino: Path, origens: list[Path], forcar: bool = False) -> bool:
    """True se o Parquet existe e é mais novo que todos os brutos de origem."""
    marca = destino / "_SUCCESS"
    return (not forcar and marca.exists()
            and all(marca.stat().st_mtime >= o.stat().st_mtime for o in origens))


def nomes_validos(cabecalho) -> list[str]:
    """Nomes aceitos pelo Parquet; os códigos usados pelo ETL não mudam."""
    saida, vistos = [], set()
    for i, c in enumerate(cabecalho):
        n = INVALIDOS.sub("_", str(c).strip()).strip("_") or f"coluna_{i}"
        base, k = n, 2
        while n in vistos:
            n, k = f"{base}_{k}", k + 1
        vistos.add(n)
        saida.append(n)
    return saida


def _gravar(df: DataFrame, destino: Path, rotulo: str):
    df.write.mode("overwrite").parquet(str(destino))
    log.info("  %s -> %s", rotulo, destino)


def planilha_para_parquet(arq: Path, colunas_codigo: list[str], destino: Path, spark: SparkSession):
    """O Spark não lê Excel sem pacotes extras: o pandas acha o cabeçalho técnico
    (abaixo do título e das notas do INEP) e o Spark grava a tabela como texto."""
    bruto = pd.read_excel(arq, header=None, dtype=str)
    linha = next((i for i in range(min(40, len(bruto)))
                  if set(bruto.iloc[i].fillna("").astype(str).str.strip()) & set(colunas_codigo)), None)
    if linha is None:
        raise ValueError(f"{arq.name}: cabeçalho com {colunas_codigo} não encontrado")
    df = bruto.iloc[linha + 1:].dropna(how="all")
    df.columns = nomes_validos(bruto.iloc[linha].fillna("").astype(str).str.strip())
    tmp = destino.parent / "_tmp" / f"{destino.name}.csv"   # arquivo com "_" inicial seria ignorado pelo Spark
    tmp.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(tmp, index=False)
    try:
        s = spark.read.option("header", True).option("multiLine", True).option("escape", '"').csv(str(tmp))
        _gravar(s, destino, arq.name)
    finally:
        shutil.rmtree(tmp.parent, ignore_errors=True)


def _csv_f1(spark: SparkSession, arq: Path, cfg: Config) -> DataFrame:
    return (spark.read.option("header", True).option("sep", cfg.f1["separador"])
            .option("encoding", cfg.f1["codificacao"]).csv(str(arq)))


def ingerir_f1(cfg: Config, spark: SparkSession, forcar: bool):
    """bronze F1/ano=<ano>; a partir de 2025, F1_tabelas/ano=<ano>/<tabela>."""
    for ano in cfg.anos:
        arq = cfg.arquivos / "F1" / f"escolas_{ano}.csv"
        if arq.exists():
            destino = cfg.bronze / "F1" / f"ano={ano}"
            if not atualizado(destino, [arq], forcar):
                _gravar(_csv_f1(spark, arq, cfg), destino, arq.name)
            continue
        tabelas = {t: cfg.arquivos / "F1" / f"{t}_{ano}.csv" for t in cfg.f1["tabelas"]}
        if not any(a.exists() for a in tabelas.values()):
            log.warning("F1 de %d não encontrado em %s", ano, cfg.arquivos / "F1")
            continue
        for t, a in tabelas.items():
            destino = cfg.bronze / "F1_tabelas" / f"ano={ano}" / t
            if not a.exists():
                log.warning("%s não encontrado", a.name)
            elif not atualizado(destino, [a], forcar):
                _gravar(_csv_f1(spark, a, cfg), destino, a.name)


def _planilhas(cfg: Config, spark: SparkSession, pasta: str, nomes: list[str],
               colunas_codigo: list[str], forcar: bool):
    for nome in nomes:
        achados = sorted((cfg.arquivos / pasta).glob(nome + ".xls*"))
        if not achados:
            log.warning("%s/%s.xlsx não encontrado", pasta, nome)
            continue
        destino = cfg.bronze / pasta / nome
        if not atualizado(destino, achados[:1], forcar):
            planilha_para_parquet(achados[0], colunas_codigo, destino, spark)


def ingerir_f2(cfg: Config, spark: SparkSession, forcar: bool):
    nomes = [f"{tipo}_{ano}" for ano in cfg.anos for tipo in ("rendimento", "distorcao", "afd")
             if cfg.url_f2(tipo, ano)]
    _planilhas(cfg, spark, "F2", nomes, cfg.f2["colunas_codigo_escola"], forcar)


def ingerir_f3(cfg: Config, spark: SparkSession, forcar: bool):
    nomes = [f"ideb_{e}" for e in cfg.f3["etapas"]]
    _planilhas(cfg, spark, "F3", nomes, cfg.f3["colunas_codigo_escola"], forcar)


def ingerir_f4(cfg: Config, spark: SparkSession, forcar: bool):
    mun = cfg.arquivos / "F4" / "municipios.json"
    if not mun.exists():
        log.warning("municipios.json não encontrado")
    elif not atualizado(cfg.bronze / "F4" / "municipios", [mun], forcar):
        _gravar(spark.read.option("multiLine", True).json(str(mun)),
                cfg.bronze / "F4" / "municipios", mun.name)
    arquivos = sorted((cfg.arquivos / "F4").glob("populacao_*.json"))
    if not arquivos:
        log.warning("nenhum populacao_*.json encontrado")
    elif not atualizado(cfg.bronze / "F4" / "populacao", arquivos, forcar):
        df = (spark.read.option("multiLine", True).option("primitivesAsString", True)
              .json([str(a) for a in arquivos]))
        _gravar(df, cfg.bronze / "F4" / "populacao", f"populacao_*.json ({len(arquivos)})")


def executar(cfg: Config, spark: SparkSession, fontes=FONTES, forcar: bool = False):
    passos = {"f1": ingerir_f1, "f2": ingerir_f2, "f3": ingerir_f3, "f4": ingerir_f4}
    for f in fontes:
        log.info("E2 %s", f.upper())
        passos[f](cfg, spark, forcar)
