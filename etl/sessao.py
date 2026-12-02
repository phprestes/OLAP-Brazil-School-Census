"""Sessão Spark e caminhos comuns à ingestão (ingerir.py) e à transformação
(transformar.py).

O Spark roda por padrão em modo local (todos os núcleos da máquina). Para usar
um cluster, defina SPARK_MASTER (ex.: spark://spark-master:7077); nesse caso a
pasta dados/ precisa estar num volume visto por todos os nós de trabalho.
"""
import os

from pyspark.sql import SparkSession

import config as C

# área de staging (data lake do projeto): dados brutos convertidos em Parquet
STAGING = C.STAGING

# o Java não reconhece o nome "latin-1" usado pelo pandas
ENCODING_SPARK = {"latin-1": "ISO-8859-1", "latin1": "ISO-8859-1"}.get(
    C.ENCODING_F1.lower(), C.ENCODING_F1)


def iniciar_spark(nome: str) -> SparkSession:
    s = (SparkSession.builder
         .appName(nome)
         .master(os.environ.get("SPARK_MASTER", "local[*]"))
         .config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEMORY", "4g"))
         # texto inválido convertido para número vira NULL, em vez de erro (Spark 4)
         .config("spark.sql.ansi.enabled", "false")
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.sql.shuffle.partitions", os.environ.get("SPARK_PARTICOES", "16"))
         .getOrCreate())
    s.sparkContext.setLogLevel("WARN")
    return s
