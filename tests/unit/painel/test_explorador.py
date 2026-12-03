import pandas as pd
import psycopg
import pytest
from dash import html

from painel.cubo import atributos
from painel.estilo import CORES_REDE
from painel.explorador import (Consulta, ForaDoCatalogo, Recusada, aplicar, descrever, fixos, gerar_sql, grafico,
                               inicial, operacao, pivotar, saida, sql_valores)
from tests.unit.painel.test_figuras import _componentes, _textos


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


N = float("nan")


def _df(linhas):
    """linhas: (linha, coluna, g_linha, g_coluna, valor, o_linha, o_coluna)"""
    return pd.DataFrame(linhas, columns=["linha", "coluna", "g_linha", "g_coluna", "valor", "o_linha", "o_coluna"])


NIVEL_REDE = _df([
    ("Educação infantil", "Estadual", 0, 0, 10.0, 1, 1), ("Educação infantil", "Municipal", 0, 0, 90.0, 1, 2),
    ("Ensino fundamental", "Estadual", 0, 0, 200.0, 3, 1), ("Ensino fundamental", "Municipal", 0, 0, 100.0, 3, 2),
    ("Educação infantil", N, 0, 1, 100.0, 1, N), ("Ensino fundamental", N, 0, 1, 300.0, 3, N),
    (N, "Estadual", 1, 0, 210.0, 1, 1), (N, "Municipal", 1, 0, 190.0, 1, 2), (N, N, 1, 1, 400.0, 1, N),
])


def test_pivo_monta_celulas_e_totais():
    p = pivotar(NIVEL_REDE, inicial(2024))
    assert p.linhas == ["Educação infantil", "Ensino fundamental", "Total"]
    assert p.colunas == ["Estadual", "Municipal", "Total"]
    assert p.valores == [[10.0, 90.0, 100.0], [200.0, 100.0, 300.0], [210.0, 190.0, 400.0]]
    assert (p.omitidas_linhas, p.omitidas_colunas) == (0, 0)


def test_pivo_sem_colunas():
    df = _df([("Rural", N, 0, 1, 5.0, N, N), ("Urbana", N, 0, 1, 7.0, N, N), (N, N, 1, 1, 12.0, N, N)])
    p = pivotar(df, Consulta(1, "qtMatriculas", "escola.zona", None, {}))
    assert p.linhas == ["Rural", "Urbana", "Total"] and p.colunas == ["Total"]
    assert p.valores == [[5.0], [7.0], [12.0]]


def test_nulo_de_dimensao_nao_vira_total():
    df = _df([("Urbana", N, 0, 1, 7.0, N, N), (N, N, 0, 1, 2.0, N, N), ("Rural", N, 0, 1, 5.0, N, N),
              (N, N, 1, 1, 14.0, N, N)])
    p = pivotar(df, Consulta(1, "qtMatriculas", "escola.zona", None, {}))
    assert p.linhas == ["Rural", "Urbana", "Não informado", "Total"]
    assert p.valores == [[5.0], [7.0], [2.0], [14.0]]


def test_total_proibido_fica_vazio():
    df = _df([("Anos finais", "2023", 0, 0, 5.0, 4, 2023), ("Ensino médio", "2023", 0, 0, 6.0, 5, 2023),
              ("Anos finais", N, 0, 1, 5.0, 4, N), ("Ensino médio", N, 0, 1, 6.0, 5, N),
              (N, "2023", 1, 0, 11.0, 4, 2023), (N, N, 1, 1, 11.0, 4, N)])
    p = pivotar(df, Consulta(1, "qtDocentes", "etapa.etapaDetalhada", "tempo.ano", {}))
    assert p.valores[-1] == [None, None]
    # o total da linha somaria anos, que qtDocentes também exige fixos
    assert p.valores[0] == [5.0, None]


def test_ordem_natural_da_etapa():
    df = _df([("C", N, 0, 1, 1.0, 3, N), ("A", N, 0, 1, 1.0, 1, N), ("B", N, 0, 1, 1.0, 2, N), (N, N, 1, 1, 3.0, 1, N)])
    p = pivotar(df, Consulta(1, "qtMatriculas", "etapa.etapaDetalhada", None, {}))
    assert p.linhas == ["A", "B", "C", "Total"]


def test_limite_de_colunas():
    redes = [f"R{i:02d}" for i in range(15)]
    df = _df([("X", r, 0, 0, float(i), N, N) for i, r in enumerate(redes)]
             + [(N, r, 1, 0, float(i), N, N) for i, r in enumerate(redes)]
             + [("X", N, 0, 1, 105.0, N, N), (N, N, 1, 1, 105.0, N, N)])
    p = pivotar(df, Consulta(1, "qtMatriculas", "etapa.nivel", "escola.zona", {}))
    assert len(p.colunas) == 13 and p.colunas[-1] == "Total"
    assert p.omitidas_colunas == 3
    assert "R00" not in p.colunas and "R14" in p.colunas
    assert p.valores[0][-1] == 105.0


def test_vazio_vira_pivo_vazio():
    p = pivotar(_df([]), inicial(2024))
    assert p.linhas == [] and p.valores == []


