import pytest

from painel.explorador import Consulta, ForaDoCatalogo, Recusada, fixos, gerar_sql, sql_valores


def _c(estrela=1, medida="qtMatriculas", linhas="etapa.nivel", colunas="escola.dependencia", filtros=None):
    return Consulta(estrela, medida, linhas, colunas, filtros if filtros is not None else {"tempo.ano": ["2024"]})


def test_sql_usa_cube_e_parametros():
    sql, params = gerar_sql(_c())
    assert "GROUP BY CUBE" in sql
    assert "%(f0)s" in sql
    assert params == {"f0": ["2024"]}
    assert "2024" not in sql


def test_junta_so_as_dimensoes_usadas():
    sql, _ = gerar_sql(_c())
    assert "JOIN infraestrutura" not in sql and "JOIN localizacao" not in sql
    assert "JOIN etapa" in sql and "JOIN escola" in sql and "JOIN tempo" in sql


def test_sem_colunas_agrupa_so_as_linhas():
    sql, _ = gerar_sql(_c(colunas=None))
    assert "GROUP BY CUBE (etapa.nivel)" in sql


def test_soma_das_aditivas():
    sql, _ = gerar_sql(_c())
    assert "SUM(f.qtMatriculas)" in sql


def test_taxa_e_media_ponderada_pelas_matriculas():
    sql, _ = gerar_sql(_c(medida="taxaAbandono"))
    assert "f.taxaAbandono * f.qtMatriculas" in sql
    assert "NULLIF(" in sql


def test_ideb_pondera_pelas_matriculas_do_atendimento():
    sql, _ = gerar_sql(_c(estrela=2, medida="ideb", linhas="escola.dependencia", colunas=None))
    assert "JOIN atendimentoEscolar p" in sql
    assert "p.qtMatriculas" in sql


def test_docentes_entre_etapas_sao_recusados():
    c = _c(medida="qtDocentes", linhas="escola.dependencia", colunas=None)
    with pytest.raises(Recusada, match="etapa"):
        gerar_sql(c)
    gerar_sql(_c(medida="qtDocentes", linhas="escola.dependencia", colunas=None,
                 filtros={"tempo.ano": ["2024"], "etapa.etapaDetalhada": ["Anos finais"]}))


def test_estoque_entre_anos_e_recusado():
    with pytest.raises(Recusada, match="anos"):
        gerar_sql(_c(estrela=5, medida="qtSalasUtilizadas", linhas="escola.dependencia", colunas=None, filtros={}))
    gerar_sql(_c(estrela=5, medida="qtSalasUtilizadas", linhas="escola.dependencia", colunas="tempo.ano",
                 filtros={}))


def test_formacao_entre_grupos_e_recusada():
    with pytest.raises(Recusada, match="grupo"):
        gerar_sql(_c(estrela=3, medida="pcDocencias", linhas="escola.dependencia", colunas=None))


def test_dois_valores_nao_fixam():
    c = Consulta(1, "qtDocentes", "escola.dependencia", None, {"tempo.ano": ["2023", "2024"]})
    assert "tempo.ano" not in fixos(c)
    assert "escola.dependencia" in fixos(c)


@pytest.mark.parametrize("c", [
    _c(linhas="faixaEtaria.idade"),
    _c(medida="ideb"),
    _c(linhas="localizacao.uf; DROP TABLE tempo"),
    _c(estrela=9),
    _c(linhas="escola.dependencia", colunas="escola.dependencia"),
    _c(filtros={"tempo.ano": []}),
    _c(filtros={"faixaEtaria.idade": ["5"]}),
])
def test_fora_do_catalogo(c):
    with pytest.raises(ForaDoCatalogo):
        gerar_sql(c)


def test_ida_e_volta_pelo_store():
    c = _c(filtros={"tempo.ano": ["2024"], "escola.zona": ["Rural", "Urbana"]})
    assert Consulta.de_dict(c.como_dict()) == c


def test_valores_de_um_atributo_da_estrela():
    sql = sql_valores(1, "localizacao.uf")
    assert "FROM atendimentoEscolar f" in sql and "JOIN localizacao" in sql and "GROUP BY" in sql
    with pytest.raises(ForaDoCatalogo):
        sql_valores(4, "escola.zona")
