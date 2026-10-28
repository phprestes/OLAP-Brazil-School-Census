# Modelagem dimensional

Segue o material das aulas (pasta `material/`): processo de quatro passos (processo de negócio, grão, dimensões, fatos), esquema estrela com tabelas de dimensão desnormalizadas e chaves artificiais, constelação de fatos, tabela de fatos sem fatos, dimensão bugiganga, minidimensão, dimensão que muda lentamente e as classes de medidas (aditiva, semiaditiva, não aditiva). O desenho dos esquemas, na notação da disciplina, está no relatório (`docs/relatorio/`).

O modelo tem **9 estrelas** em uma constelação, **10 tabelas de dimensão** e **10 consultas**. O enunciado exige pelo menos 3 assuntos de interesse, 2 estrelas e 5 consultas; as estrelas 1 a 3 formam o núcleo e as demais ampliam as perguntas que o modelo responde. Uma ordem de prioridade para enxugar o modelo está em [`priorizacao.md`](priorizacao.md).

**Convenção de hierarquia.** Em todos os documentos, a ordem parcial vai do nível mais detalhado para o menos detalhado: `a ≺ b` significa que `a` é mais fino que `b` (por exemplo, escola ≺ município). *Drill-down* desce a hierarquia (de `b` para `a`); *roll-up* sobe (de `a` para `b`).

## 1. Assuntos de interesse e grão

| # | Tabela de fatos | Assunto | Pergunta de gestão que sustenta | Grão (uma linha) | Fonte |
|---|---|---|---|---|---|
| 1 | `matricula` | Matrícula | Quanta oferta existe, em que etapa e rede? | escola × etapa × ano-censo | Censo |
| 2 | `rendimentoDistorcao` | Rendimento e distorção | Onde a trajetória escolar falha? | escola × etapa × ano letivo | Indicadores |
| 3 | `turmasDocentes` | Turmas e docentes | Qual a capacidade instalada? | escola × etapa × ano-censo | Censo |
| 4 | `desempenhoEscolar` | Desempenho escolar | Onde se aprende menos? | escola × etapa (anos iniciais, anos finais, médio) × edição bienal | IDEB por escola |
| 5 | `formacaoDocente` | Formação docente | Os professores têm a formação da disciplina que ensinam? | escola × etapa × grupo de adequação × ano | Indicadores (AFD) |
| 6 | `ofertaEtapa` | Oferta de etapa (fato sem fatos) | Que escola oferta que etapa? | escola × etapa × ano | Censo |
| 7 | `populacao` | População residente | Quantas pessoas estão na idade de cada etapa? | município × idade × ano do Censo Demográfico | IBGE |
| 8 | `desempenhoSaeb` | Desempenho por perfil | Quanto a aprendizagem difere por cor/raça e nível socioeconômico? | UF × série × rede (esfera) × perfil × edição | SAEB (microdados) |
| 9 | `infraestruturaEscola` | Infraestrutura | Que condições físicas cada escola oferece? | escola × ano-censo (retrato anual) | Censo |

O grão é o mais detalhado que cada fonte publica (o material das aulas observa que um DW quase sempre requer o nível mais detalhado). A ideia inicial do projeto era o grão de **matrícula individual**; isso deixou de ser possível porque o INEP deixou de publicar dados individuais para atender à LAI e à LGPD, e o menor grão público do Censo passou a ser a escola. As estrelas 1 a 6 e 9 têm grão de escola; a 7, de município; a 8, de UF.

**Etapa, e não série, no grão.** Os arquivos publicados do Censo só trazem matrícula por série a partir de 2023; de 2015 a 2022 há só o total por etapa (ver [`viabilidade.md`](viabilidade.md)). Por isso as estrelas do Censo e dos Indicadores têm grão de **etapa** em todos os anos, e apontam para o membro “todas as séries” de cada etapa na dimensão `etapa` (`serie = (etapa)`). Os Indicadores publicam a taxa por etapa (anos iniciais, anos finais, médio) em todos os anos, o que mantém a estrela 2 no mesmo grão. Só a estrela 8 (SAEB) aponta para séries (5º e 9º ano, 3ª série do médio). Uma mesma tabela de fatos nunca mistura os dois níveis. A matrícula por série de 2023 em diante fica guardada na Silver para análises pontuais.

