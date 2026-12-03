"""Fluxo completo com PostgreSQL: sintéticos -> bronze -> silver -> gold -> C1 -> C2 -> consultas."""
import subprocess

import pytest

from censo_dw.utils import banco
from censo_dw.c05_qualidade import validacao
from censo_dw.c04_serving import carga, consultas
from tests.integracao.conftest import BANCO, servidor_disponivel

pytestmark = [pytest.mark.banco,
              pytest.mark.skipif(not servidor_disponivel(), reason="PostgreSQL indisponível")]


def test_carga_respeita_as_restricoes_e_conta_linhas(cfg_carregado):
    n = banco.consultar(BANCO, "SELECT COUNT(*) AS n FROM atendimentoEscolar")["n"][0]
    linhas_csv = sum(1 for _ in open(cfg_carregado.gold_csv / "atendimentoEscolar.csv")) - 1
    assert n == linhas_csv > 0


def test_validacao_sem_problemas(cfg_carregado):
    problemas = validacao.executar(BANCO)
    assert problemas == {}


def test_validacao_acusa_diferenca_de_matriculas(cfg_carregado):
    banco.consultar(BANCO, "UPDATE conferencia.matriculas SET matriculas = matriculas + 1 "
                           "WHERE ctid = (SELECT MIN(ctid) FROM conferencia.matriculas) RETURNING 1")
    try:
        assert "matriculas_diferem_dos_totais_de_F1" in validacao.executar(BANCO)
    finally:
        banco.consultar(BANCO, "UPDATE conferencia.matriculas SET matriculas = matriculas - 1 "
                               "WHERE ctid = (SELECT MIN(ctid) FROM conferencia.matriculas) RETURNING 1")


def test_consultas_geram_tabelas_e_graficos(cfg_carregado, tmp_path):
    resultados = consultas.executar(BANCO, tmp_path / "res", tmp_path / "fig")
    assert set(resultados) == {"Q1a", "Q1b", "Q2", "Q3", "Q4a", "Q4b", "Q5", "Q6", "Q7", "Q8"}
    assert all(not df.empty for df in resultados.values())
    assert len(list((tmp_path / "res").glob("Q*.csv"))) == 10
    esperadas = {"Q1a", "Q1b", "Q2", "Q3", "Q4a", "Q4b", "Q6", "Q7", "Q8"}
    # Os dados sintéticos têm menos de 10 escolas por perfil, e a Q8 omite esses perfis.
    if consultas.perfis_validos(resultados["Q8"]).empty:
        esperadas.discard("Q8")
    assert {p.stem for p in (tmp_path / "fig").glob("*.png")} >= esperadas


def test_carga_cria_tabelas_em_banco_novo(cfg_carregado):
    subprocess.run(["dropdb", "--if-exists", BANCO], check=True)
    carga.executar(cfg_carregado, BANCO)
    assert banco.consultar(BANCO, "SELECT COUNT(*) AS n FROM tempo")["n"][0] > 0


def test_carga_cria_as_tabelas_num_banco_novo(cfg_carregado):
    novo = "censo_dw_teste_novo"
    subprocess.run(["dropdb", "--if-exists", novo], check=True)
    try:
        carga.executar(cfg_carregado, novo)
        assert banco.consultar(novo, "SELECT COUNT(*) AS n FROM tempo")["n"][0] > 0
    finally:
        subprocess.run(["dropdb", "--if-exists", novo], check=True)
