"""Gold sintética carregada no banco de teste, compartilhada pelos testes com PostgreSQL."""
import subprocess

import pytest

from censo_dw import c02_silver, c03_gold
from censo_dw.c01_bronze import ingestao
from censo_dw.c04_serving import carga
from censo_dw.config import carregar
from tests.sinteticos import gerar

BANCO = "censo_dw_teste"


def servidor_disponivel() -> bool:
    r = subprocess.run(["psql", "-X", "-d", "postgres", "-Atc", "SELECT 1"], capture_output=True)
    return r.returncode == 0


@pytest.fixture(scope="session")
def cfg_carregado(spark, tmp_path_factory):
    pasta = tmp_path_factory.mktemp("dados")
    gerar(pasta)
    cfg = carregar(dados=pasta, anos="2022-2024")
    ingestao.executar(cfg, spark)
    c02_silver.executar(cfg, spark)
    c03_gold.executar(cfg, spark)
    subprocess.run(["dropdb", "--if-exists", BANCO], check=True)
    carga.executar(cfg, BANCO, criar_tabelas=True)
    return cfg
