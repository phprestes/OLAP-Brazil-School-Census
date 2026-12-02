from datetime import date

from censo_dw.c03_gold.saida import salvar_csv


def test_csv_unico_com_cabecalho_e_nulo_vazio(spark, tmp_path):
    df = spark.createDataFrame([(1, 'Escola "A", Centro', None, date(2024, 5, 29), True)],
                               "k int, nome string, taxa double, data date, flag boolean")
    n = salvar_csv(df, tmp_path, "t")
    assert n == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == ["t.csv"]
    assert (tmp_path / "t.csv").read_text(encoding="utf-8").splitlines() == [
        "k,nome,taxa,data,flag", '1,"Escola ""A"", Centro",,2024-05-29,true']


def test_dataframe_vazio_grava_so_cabecalho(spark, tmp_path):
    df = spark.createDataFrame([], "a int, b string")
    assert salvar_csv(df, tmp_path, "vazio") == 0
    assert (tmp_path / "vazio.csv").read_text(encoding="utf-8") == "a,b\n"