**Granularidade do tempo.** O nível mais detalhado é o **ano**. O Censo é um retrato em uma data de referência por ano (última quarta-feira de maio), o rendimento é do ano letivo, o IDEB e o SAEB são bienais e a população é de um único ano (2022); nenhuma fonte pública traz data por matrícula, turma ou docente.

## 2. Tabelas de dimensão

As tabelas de dimensão são **desnormalizadas** (esquema estrela, não floco de neve), com chave primária artificial e a hierarquia geográfica dentro da própria tabela, como a dimensão `filial` do material de aula (cidade, estado, região, país).

| Dimensão | Classe (aulas) | Atributos (PK em primeiro) | Hierarquias (ordem parcial) | Fonte |
|---|---|---|---|---|
| `tempo` | *when* | chaveTempo, ano, tipoAno (censo, letivo, edição bienal, censo demográfico), fase (pré-pandemia, 2020–2021, pós-pandemia) | ano ≺ fase | anos das fontes |
| `escola` | *where*; muda lentamente (técnica 2) | chaveEscola, coEntidade, nomeEscola, zona (urbana/rural), localidadeDiferenciada, endereco, bairro, distrito, dependencia, esfera, municipio, codMunicipio, microrregiao, mesorregiao, regiaoImediata, regiaoIntermediaria, uf, regiao, pais | escola ≺ município ≺ microrregião ≺ mesorregião ≺ UF ≺ região ≺ país; município ≺ região imediata ≺ região intermediária ≺ UF; dependência ≺ esfera | Censo, IBGE |
| `etapa` | *what* | chaveEtapa, serie, etapaDetalhada, nivel, faixaEtariaReferencia | série ≺ etapa detalhada ≺ nível ≺ Educação Básica | Censo, Indicadores, IDEB, SAEB |
| `infraestrutura` | bugiganga e minidimensão | chaveInfraestrutura, temBiblioteca, temLabCiencias, temLabInformatica, temQuadra, temInternet, temBandaLarga, temAlimentacao, temAguaRedePublica, temEnergiaRedePublica, temEsgotoRedePublica | — | Censo |
| `grupoAdequacao` | *what* | chaveGrupoAdequacao, grupo (1 a 5), descricao | — | Indicadores (AFD), Nota Técnica 020/2014 |
| `faixaEtaria` | *who* | chaveFaixaEtaria, idade, faixaEscolar (0–3, 4–5, 6–10, 11–14, 15–17), etapaReferencia | idade ≺ faixa escolar | IBGE |
| `localizacao` | *where*; conformada reduzida de `escola` | chaveLocalizacao, codMunicipio, municipio, microrregiao, mesorregiao, regiaoImediata, regiaoIntermediaria, uf, regiao, pais | município ≺ microrregião ≺ mesorregião ≺ UF ≺ região ≺ país; município ≺ região imediata ≺ região intermediária ≺ UF | IBGE |
| `unidadeFederacao` | *where*; conformada reduzida de `escola` | chaveUF, uf, regiao, pais | UF ≺ região ≺ país | IBGE |
| `rede` | *where* | chaveRede, esfera (pública/privada) | — | SAEB |
| `perfilAluno` | *who*; minidimensão | chavePerfil, corRaca (branca, preta, parda, amarela, indígena, não declarada), nivelSocioeconomico (grupos 1 a 8, ou “não disponível” em 2019) | — | SAEB |

### 2.1 Dicionário de atributos

O enunciado pede o significado de cada atributo, se ele participa de uma hierarquia ou apenas descreve, e como é povoado. **Papel:** *chave* (artificial), *natural* (código da fonte, guardado como atributo), *hierárquico* (nível de uma hierarquia) ou *descritivo* (não se relaciona com outros atributos).

