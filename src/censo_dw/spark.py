"""Sessão Spark: local por padrão; SPARK_MASTER aponta para um cluster sem mudar o código."""
import os

from pyspark.sql import SparkSession

from censo_dw.config import Config


def iniciar(cfg: Config, nome: str) -> SparkSession:
    s = cfg.bruto["spark"]
    sessao = (SparkSession.builder.appName(nome)
              .master(os.environ.get("SPARK_MASTER", s["master"]))
              .config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEMORY", s["memoria_driver"]))
              # texto inválido convertido para número vira nulo, em vez de erro (Spark 4)
              .config("spark.sql.ansi.enabled", "false")
              .config("spark.sql.session.timeZone", "UTC")
              .config("spark.sql.shuffle.partitions", str(s["particoes"]))
              .getOrCreate())
    sessao.sparkContext.setLogLevel("WARN")
    return sessao
