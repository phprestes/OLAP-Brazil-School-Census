import pytest

from painel.cubo import atributos
from painel.explorador import (Consulta, ForaDoCatalogo, Recusada, aplicar, descrever, fixos, gerar_sql, inicial,
                               operacao, sql_valores)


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


def test_inicial():
    assert inicial(2024) == Consulta(1, "qtMatriculas", "etapa.nivel", "escola.dependencia", {"tempo.ano": ["2024"]})


def test_trocar_estrela_limpa_o_que_ela_nao_tem():
    c = Consulta(4, "qtPessoas", "faixaEtaria.idade", None, {"faixaEtaria.faixaEscolar": ["0-3"], "tempo.ano": ["2022"]})
    d = aplicar(c, "estrela", 1)
    assert d.medida == "qtMatriculas"
    assert d.linhas in [a.id for a in atributos(1)]
    assert d.filtros == {"tempo.ano": ["2022"]}
    assert operacao(c, d) == "troca de estrela"
    assert c.estrela == 4


def test_trocar_estrela_mantem_eixos_validos():
    c = inicial(2024)
    d = aplicar(c, "estrela", 2)
    assert (d.medida, d.linhas, d.colunas) == ("ideb", "etapa.nivel", "escola.dependencia")


def test_drill_down_desce_e_fatia():
    c = Consulta(1, "qtMatriculas", "localizacao.uf", None, {})
    d = aplicar(c, "descer", "SP")
    assert d.linhas == "localizacao.municipio"
    assert d.filtros["localizacao.uf"] == ["SP"]
    assert operacao(c, d) == "drill-down"


def test_roll_up_sobe_e_solta_o_filtro():
    d = Consulta(1, "qtMatriculas", "localizacao.municipio", None, {"localizacao.uf": ["SP"], "tempo.ano": ["2024"]})
    e = aplicar(d, "subir")
    assert e.linhas == "localizacao.uf"
    assert e.filtros == {"tempo.ano": ["2024"]}
    assert operacao(d, e) == "roll-up"


def test_sem_nivel_abaixo_ou_acima_nao_muda():
    c = Consulta(1, "qtMatriculas", "escola.zona", None, {})
    assert aplicar(c, "descer", "Rural") == c
    assert aplicar(c, "subir") == c


def test_descer_para_o_eixo_das_colunas_nao_repete_o_atributo():
    c = Consulta(1, "qtMatriculas", "etapa.nivel", "etapa.etapaDetalhada", {})
    assert aplicar(c, "descer", "Ensino fundamental") == c


def test_girar_troca_linhas_e_colunas():
    c = inicial(2024)
    d = aplicar(c, "girar")
    assert (d.linhas, d.colunas) == ("escola.dependencia", "etapa.nivel")
    assert operacao(c, d) == "pivot"
    sem = Consulta(1, "qtMatriculas", "etapa.nivel", None, {})
    assert aplicar(sem, "girar") == sem


def test_slice_e_dice():
    c = inicial(2024)
    assert operacao(c, aplicar(c, "filtro", ("escola.zona", ["Rural"]))) == "slice"
    assert operacao(c, aplicar(c, "filtro", ("escola.zona", ["Rural", "Urbana"]))) == "dice"


def test_filtro_vazio_e_remover_tiram_o_filtro():
    c = aplicar(inicial(2024), "filtro", ("escola.zona", ["Rural"]))
    assert "escola.zona" not in aplicar(c, "filtro", ("escola.zona", [])).filtros
    assert "escola.zona" not in aplicar(c, "remover", "escola.zona").filtros
    assert operacao(c, aplicar(c, "remover", "escola.zona")) == "filtro removido"


def test_linhas_iguais_as_colunas_tiram_as_colunas():
    c = inicial(2024)
    d = aplicar(c, "linhas", "escola.dependencia")
    assert (d.linhas, d.colunas) == ("escola.dependencia", None)
    assert aplicar(c, "colunas", "etapa.nivel") == c
    assert operacao(c, d) == "troca de eixo"


def test_troca_de_medida():
    c = inicial(2024)
    assert operacao(c, aplicar(c, "medida", "taxaAbandono")) == "troca de medida"
    assert operacao(c, c) == ""


def test_descricao_em_palavras():
    assert descrever(inicial(2024)) == "Matrículas (soma) de atendimentoEscolar por Nível × Rede, onde Ano = 2024"
    c = Consulta(1, "taxaAbandono", "escola.zona", None, {"escola.dependencia": ["Estadual", "Municipal"]})
    assert descrever(c) == ("Taxa de abandono (%) (média ponderada) de atendimentoEscolar por Zona, "
                            "onde Rede em Estadual, Municipal")