class BancoFixo:
    def __init__(self, df=None, erro=None):
        self.df, self.erro, self.chamadas = df, erro, 0

    def consultar(self, sql, params=None):
        self.chamadas += 1
        if self.erro:
            raise self.erro
        return self.df.copy()


def test_saida_mostra_descricao_grafico_tabela_e_sql():
    db = BancoFixo(NIVEL_REDE)
    comps = html.Div(saida(db, inicial(2024)))
    texto = _textos(comps)
    assert "Matrículas (soma)" in texto and "GROUP BY CUBE" in texto
    assert any(getattr(x, "id", None) == {"tipo": "exp-grafico", "i": 0} for x in _componentes(comps))
    assert "400" in texto


def test_saida_oferece_drill_nas_linhas_com_nivel_abaixo():
    comps = html.Div(saida(BancoFixo(NIVEL_REDE), inicial(2024)))
    ids = [getattr(x, "id", None) for x in _componentes(comps)]
    assert {"tipo": "exp-descer", "valor": "Ensino fundamental"} in ids
    assert {"tipo": "exp-descer", "valor": "Total"} not in ids


def test_saida_sem_dados():
    texto = _textos(html.Div(saida(BancoFixo(_df([])), inicial(2024))))
    assert "Sem dados para esta combinação." in texto


def test_saida_recusada_nao_consulta_o_banco():
    db = BancoFixo(NIVEL_REDE)
    texto = _textos(html.Div(saida(db, Consulta(1, "qtDocentes", "escola.dependencia", None, {}))))
    assert "Não dá para agregar vínculos docentes entre etapas" in texto
    assert db.chamadas == 0


def test_saida_com_estado_adulterado():
    db = BancoFixo(NIVEL_REDE)
    texto = _textos(html.Div(saida(db, Consulta(1, "qtMatriculas", "x; DROP", None, {}))))
    assert "Consulta inválida." in texto
    assert db.chamadas == 0


def test_saida_com_banco_fora():
    texto = _textos(html.Div(saida(BancoFixo(erro=psycopg.OperationalError("fora")), inicial(2024))))
    assert "Não foi possível consultar o banco" in texto


def test_saida_avisa_soma_entre_anos():
    texto = _textos(html.Div(saida(BancoFixo(NIVEL_REDE), Consulta(1, "qtMatriculas", "etapa.nivel", None, {}))))
    assert "registros de vários Censos" in texto
    assert "registros de vários Censos" not in _textos(html.Div(saida(BancoFixo(NIVEL_REDE), inicial(2024))))


def test_grafico_usa_cor_da_rede():
    fig = grafico(pivotar(NIVEL_REDE, inicial(2024)), inicial(2024))
    cores = {t.name: t.marker.color for t in fig.data}
    assert cores["Municipal"] == CORES_REDE["Municipal"]
    assert "Total" not in cores


def test_grafico_de_linhas_quando_as_linhas_sao_anos():
    df = _df([("2023", N, 0, 1, 5.0, 2023, N), ("2024", N, 0, 1, 7.0, 2024, N), (N, N, 1, 1, 12.0, 2023, N)])
    c = Consulta(1, "qtMatriculas", "tempo.ano", None, {})
    fig = grafico(pivotar(df, c), c)
    assert fig.data[0].type == "scatter" and list(fig.data[0].x) == [2023, 2024]


def test_aviso_de_omitidas_so_cita_o_que_foi_omitido():
    df = _df([(f"M{i:03d}", N, 0, 1, float(i), N, N) for i in range(205)] + [(N, N, 1, 1, 1.0, N, N)])
    texto = _textos(html.Div(saida(BancoFixo(df), Consulta(1, "qtMatriculas", "localizacao.municipio", None,
                                                          {"tempo.ano": ["2024"]}))))
    assert "5 linhas omitidas (as de menor total); os totais incluem todas." in texto
    assert "colunas omitidas" not in texto


def test_troca_de_estrela_leva_o_ano_para_um_que_a_estrela_tem():
    from painel.explorador import ajustar_ano
    c = Consulta(4, "qtPessoas", "faixaEtaria.idade", None, {"tempo.ano": ["2025"]})
    assert ajustar_ano(c, ["2022"]).filtros["tempo.ano"] == ["2022"]
    d = Consulta(2, "ideb", "escola.dependencia", None, {"tempo.ano": ["2024", "2025"]})
    assert ajustar_ano(d, ["2023", "2025"]).filtros["tempo.ano"] == ["2025"]
    assert ajustar_ano(c, []) == c
    sem = Consulta(1, "qtMatriculas", "etapa.nivel", None, {})
    assert ajustar_ano(sem, ["2022"]) == sem


def test_grafico_mostra_as_linhas_de_maior_total():
    linhas = [(f"M{i:02d}", N, 0, 1, float(i), N, N) for i in range(35)] + [(N, N, 1, 1, 1.0, N, N)]
    c = Consulta(1, "qtMatriculas", "localizacao.municipio", None, {})
    fig = grafico(pivotar(_df(linhas), c), c)
    categorias = list(fig.data[0].y)
    assert len(categorias) == 30
    assert "M00" not in categorias and "M34" in categorias
    assert categorias == sorted(categorias)
