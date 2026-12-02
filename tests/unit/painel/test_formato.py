from painel import estilo
from painel.formato import lista, minusculo, numero, porcentagem


def test_numeros_no_formato_brasileiro():
    assert numero(49004) == "49.004"
    assert numero(1.456, 2) == "1,46"
    assert porcentagem(57.3) == "57%"
    assert porcentagem(1.25, 1) == "1,2%"


def test_lista_em_portugues():
    assert lista(["a"]) == "a"
    assert lista(["a", "b", "c"]) == "a, b e c"


def test_minusculo_preserva_siglas():
    assert minusculo("Anos finais") == "anos finais"
    assert minusculo("EJA fundamental") == "EJA fundamental"


def test_cor_fixa_por_rede_e_separadores_pt_br():
    assert estilo.CORES_REDE == {"Estadual": "#257de0", "Municipal": "#f47230",
                                 "Privada": "#00b894", "Federal": "#f2a600"}
    assert estilo.layout_base()["separators"] == ",."