**tempo**

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chaveTempo | chave artificial | chave | gerada |
| ano | ano civil de referência do fato; é o nível mais detalhado de tempo que as fontes permitem | hierárquico | anos de 2015 a 2025 e 2022 (IBGE) |
| tipoAno | o que o ano significa para o fato: censo (foto de maio do Censo Escolar), letivo (ano letivo do rendimento), edição bienal (IDEB) ou censo demográfico (IBGE); há uma linha por par (ano, tipoAno) | descritivo | regra fixa pela origem do fato |
| fase | período em relação à pandemia: pré-pandemia (até 2019), 2020–2021, pós-pandemia (2022 em diante) | hierárquico | regra sobre `ano` |

**escola** (uma linha por escola e por versão cadastral)

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chaveEscola | chave artificial; nova chave a cada versão cadastral | chave | gerada |
| coEntidade | código INEP da escola | natural | Censo `CO_ENTIDADE` |
| nomeEscola | nome da escola | descritivo | Censo `NO_ENTIDADE` |
| zona | zona da escola: urbana ou rural | descritivo | Censo `TP_LOCALIZACAO`; Indicadores `Localização` em texto |
| localidadeDiferenciada | escola em área de assentamento, terra indígena, comunidade quilombola ou outra área de povos tradicionais | descritivo | Censo `TP_LOCALIZACAO_DIFERENCIADA` |
| endereco, bairro, distrito | endereço da escola | descritivo | Censo `DS_ENDERECO` e `NO_BAIRRO` (até 2024; ausentes em 2025), `NO_DISTRITO` (só de 2024 em diante) |
| dependencia | rede administrativa: federal, estadual, municipal ou privada | hierárquico | Censo `TP_DEPENDENCIA` (1–4); texto nos Indicadores e no IDEB |
| esfera | pública (federal, estadual, municipal) ou privada | hierárquico | regra sobre `dependencia` |
| municipio, codMunicipio | nome e código IBGE de 7 dígitos do município da escola | hierárquico | Censo `CO_MUNICIPIO`; nome da API do IBGE |
| microrregiao, mesorregiao | divisão regional do IBGE de 1989 | hierárquico | API de Localidades do IBGE |
| regiaoImediata, regiaoIntermediaria | divisão regional do IBGE de 2017 | hierárquico | API de Localidades do IBGE |
| uf, regiao, pais | unidade da federação, grande região, Brasil | hierárquico | API de Localidades do IBGE |

**etapa**

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chaveEtapa | chave artificial | chave | gerada |
| serie | ano ou série (5º e 9º ano, 3ª série do médio, usados pelo SAEB); `(etapa)` no membro de nível etapa, usado pelas estrelas do Censo e dos Indicadores | hierárquico | de-para entre colunas de etapa do Censo e dos Indicadores, etapas do IDEB e do AFD e séries do SAEB |
| etapaDetalhada | creche, pré-escola, anos iniciais, anos finais, ensino médio, EJA, profissional, especial | hierárquico | de-para |
| nivel | educação infantil, ensino fundamental, ensino médio, EJA, profissional, especial | hierárquico | de-para |
| faixaEtariaReferencia | faixa de idade adequada à etapa (0–3, 4–5, 6–10, 11–14, 15–17); liga a etapa a `faixaEtaria` | descritivo | de-para versionado |

**infraestrutura** (uma linha por combinação distinta de valores)

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chaveInfraestrutura | chave artificial da combinação | chave | gerada |
| temBiblioteca … temEsgotoRedePublica | a escola tem o recurso no ano (sim/não) | descritivo | flags `IN_*` do Censo contínuas em 2015–2024 |

**grupoAdequacao**

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chaveGrupoAdequacao | chave artificial | chave | gerada |
| grupo | grupo de 1 a 5 do indicador AFD | descritivo | Indicadores (AFD) |
| descricao | 1: licenciatura na disciplina ou bacharelado com complementação pedagógica; 2: bacharelado na disciplina sem complementação; 3: licenciatura em outra área; 4: outra formação superior; 5: sem superior completo | descritivo | Nota Técnica INEP nº 020/2014 |

