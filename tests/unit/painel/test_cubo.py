from painel.cubo import ATRIBUTOS, ESTRELAS, FILHO, MEDIDAS, PAI, atributos, chave, medidas


def test_cinco_estrelas_com_as_dimensoes_do_modelo():
    assert sorted(ESTRELAS) == [1, 2, 3, 4, 5]
    assert ESTRELAS[1].fato == "atendimentoEscolar"
    assert ESTRELAS[3].dimensoes == ("tempo", "escola", "localizacao", "etapa", "grupoAdequacao")
    assert ESTRELAS[4].dimensoes == ("tempo", "localizacao", "faixaEtaria")
    assert ESTRELAS[5].dimensoes == ("tempo", "escola", "localizacao", "infraestrutura")


def test_atributos_so_das_dimensoes_da_estrela():
    for e, estrela in ESTRELAS.items():
        assert {a.dimensao for a in atributos(e)} == set(estrela.dimensoes)


def test_hierarquias_ligam_atributos_da_mesma_dimensao():
    for filho, pai in PAI.items():
        assert ATRIBUTOS[filho].dimensao == ATRIBUTOS[pai].dimensao
        assert FILHO[pai] == filho
    assert FILHO["localizacao.regiao"] == "localizacao.uf"
    assert FILHO["localizacao.uf"] == "localizacao.municipio"
    assert FILHO["etapa.nivel"] == "etapa.etapaDetalhada"
    assert FILHO["escola.esfera"] == "escola.dependencia"
    assert FILHO["tempo.fase"] == "tempo.ano"
    assert FILHO["faixaEtaria.faixaEscolar"] == "faixaEtaria.idade"


def test_semiaditivas_declaram_o_que_fixar():
    assert MEDIDAS["qtDocentes"].fixar == ("etapa.etapaDetalhada", "tempo.ano")
    assert MEDIDAS["pcDocencias"].fixar == ("grupoAdequacao.grupo",)
    assert MEDIDAS["qtPessoas"].fixar == ("tempo.ano",)
    for m in medidas(5):
        assert m.fixar == ("tempo.ano",)
    assert MEDIDAS["qtMatriculas"].fixar == ()


def test_ponderadas_usam_o_peso_do_modelo():
    assert MEDIDAS["taxaAbandono"].peso == "f.qtMatriculas"
    assert MEDIDAS["ideb"].peso == "p.qtMatriculas"
    assert MEDIDAS["pcDocencias"].peso == "p.qtTurmas"
    assert MEDIDAS["qtTurmas"].peso is None
    assert ESTRELAS[2].peso_atendimento and ESTRELAS[3].peso_atendimento
    assert not ESTRELAS[1].peso_atendimento


def test_aditivas_da_estrela_1_avisam_ao_somar_anos():
    assert MEDIDAS["qtMatriculas"].soma_anos and MEDIDAS["qtTurmas"].soma_anos
    assert not MEDIDAS["taxaAbandono"].soma_anos


def test_municipio_inclui_a_uf():
    assert "localizacao.uf" in ATRIBUTOS["localizacao.municipio"].expr


def test_fixar_aponta_para_atributos_da_estrela():
    for m in MEDIDAS.values():
        ids = [a.id for a in atributos(m.estrela)]
        for a in m.fixar:
            assert a in ids, (m.id, a)


def test_medidas_por_estrela():
    assert [m.id for m in medidas(4)] == ["qtPessoas"]
    assert medidas(1)[0].id == "qtMatriculas"
    assert len(medidas(5)) == 5


def test_chave_da_dimensao():
    assert chave("localizacao") == "chaveLocalizacao"
    assert chave("grupoAdequacao") == "chaveGrupoAdequacao"
