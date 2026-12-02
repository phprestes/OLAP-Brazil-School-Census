from censo_dw.comum.banco import blocos
from censo_dw.config import RAIZ


def test_blocos_rotulados(tmp_path):
    arq = tmp_path / "x.sql"
    arq.write_text("-- cabeçalho\n\n-- [verificacao] a\n-- comentário\nSELECT 1;\n\n"
                   "-- [relatorio] b\nSELECT 2\nFROM t;\n")
    assert blocos(arq, r"\[(verificacao|relatorio)\] (\w+)") == [
        (("verificacao", "a"), "SELECT 1"), (("relatorio", "b"), "SELECT 2\nFROM t")]


def test_validacao_tem_seis_verificacoes():
    b = blocos(RAIZ / "sql" / "04_validar.sql", r"\[(verificacao|relatorio)\] (\w+)")
    assert [n for (tipo, n), _ in b if tipo == "verificacao"] == [
        "versao_unica_da_escola_por_ano", "taxas_fora_das_etapas_com_rendimento",
        "rendimento_nao_soma_100", "grupos_de_formacao_nao_somam_100",
        "matriculas_diferem_dos_totais_de_F1", "populacao_difere_dos_grupos_do_SIDRA"]


def test_consultas_q1a_a_q8():
    b = blocos(RAIZ / "sql" / "03_consultas.sql", r"-{20,}\n-- (Q\d+[ab]?)\b")
    assert [r for (r,), _ in b] == ["Q1a", "Q1b", "Q2", "Q3", "Q4a", "Q4b", "Q5", "Q6", "Q7", "Q8"]
    assert all(sql.lstrip().upper().startswith(("WITH", "SELECT")) for _, sql in b)
