"""SQL do painel contra o banco de teste: mesmos números de 03_consultas.sql para São Carlos."""
import subprocess
from pathlib import Path

import pandas as pd
import psycopg
import pytest

from censo_dw.c04_serving.consultas import ARQUIVO, ROTULO
from censo_dw.utils import banco as psql
from painel import consultas
from painel.banco import Banco
from tests.integracao.conftest import BANCO, servidor_disponivel

pytestmark = [pytest.mark.banco,
              pytest.mark.skipif(not servidor_disponivel(), reason="PostgreSQL indisponível")]

SAO_CARLOS = 3548906


@pytest.fixture(scope="module")
def db(cfg_carregado):
    b = Banco(f"dbname={BANCO}")
    yield b
    b.fechar()


def _relatorio() -> dict[str, pd.DataFrame]:
    return {g[0]: psql.consultar(BANCO, sql) for g, sql in psql.blocos(ARQUIVO, ROTULO)}


def _igual(app: pd.DataFrame, rel: pd.DataFrame):
    pd.testing.assert_frame_equal(app.reset_index(drop=True), rel.reset_index(drop=True),
                                  check_dtype=False, check_exact=False, atol=1e-9)


@pytest.mark.filterwarnings("error::FutureWarning")
def test_mesmos_numeros_do_relatorio_para_sao_carlos(db):
    ano = max(consultas.anos(db))
    app = consultas.resultados(db, SAO_CARLOS, ano, "SP")
    rel = _relatorio()
    for nome in ["Q1a", "Q1b", "Q2", "Q3", "Q4a", "Q5", "Q6", "Q7", "Q8"]:
        assert not rel[nome].empty, nome
        _igual(app[nome], rel[nome])
    q4b = (app["Q4b"].pivot(index="dependencia", columns="ano", values="matriculas")
           .rename(columns=str).reset_index().rename_axis(columns=None))
    _igual(q4b, rel["Q4b"].dropna(axis=1, how="all"))


def test_ano_sem_dados_devolve_tabelas_vazias(db):
    r = consultas.resultados(db, SAO_CARLOS, 1990, "SP")
    assert r["Q1a"].empty and r["Q7"].empty and r["Q5"].empty


def test_filtros_listam_municipios_e_anos_carregados(db):
    m = consultas.municipios(db)
    assert {"codmunicipio", "municipio", "uf"} <= set(m.columns)
    assert SAO_CARLOS in set(m["codmunicipio"])
    assert consultas.anos(db) == [2022, 2023, 2024]


PAPEL = "painel_leitura_teste"


@pytest.fixture
def papel(cfg_carregado):
    script = Path(consultas.SQL / "carga" / "papel_leitura.sql")
    subprocess.run(["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-v", f"papel={PAPEL}", "-v", "senha=teste",
                    "-d", BANCO, "-f", str(script)], check=True)
    # roda duas vezes: a carga repete o script a cada subida
    subprocess.run(["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-v", f"papel={PAPEL}", "-v", "senha=teste",
                    "-d", BANCO, "-f", str(script)], check=True)
    yield PAPEL
    psql.consultar(BANCO, f"DROP OWNED BY {PAPEL}; DROP ROLE {PAPEL}; SELECT 1")


def test_papel_do_app_le_mas_nao_escreve(papel):
    with psycopg.connect(f"dbname={BANCO}", autocommit=True) as conn:
        conn.execute(f"SET ROLE {papel}")
        assert conn.execute("SELECT COUNT(*) FROM tempo").fetchone()[0] > 0
        for sql in ["INSERT INTO tempo SELECT * FROM tempo LIMIT 1", "DELETE FROM atendimentoEscolar",
                    "CREATE TABLE intrusa (x int)"]:
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute(sql)
