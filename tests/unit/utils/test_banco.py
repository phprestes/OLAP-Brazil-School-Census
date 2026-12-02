from censo_dw.utils.banco import blocos
from censo_dw.config import SQL


def test_blocos_rotulados(tmp_path):
    arq = tmp_path / "x.sql"
    arq.write_text("-- cabeçalho\n\n-- [verificacao] a\n-- comentário\nSELECT 1;\n\n"
                   "-- [relatorio] b\nSELECT 2\nFROM t;\n")
    assert blocos(arq, r"\[(verificacao|relatorio)\] (\w+)") == [
        (("verificacao", "a"), "SELECT 1"), (("relatorio", "b"), "SELECT 2\nFROM t")]


def test_validacao_tem_seis_verificacoes():
    b = blocos(SQL / "04_validar.sql", r"\[(verificacao|relatorio)\] (\w+)")
    assert [n for (tipo, n), _ in b if tipo == "verificacao"] == [
        "versao_unica_da_escola_por_ano", "taxas_fora_das_etapas_com_rendimento",
        "rendimento_nao_soma_100", "grupos_de_formacao_nao_somam_100",
        "matriculas_diferem_dos_totais_de_F1", "populacao_difere_dos_grupos_do_SIDRA"]


def test_consultas_q1a_a_q8():
    b = blocos(SQL / "03_consultas.sql", r"-{20,}\n-- (Q\d+[ab]?)\b")
    assert [r for (r,), _ in b] == ["Q1a", "Q1b", "Q2", "Q3", "Q4a", "Q4b", "Q5", "Q6", "Q7", "Q8"]
    assert all(sql.lstrip().upper().startswith(("WITH", "SELECT")) for _, sql in b)


def test_consultas_tem_o_recorte_do_relatorio_como_padrao():
    from censo_dw.utils.banco import cabecalho
    arquivo = SQL / "03_consultas.sql"
    padroes = cabecalho(arquivo, r"-{20,}\n-- (Q\d+[ab]?)\b")
    assert "\\set cod_municipio 3548906" in padroes and "\\set uf SP" in padroes and "\\set ano NULL" in padroes
    for (r,), sql in blocos(arquivo, r"-{20,}\n-- (Q\d+[ab]?)\b"):
        assert "3548906" not in sql and "'SP'" not in sql and "São Carlos" not in sql, r


def test_cabecalho_so_com_meta_comandos(tmp_path):
    from censo_dw.utils.banco import cabecalho
    arq = tmp_path / "x.sql"
    arq.write_text("-- uso\n\\if :{?a}\n\\else\n  \\set a 1\n\\endif\n\n-- [relatorio] b\nSELECT :a;\n")
    assert cabecalho(arq, r"\[(relatorio)\] (\w+)") == "\\if :{?a}\n\\else\n\\set a 1\n\\endif"