**faixaEtaria**

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chaveFaixaEtaria | chave artificial | chave | gerada |
| idade | idade simples, 0 a 17 anos | hierárquico | SIDRA 9514 |
| faixaEscolar | faixa de idade da etapa (0–3, 4–5, 6–10, 11–14, 15–17) | hierárquico | de-para versionado |
| etapaReferencia | etapa adequada à faixa; mesmo valor de `etapa.faixaEtariaReferencia` | descritivo | de-para versionado |

**localizacao** e **unidadeFederacao**: mesmos atributos geográficos de `escola`, com o mesmo nome, significado e valores, povoados pela API de Localidades do IBGE. `chaveLocalizacao` e `chaveUF` são chaves artificiais.

**rede**: `chaveRede` (chave) e `esfera` (pública ou privada, de `IN_PUBLICA` do SAEB; mesmos valores de `escola.esfera`).

**perfilAluno** (uma linha por combinação)

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chavePerfil | chave artificial | chave | gerada |
| corRaca | cor ou raça declarada pelo aluno | descritivo | SAEB `TX_RESP_Q002` (2019), `TX_RESP_Q04` (2021, 2023); `F` = não declarada |
| nivelSocioeconomico | grupo de 1 a 8 do INSE do aluno | descritivo | SAEB `NU_TIPO_NIVEL_INSE` (2021, 2023); “não disponível” em 2019 |

### 2.2 Conformidade e papéis

**Dimensões conformadas reduzidas.** `localizacao` e `unidadeFederacao` são versões reduzidas de `escola`: guardam só os níveis a partir do município e da UF, com os mesmos nomes, significados e valores. É por esses atributos que o *drill-across* cruza estrelas de grãos diferentes (por exemplo, `matricula` agregada a município com `populacao`). `dependencia` e `esfera` de `escola` têm os mesmos valores de `esfera` em `rede`. A dimensão `faixaEtaria` se liga a `etapa` pelo par `etapaReferencia` = `faixaEtariaReferencia` (0–3 anos = creche, 4–5 = pré-escola, 6–10 = anos iniciais, 11–14 = anos finais, 15–17 = médio).

**Tipo de ano.** O mesmo número de ano significa coisas diferentes em cada fonte: o Censo é a foto de maio, o rendimento é do ano letivo (coletado no Censo do ano seguinte), o IDEB é a edição bienal e a população é do Censo Demográfico. A dimensão `tempo` tem uma linha por par (`ano`, `tipoAno`), e cada fato aponta para a linha da sua origem. Por isso o *drill-across* entre estrelas junta pelo atributo `ano`, e não pela chave. A alternativa avaliada foi uma linha por ano, com o significado dado pela coluna do fato (dimensão com vários papéis no rendimento: ano letivo e ano de coleta); o grupo optou pelo tipo explícito na dimensão.

**Ano da infraestrutura.** A chave `chaveInfraestrutura` das estrelas 2, 4 e 9 é a combinação de flags da escola no Censo do **mesmo ano** do fato: ano letivo na estrela 2, ano da edição na estrela 4, ano-censo na estrela 9.

**Dimensão que muda lentamente.** `escola` usa a **técnica 2** do material de aula (inserir uma nova tupla, com nova chave artificial, quando um atributo cadastral muda, como a dependência ou o endereço); a tabela de fatos referencia a chave vigente no ano. Mudanças nos limites municipais são raras e tratadas pela técnica 1 (sobrescrever). Os indicadores de infraestrutura mudam com mais frequência e por isso ficam fora de `escola`, na **minidimensão** `infraestrutura` (solução das aulas para dimensão que muda rapidamente), que também é dimensão bugiganga. `perfilAluno` é uma minidimensão no mesmo sentido: reúne atributos de baixa cardinalidade do aluno do SAEB que são constantemente analisados.

## 3. Constelação: dimensões por estrela

