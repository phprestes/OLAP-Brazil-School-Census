import os
import time

import pandas as pd
import pytest

from censo_dw.c01_bronze.ingestao import atualizado, nomes_validos, planilha_para_parquet


def test_nomes_validos_para_parquet():
    assert nomes_validos(["CO_ENTIDADE", "Taxa (%)", "", "a b", "a_b", "1_CAT_FUN_AI"]) == \
        ["CO_ENTIDADE", "Taxa_%", "coluna_2", "a_b", "a_b_2", "1_CAT_FUN_AI"]


def test_planilha_inep_acha_cabecalho_abaixo_do_titulo(spark, tmp_path):
    linhas = [["Ministério da Educação", "", ""], ["Taxas 2024", "", ""],
              ["NU_ANO_CENSO", "CO_ENTIDADE", "1_CAT_FUN_AF"],
              ["2024", "35000001", "95,0"], ["Fonte: INEP", "", ""]]
    arq = tmp_path / "rendimento_2024.xlsx"
    pd.DataFrame(linhas).to_excel(arq, header=False, index=False)
    destino = tmp_path / "bronze" / "F2" / "rendimento_2024"
    planilha_para_parquet(arq, ["CO_ENTIDADE"], destino, spark)
    df = spark.read.parquet(str(destino))
    assert df.columns == ["NU_ANO_CENSO", "CO_ENTIDADE", "1_CAT_FUN_AF"]
    assert [tuple(r) for r in df.collect()] == [("2024", "35000001", "95,0"), ("Fonte: INEP", None, None)]


def test_planilha_sem_cabecalho_e_erro(spark, tmp_path):
    arq = tmp_path / "x.xlsx"
    pd.DataFrame([["a", "b"]]).to_excel(arq, header=False, index=False)
    with pytest.raises(ValueError, match="cabeçalho"):
        planilha_para_parquet(arq, ["CO_ENTIDADE"], tmp_path / "s", spark)


def test_incremental_por_data_de_modificacao(tmp_path):
    origem = tmp_path / "bruto.csv"; origem.write_text("x")
    destino = tmp_path / "parquet"; destino.mkdir()
    assert not atualizado(destino, [origem])
    (destino / "_SUCCESS").write_text("")
    assert atualizado(destino, [origem])
    assert not atualizado(destino, [origem], forcar=True)
    futuro = time.time() + 60
    os.utime(origem, (futuro, futuro))
    assert not atualizado(destino, [origem])
