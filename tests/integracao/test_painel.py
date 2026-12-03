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
from painel.cubo import ESTRELAS, atributos, medidas
from painel.explorador import Consulta, gerar_sql, sql_valores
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
    padroes = psql.cabecalho(ARQUIVO, ROTULO)
    return {g[0]: psql.consultar(BANCO, f"{padroes}\n{sql}") for g, sql in psql.blocos(ARQUIVO, ROTULO)}


def _igual(app: pd.DataFrame, rel: pd.DataFrame):
    pd.testing.assert_frame_equal(app.reset_index(drop=True), rel.reset_index(drop=True),
                                  check_dtype=False, check_exact=False, atol=1e-9)


@pytest.mark.filterwarnings("error::FutureWarning")
def test_mesmos_numeros_do_relatorio_para_sao_carlos(db):
    ano = max(consultas.anos(db))
    app = consultas.resultados(db, SAO_CARLOS, ano, "SP")
    rel = _relatorio()
    for nome in ["Q1a", "Q1b", "Q2", "Q3", "Q4a", "Q4b", "Q5", "Q6", "Q7", "Q8"]:
        assert not rel[nome].empty, nome
        _igual(app[nome], rel[nome])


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


def test_mesmos_numeros_do_relatorio_em_outro_recorte(db):
    padroes = "\\set cod_municipio 3550308\n\\set ano 2023\n" + psql.cabecalho(ARQUIVO, ROTULO)
    rel = {g[0]: psql.consultar(BANCO, f"{padroes}\n{sql}") for g, sql in psql.blocos(ARQUIVO, ROTULO)}
    app = consultas.resultados(db, 3550308, 2023, "SP")
    assert any(not df.empty for df in rel.values())
    for nome, df in rel.items():
        _igual(app[nome], df)


# explorador do cubo: o SQL gerado repete os números das consultas do relatório

SC = "São Carlos (SP)"


def _rodar(db, c: Consulta) -> pd.DataFrame:
    return db.consultar(*gerar_sql(c))


def _celulas(df: pd.DataFrame) -> dict:
    d = df[(df["g_linha"] == 0) & (df["g_coluna"] == 0)]
    return {(r.linha, r.coluna): r.valor for r in d.itertuples()}


def test_explorador_repete_a_q1b(db):
    ano = str(max(consultas.anos(db)))
    df = _rodar(db, Consulta(1, "qtMatriculas", "etapa.nivel", None,
                             {"localizacao.municipio": [SC], "tempo.ano": [ano]}))
    q1b = _relatorio()["Q1b"]
    esperado = {r.nivel: r.matriculas for r in q1b[q1b["etapadetalhada"].isna() & q1b["nivel"].notna()].itertuples()}
    obtido = {r.linha: r.valor for r in df[df["g_linha"] == 0].itertuples()}
    assert esperado and obtido == esperado


def test_explorador_repete_a_q4a(db):
    ano = str(max(consultas.anos(db)))
    df = _rodar(db, Consulta(1, "qtMatriculas", "etapa.etapaDetalhada", "escola.dependencia",
                             {"localizacao.municipio": [SC], "tempo.ano": [ano]}))
    celulas = _celulas(df)
    q4a = _relatorio()["Q4a"]
    assert not q4a.empty
    for r in q4a.itertuples():
        for rede in ["Municipal", "Estadual", "Federal", "Privada"]:
            esperado = getattr(r, rede.lower())
            assert celulas.get((r.etapadetalhada, rede)) == (None if pd.isna(esperado) else esperado)


def test_explorador_repete_a_q2(db):
    q2 = _relatorio()["Q2"]
    q2 = q2[q2["nivel"] == "Município"]
    assert not q2.empty
    for medida, coluna in [("taxaDistorcao", "distorcao"), ("taxaAbandono", "abandono")]:
        celulas = _celulas(_rodar(db, Consulta(1, medida, "escola.dependencia", "tempo.ano",
                                               {"localizacao.municipio": [SC],
                                                "etapa.etapaDetalhada": ["Anos finais"]})))
        for r in q2.itertuples():
            esperado, obtido = getattr(r, coluna), celulas.get((r.dependencia, str(int(r.ano))))
            if pd.isna(esperado):
                assert obtido is None or pd.isna(obtido)
            else:
                assert round(obtido, 2) == pytest.approx(esperado)


def test_explorador_repete_a_q3(db):
    celulas = _celulas(_rodar(db, Consulta(1, "qtDocentes", "escola.dependencia", "tempo.ano",
                                           {"localizacao.municipio": [SC],
                                            "etapa.etapaDetalhada": ["Anos finais"]})))
    q3 = _relatorio()["Q3"]
    q3 = q3[q3["etapadetalhada"] == "Anos finais"]
    assert not q3.empty
    for r in q3.itertuples():
        assert celulas[(r.dependencia, str(int(r.ano)))] == r.vinculos_docentes


def _consulta_simples(estrela: int) -> Consulta:
    m = medidas(estrela)[0]
    eixos = list(m.fixar) or [atributos(estrela)[0].id]
    linhas = eixos[0]
    colunas = eixos[1] if len(eixos) > 1 else None
    return Consulta(estrela, m.id, linhas, colunas, {})


def test_explorador_roda_uma_consulta_por_estrela(papel):
    with psycopg.connect(f"dbname={BANCO}", autocommit=True) as conn:
        conn.execute(f"SET ROLE {papel}")
        for e in ESTRELAS:
            sql, params = gerar_sql(_consulta_simples(e))
            linhas = conn.execute(sql, params).fetchall()
            assert linhas, e
            assert conn.execute(sql_valores(e, "tempo.ano")).fetchall(), e