| Tabela de fatos | tempo | escola | etapa | infraestrutura | grupoAdequacao | faixaEtaria | localizacao | unidadeFederacao | rede | perfilAluno |
|---|---|---|---|---|---|---|---|---|---|---|
| matricula | ✓ | ✓ | ✓ (etapa) | | | | | | | |
| rendimentoDistorcao | ✓ | ✓ | ✓ (etapa) | ✓ | | | | | | |
| turmasDocentes | ✓ | ✓ | ✓ (etapa) | | | | | | | |
| desempenhoEscolar | ✓ | ✓ | ✓ (etapa) | ✓ | | | | | | |
| formacaoDocente | ✓ | ✓ | ✓ (etapa) | | ✓ | | | | | |
| ofertaEtapa | ✓ | ✓ | ✓ (etapa) | | | | | | | |
| populacao | ✓ | | | | | ✓ | ✓ | | | |
| desempenhoSaeb | ✓ | | ✓ (série) | | | | | ✓ | ✓ | ✓ |
| infraestruturaEscola | ✓ | ✓ | | ✓ | | | | | | |

A chave primária de cada tabela de fatos é a combinação das suas chaves estrangeiras, como no material de aula. Para o *drill-across*, cada estrela é agregada, em separado, ao nível comum (escola, município ou UF; etapa; ano) antes da junção, para não multiplicar linhas.

## 4. Fatos e agregação

Usa as classes do material de aula: **aditiva** (soma em todas as dimensões, função SOMA), **semiaditiva** (soma em algumas dimensões) e **não aditiva** (funções AVG, MAX, MIN, COUNT ou outra função complexa).

| Tabela de fatos | Medida | Classe | Agregação |
|---|---|---|---|
| matricula | `qtMatriculas` | semiaditiva | SOMA entre escolas, etapas e níveis geográficos; **não** no tempo (cada ano é um retrato do estoque de matrículas na data de referência; somar anos conta o mesmo aluno várias vezes) |
| rendimentoDistorcao | `taxaAprovacao`, `taxaReprovacao`, `taxaAbandono`, `taxaDistorcao` | não aditiva (derivada) | média ponderada por `qtMatriculas` da mesma escola, etapa e ano letivo (função complexa) |
| turmasDocentes | `qtTurmas` | semiaditiva | SOMA entre escolas, etapas e níveis geográficos; não no tempo |
| | `qtDocentes` | semiaditiva | SOMA entre escolas e níveis geográficos dentro de uma etapa, com a ressalva de que o resultado conta **vínculos docente-escola** (um professor de duas escolas conta duas vezes); **não** entre etapas (um docente atua em mais de uma) nem no tempo |
| desempenhoEscolar | `notaMatematica`, `notaPortugues`, `notaPadronizada`, `indicadorRendimento`, `ideb` | não aditiva (derivada) | média ponderada por `qtMatriculas`; é uma aproximação (ver abaixo) |
| formacaoDocente | `pcDocencias` | não aditiva (derivada) | percentual das docências (professor × disciplina × turma) no grupo; os cinco grupos somam 100% em cada escola, etapa e ano. O número de docências não é publicado: a média ponderada usa `qtTurmas` da mesma escola, etapa e ano (estrela 3) como aproximação, porque turmas de uma etapa têm número parecido de disciplinas |
| infraestruturaEscola | `qtSalasUtilizadas`, `qtEquipDvd`, `qtEquipSom`, `qtEquipTv`, `qtEquipMultimidia` | semiaditiva | SOMA entre escolas e níveis geográficos; não no tempo (retrato anual). O código 88888 (valor extremo, desde 2019) vira nulo. `QT_TRANSP_PUBLICO` fica de fora: só existe nos arquivos de 2023 em diante |
| ofertaEtapa | `qtOferta` (campo artificial, igual a 1) | semiaditiva | SOMA entre escolas e níveis geográficos, dentro de uma etapa e de um ano = número de escolas que ofertam a etapa; **não** entre etapas (a mesma escola conta uma vez por etapa) nem no tempo; fato sem fatos |
| populacao | `qtPessoas` | semiaditiva | SOMA entre idades e municípios; **não** no tempo (a população é um retrato do Censo Demográfico, e somar dois Censos contaria as mesmas pessoas duas vezes). Hoje há um único ano, 2022 |
| desempenhoSaeb | `proficienciaLp`, `proficienciaMt` | não aditiva (derivada) | média ponderada por `somaPesosLp` e `somaPesosMt`, respectivamente |
| | `somaPesosLp`, `somaPesosMt` | semiaditiva | soma dos pesos amostrais dos alunos em cada disciplina (estimativa do número de alunos que a amostra representa); SOMA entre perfis, redes e níveis geográficos; não no tempo. São os pesos do *roll-up* da Q9 |
| | `qtAlunosAvaliados` | semiaditiva | número de alunos na amostra; SOMA entre perfis, redes e níveis geográficos; não no tempo; indica a precisão da média |

**Fatos derivados.** Taxas, notas, percentuais e proficiências são razões ou médias calculadas pela fonte ou na carga, e por isso não se somam. Ao subir de escola para município, UF ou país, a agregação é média ponderada pelo denominador adequado. O indicador de rendimento do IDEB (P) é o mesmo conceito da aprovação da estrela 2 (P = 1 ÷ média de 1/aprovação por série, reproduzido exatamente em 33.946 escolas do IDEB de anos finais de 2021), o que permite conferir uma contra a outra.

**IDEB agregado é aproximação.** O INEP calcula o IDEB de município, UF e Brasil a partir das notas do SAEB da rede inteira, e não pela média dos IDEBs das escolas; além disso, a média de N × P não é igual ao produto das médias de N e de P. A média ponderada da estrela 4 serve para comparar grupos de escolas; o valor oficial de cada território é o publicado pelo INEP, usado para conferência.

**Razões calculadas nas consultas.** *Alunos por turma* = soma das matrículas ÷ soma das turmas; *alunos por docente* = soma das matrículas ÷ soma dos docentes (vínculos); *turmas por sala* = soma das turmas ÷ soma das salas utilizadas (mostra quantos turnos a sala sustenta); *taxa de escolarização bruta* = soma das matrículas da etapa ÷ soma da população na faixa etária de referência (C.3 do Dicionário de Indicadores do INEP, que pode passar de 100%). Razões não são aditivas: calculam-se no nível pedido, depois de somar numerador e denominador. O arquivo de média de alunos por turma por escola, publicado pelo INEP, serve de teste para o cálculo a partir do Censo.

**Tabelas de fatos finas e longas, sem dados esparsos.** Linhas sem nenhuma medida (por exemplo, escola sem fundamental na estrela 2, valores `--` ou `ND`) ficam na camada Silver com marca de qualidade e não entram na Gold.

## 5. Recursos de modelagem

| Recurso (visto em aula) | Uso |
|---|---|
| Chave artificial | todas as dimensões |
| Esquema estrela com dimensões desnormalizadas | todas as estrelas |
| Dimensão bugiganga | `infraestrutura`: indicadores booleanos de baixa cardinalidade, fora das tabelas de fatos, ligada às estrelas `rendimentoDistorcao`, `desempenhoEscolar` e `infraestruturaEscola` |
| Minidimensão | `infraestrutura` (atributos da escola que mudam com frequência) e `perfilAluno` (atributos do aluno constantemente analisados) |
| Tabela de fatos sem fatos | `ofertaEtapa`, com o campo artificial `qtOferta` (ver a ressalva abaixo) |
| Dimensão que muda lentamente | `escola`, técnica 2 |
| Dimensão degenerada | não usada: nenhuma fonte pública traz identificador de matrícula, turma ou docente |
| Dimensão com vários papéis | avaliada para `tempo` e não usada: o tipo de ano fica explícito em `tipoAno` |
| Particionamento da dimensão, dimensão multivalorada | não necessárias |

**Ressalva sobre `ofertaEtapa`.** As flags de oferta do Censo significam que a escola “possui uma ou mais matrículas” na etapa; logo, a oferta coincide com a existência de linha com `qtMatriculas > 0` na estrela 1. A tabela sem fatos não traz informação nova: ela torna explícita a cobertura (que escola oferta que etapa) e simplifica as consultas de contagem e de ausência (Q7). Uma alternativa que não se deriva da matrícula é registrar a **situação de funcionamento** da escola por ano (em atividade, paralisada, extinta; `TP_SITUACAO_FUNCIONAMENTO` [P]), que inclui escolas sem matrícula. A escolha fica registrada em [`priorizacao.md`](priorizacao.md).
