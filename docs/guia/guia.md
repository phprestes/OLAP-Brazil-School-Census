\newpage

# Resumo executivo {-}

**Para que serve este guia.** Ele explica o trabalho inteiro, da pergunta de gestão ao código, para que cada integrante consiga defendê-lo numa arguição. A fonte da verdade do modelo é o relatório da 2ª entrega (`docs/relatorio/02/main.tex`); os documentos de `docs/` detalham cada parte. Este guia junta tudo numa leitura só e aponta, a cada passo, o arquivo onde a coisa acontece.

**Problema.** O Censo Escolar do INEP é a principal fonte sobre a educação básica, mas os dados estão espalhados em arquivos com formatos, chaves e periodicidades diferentes: microdados do Censo (cerca de 400 colunas por ano), planilhas de indicadores, arquivos do IDEB e tabelas do IBGE. Perguntas de gestão simples, como "onde faltam vagas de creche?" ou "que escolas apoiar primeiro?", exigem juntar tudo à mão.

**Solução.** Um *data warehouse* dimensional, histórico, de 2022 a 2025, com cinco esquemas estrela numa constelação de fatos e sete dimensões. Ele é construído por um pipeline ELT em *lakehouse* medalhão (bronze, silver e gold em Parquet, com PySpark) e servido num PostgreSQL. Oito consultas OLAP (Q1 a Q8) respondem seis perguntas de gestão (P1 a P6). Um painel Dash executa o mesmo SQL para qualquer município de SP e qualquer ano carregado.

**Como validamos.** A carga é conferida com os totais que as próprias fontes publicam: as matrículas por município, ano e nível com os totais de F1, e a população por idade com os grupos de idade do SIDRA. Seis verificações automáticas devem voltar vazias, e voltaram. Os números de São Carlos coincidem com os levantados à mão na 1ª entrega. Há 173 testes automatizados (149 de unidade e 24 de integração), que rodam sobre dados sintéticos, sem baixar as fontes.

**Números principais** (carga atual: estado de São Paulo, 2022 a 2025; exemplos de São Carlos):

| Item | Valor |
|---|---|
| Linhas nas tabelas de fatos | 980.909 (`formacaoDocente` 592.505; `atendimentoEscolar` 227.776; `infraestruturaEscola` 118.829; `desempenhoEscolar` 30.189; `populacao` 11.610) |
| Linhas nas dimensões | `escola` 38.192; `localizacao` 5.571; `tempo` 1.461; `infraestrutura` 303; `faixaEtaria` 18; `etapa` 7; `grupoAdequacao` 5 |
| Verificações de qualidade (C2) | 6 de 6 sem nenhuma linha com problema |
| Cobertura das taxas de rendimento | cerca de 98% das linhas das etapas com rendimento |
| São Carlos, matrículas em 2025 | 49.004, 58% no ensino fundamental |
| São Carlos, escolarização bruta em 2022 | creche 57,3%; pré-escola 90,9% (553 matrículas a menos que crianças de 4 e 5 anos) |
| São Carlos, escolas prioritárias | 5 das 21 escolas de anos finais com IDEB 2025, todas estaduais |

**Limitações.** Os microdados públicos não têm aluno, turma nem professor individuais, então o grão mais fino é a escola. A população por idade só existe para 2022 (Censo Demográfico). O IDEB é bienal (2023 e 2025 no período). A Q8 mostra associação entre infraestrutura e resultado, não causa. Dados próprios da prefeitura, como a fila da creche, não estão no DW.

\newpage

# O problema e as perguntas de gestão

## A educação básica em números

A educação básica brasileira tem quatro níveis: educação infantil (creche, de 0 a 3 anos, e pré-escola, de 4 e 5), ensino fundamental (anos iniciais, do 1º ao 5º ano, e anos finais, do 6º ao 9º), ensino médio e a educação de jovens e adultos (EJA). Cada escola pertence a uma **rede** (dependência administrativa): federal, estadual, municipal ou privada. Em São Paulo, o município cuida principalmente da educação infantil, e o estado, dos anos finais e do médio; os anos iniciais são divididos.

O INEP faz todo ano o **Censo Escolar**, com todas as escolas do país. Dele saem os microdados (contagens por escola) e indicadores como as taxas de rendimento (aprovação, reprovação e abandono), a distorção idade-série (alunos dois anos ou mais acima da idade da série) e a adequação da formação docente. A cada dois anos, o INEP publica o **IDEB**, que combina a nota do SAEB com a aprovação. O IBGE publica a população por idade e município (Censo Demográfico 2022).

## Público e decisões

O público é o gestor municipal, com os exemplos de São Carlos (código IBGE 3548906). O DW apoia seis decisões, que viram as perguntas P1 a P6 do relatório e dos slides:

| Pergunta | Decisão que apoia | Análises |
|---|---|---|
| P1 Onde faltam vagas? | planejar a oferta onde a matrícula é baixa em relação à população na idade (meta do PNE) | Q1, Q6 |
| P2 Quem atende cada etapa? | repartir responsabilidades entre município, estado e rede privada | Q4 |
| P3 Há professores e salas suficientes? | dimensionar professores, turmas e salas | Q3, Q7 |
| P4 Onde o fluxo falha? | direcionar a correção de fluxo (abandono e distorção) | Q2 |
| P5 Que escolas apoiar primeiro? | priorizar escolas com IDEB baixo, fluxo ruim e professores sem formação adequada | Q5 |
| P6 Onde investir em infraestrutura? | orientar investimentos em salas, equipamentos, biblioteca e internet | Q7, Q8 |

## O que o modelo não responde

O modelo não acompanha trajetórias de alunos entre anos ou escolas, não mede evasão individual, não tem perfil por bairro de residência, nem cor/raça por etapa e rede. Também não conta professores distintos, só **vínculos** professor-escola: um professor que dá aula em duas escolas conta duas vezes. Todos esses limites vêm dos dados públicos, que por causa da LAI e da LGPD só são publicados no nível de escola.

# Fundamentos

Esta seção explica os conceitos da disciplina que o trabalho usa, sempre com um exemplo do projeto. A notação e as definições seguem o material das aulas.

## Data warehouse e OLAP

Um **data warehouse** é um banco de dados orientado a assunto, integrado, histórico e não volátil, feito para análise, não para transações. Aqui, o assunto é a educação básica; a integração junta quatro fontes; o histórico vai de 2022 a 2025; e a carga é feita em lote, sem atualizações linha a linha.

**OLAP** (*online analytical processing*) é a análise interativa de medidas por várias dimensões. As operações usadas no trabalho são:

| Operação | O que faz | Exemplo no projeto |
|---|---|---|
| *Drill-down* | desce na hierarquia, para mais detalhe | Q1b: das matrículas por nível às matrículas por etapa |
| *Roll-up* | sobe na hierarquia, agregando | Q1a e Q2: do município à UF |
| *Slice and dice* | restringe o cubo a um pedaço, sem mudar o nível de agregação | Q3: só São Carlos, anos finais e médio, redes estadual e municipal |
| *Pivot* | gira a tabela, trocando linhas e colunas | Q4: etapas × redes, depois redes × anos |
| *Drill-across* | compara medidas de tabelas de fatos diferentes, por dimensões em comum | Q5 a Q8 |

## Esquema estrela

Um **esquema estrela** tem uma **tabela de fatos** no centro e **tabelas de dimensão** em volta. Cada linha da tabela de fatos registra um **fato**, um evento de negócio, e guarda as **medidas numéricas** que o descrevem e as chaves das dimensões que dão o contexto (quando, onde, quem, o quê).

O **grão** é o que exatamente uma linha representa. Ele é a primeira decisão do projeto, porque define o que se pode perguntar. Em `atendimentoEscolar`, o grão é escola × etapa × ano: uma linha diz quantos alunos, turmas e vínculos docentes uma escola tem numa etapa num ano, e quais as taxas de rendimento e distorção.

## Medidas aditivas, semiaditivas e não aditivas

| Classe | Regra | Exemplos |
|---|---|---|
| Aditiva | soma em todas as dimensões | `qtMatriculas`, `qtTurmas` |
| Semiaditiva | soma em algumas dimensões, não em outras | `qtPessoas` e salas (estoques: não se somam no tempo); `qtDocentes` (não se soma entre etapas) |
| Não aditiva | nunca se soma; agrega-se por média ponderada | taxas, notas, IDEB, `pcDocencias` |

A **média ponderada** usada é $\bar{x}=\sum_i x_i m_i / \sum_i m_i$, com peso $m_i$ igual a `qtMatriculas` (ou `qtTurmas`, para `pcDocencias`), sem as linhas em que a medida é nula. Exemplo: a taxa de abandono dos anos finais de uma rede no município é a soma de (taxa × matrículas) das escolas dividida pela soma das matrículas dessas escolas.

Somar `qtMatriculas` entre anos é permitido, mas o resultado conta **registros** de vários Censos, não alunos distintos: um aluno matriculado em 2022 e em 2023 conta duas vezes. Por isso as consultas de retrato (Q1, Q4a, Q7) usam um ano só.

## Chave artificial

Toda dimensão tem uma **chave artificial** (*surrogate key*), um inteiro gerado pelo ETL, e guarda o código natural da fonte como atributo. Exemplo: `escola.chaveEscola` é a chave; `escola.coEntidade` é o código INEP. A chave artificial isola o DW das mudanças de código nas fontes e permite versionar a escola (SCD tipo 2). Aqui, as chaves são numeradas numa ordem fixa (`row_number` sobre colunas estáveis), e por isso se repetem a cada execução do pipeline.

## Dimensão que muda lentamente (SCD)

Uma escola pode mudar de nome, de zona ou de rede (municipalização, por exemplo). Na **técnica 2** (SCD tipo 2), cada mudança cria uma nova linha na dimensão, com nova chave artificial, e os fatos de cada ano apontam para a versão vigente naquele ano. Assim, a matrícula de 2022 de uma escola que era estadual continua contada como estadual, mesmo que a escola seja municipal em 2025.

## Dimensão bugiganga

Uma **dimensão bugiganga** (*junk dimension*) junta indicadores de baixa cardinalidade que, sozinhos, não justificariam uma dimensão. A dimensão `infraestrutura` tem uma linha por **combinação** distinta dos dez indicadores `IN_*` do Censo (biblioteca, laboratórios, quadra, internet, banda larga, alimentação, água, energia e esgoto). Com os dez indicadores podendo ser sim, não ou não informado, a carga de SP gerou só 303 combinações. O fato guarda uma única chave (`chaveInfraestrutura`) em vez de dez colunas.

## Constelação de fatos e dimensão conformada

Uma **constelação de fatos** é um conjunto de esquemas estrela que compartilham dimensões. Uma dimensão compartilhada precisa ser **conformada**: ter os mesmos atributos e valores em todas as estrelas. É isso que permite o *drill-across*: cada estrela é agregada em separado no mesmo nível, e os resultados são juntados pelas chaves das dimensões em comum.

## Lakehouse medalhão e ELT

Um ***lakehouse*** guarda os dados em arquivos de um *data lake* (aqui, Parquet), organizados em camadas, e entrega o resultado a um banco de consulta. O padrão **medalhão** numera as camadas: **bronze** (os dados como foram publicados), **silver** (limpos, integrados e despivotados, no grão da fonte) e **gold** (o modelo dimensional). **ELT** (*extract, load, transform*) significa que os arquivos são extraídos e guardados sem alteração antes de qualquer transformação: se uma regra mudar, tudo se refaz a partir da bronze, sem baixar de novo.

O **Parquet** é um formato colunar: uma leitura traz só as colunas usadas. Isso importa porque o arquivo de F1 tem cerca de 400 colunas e o pipeline usa cerca de 50.

# As fontes F1 a F4

## Visão geral

| Fonte | Conteúdo | Formato | Povoa |
|---|---|---|---|
| F1 Microdados do Censo Escolar (INEP) | uma linha por escola e ano: cadastro, matrículas, turmas e docentes por etapa, infraestrutura | ZIP com CSV (`;`, latin-1); em 2025, tabelas por assunto | estrelas 1 e 5; dimensões `escola` e `infraestrutura` |
| F2 Indicadores Educacionais (INEP) | por escola: rendimento, distorção idade-série e adequação da formação docente (AFD) | planilhas XLSX, uma por indicador e ano | estrela 1 (taxas) e estrela 3; dimensão `grupoAdequacao` |
| F3 IDEB por escola (INEP) | por escola e etapa, uma coluna por edição de 2005 a 2025 | XLSX dentro de ZIP, um arquivo por etapa | estrela 2 |
| F4 IBGE (SIDRA 9514 e API de Localidades) | população do Censo 2022 por município e idade simples; lista de municípios, UFs e regiões | JSON | estrela 4; dimensões `localizacao` e `faixaEtaria` |

As URLs, as exceções por ano e os nomes de colunas ficam em `config/pipeline.yaml`, não no código. A licença dos dados do INEP (CC BY-ND) e o volume impedem que os dados entrem no git; o repositório só tem o código que os baixa.

## Armadilhas encontradas

Boa parte do trabalho de ETL é tratar as particularidades das fontes. As principais:

- **Códigos de ausência.** F2 marca célula sem dado com `--` ou `***`; F3, com `ND` ou `-`. Desde 2019, F1 usa 88888 para valores extremos de equipamentos. Todos viram nulo na limpeza (T1); o 88888 vira nulo em qualquer coluna numérica, porque nenhuma contagem real chega a esse valor.
- **Vírgula decimal.** F2 e F3 escrevem `95,3`; a limpeza troca por ponto e converte em número.
- **Layout que muda.** Até 2024, F1 era um CSV único por ano; em 2025, o INEP publicou seis tabelas por assunto (Escola, Matrícula, Turma, Docente, Gestor e Curso Técnico). O pipeline junta escola, matrícula, turma e docente por `CO_ENTIDADE` e reconstrói o layout anterior.
- **Nomes técnicos que mudam.** O rendimento de F2 usa nomes antigos (`tap_*`, `tre_*`, `tab_*`) até 2020 e novos (`1_CAT_*`...) a partir de 2021. Nos antigos, o nome não corresponde à série (`tap_F04` são os anos finais). A distorção muda em 2019 (`TDI_*` para `*_CAT_0`). Tudo é resolvido por de-paras no YAML.
- **Planilhas com cabeçalho enfeitado.** As planilhas do INEP têm título, notas e rótulos em dois níveis antes da linha de nomes técnicos; a ingestão procura essa linha.
- **IDEB por edição.** F3 traz todas as edições em colunas (`VL_OBSERVADO_2005` ... `_2025`); só entram as edições do período (2023 e 2025).
- **Ano do rendimento.** O ano no nome do arquivo de F2 é o ano letivo avaliado, coletado no Censo seguinte. Isso foi conferido: as taxas de aprovação do arquivo de 2021 coincidem com as do IDEB 2021 em 96 de 96 casos em São Carlos.
- **População.** O SIDRA devolve a idade como texto (`Menos de 1 ano`, `12 anos`), mistura totais e grupos (`0 a 4 anos`) e só tem 2022. O extrator pede a tabela em lotes de 100 municípios.
- **Certificado do INEP.** O servidor `download.inep.gov.br` não envia o certificado intermediário da RNP. O extrator soma `config/rnp.pem` ao repositório de certificados do `certifi`, e a verificação TLS continua ligada.
- **Docentes antes de 2022.** O INEP republicou as contagens de docentes de 2007 a 2021, que tinham um deslocamento de linhas; o extrator baixa sempre o pacote atual, já corrigido.

## Fontes avaliadas e não usadas

Os microdados do SAEB mascaram escola e município (só a UF é real), então o desempenho por escola vem do IDEB. Os dados por aluno da SEDUC-SP cobrem só a rede estadual e trazem quase-identificadores (nascimento, escola, CEP). A Base dos Dados, um espelho tratado, só serviu para conferência.

# O modelo dimensional

## As cinco estrelas

| # | Tabela de fatos | Fato | Grão | Dimensões | Fonte |
|---|---|---|---|---|---|
| 1 | `atendimentoEscolar` | atendimento de alunos numa etapa, por uma escola, num ano | escola × etapa × ano | tempo, escola, localizacao, etapa, infraestrutura | F1 e F2 |
| 2 | `desempenhoEscolar` | resultado de uma escola numa etapa, numa edição do IDEB | escola × etapa × edição | tempo, escola, localizacao, etapa, infraestrutura | F3 |
| 3 | `formacaoDocente` | distribuição das docências por grupo de adequação | escola × etapa × grupo × ano | tempo, escola, localizacao, etapa, grupoAdequacao | F2 (AFD) |
| 4 | `populacao` | residência de pessoas de uma idade num município | município × idade × ano do Censo Demográfico | tempo, localizacao, faixaEtaria | F4 |
| 5 | `infraestruturaEscola` | condições físicas de uma escola num ano | escola × ano | tempo, escola, localizacao, infraestrutura | F1 |

Em cada tabela de fatos, a chave primária é a combinação das chaves estrangeiras.

**Por que o grão é a escola.** Os microdados não trazem aluno, turma nem docente; a etapa é o nível mais fino publicado de forma uniforme no período, porque a matrícula por série só existe de 2023 em diante.

**Por que cinco estrelas, e não uma ou oito.** Na 1ª entrega, matrícula, rendimento e distorção eram estrelas separadas. Eles têm as mesmas dimensões e o mesmo grão, então foram fundidos em `atendimentoEscolar`: medidas no mesmo grão pertencem à mesma tabela de fatos, e a matrícula, que é o peso das taxas, fica na mesma linha delas. As outras quatro ficaram separadas por motivos de grão ou de dimensão:

- **IDEB:** é bienal, vem de outro processo (o SAEB) e só existe para três etapas;
- **AFD:** o grão é mais fino (uma linha por grupo de adequação);
- **infraestrutura da escola:** o grão é mais grosso (sem etapa), e dividir salas por etapa exigiria um rateio arbitrário;
- **população:** não tem escola nem etapa.

## Medidas

| Tabela de fatos | Medida | Classe | Agregação |
|---|---|---|---|
| `atendimentoEscolar` | `qtMatriculas`, `qtTurmas` | aditiva | soma |
| | `qtDocentes` | semiaditiva | soma entre escolas dentro de uma etapa; não entre etapas nem no tempo |
| | `taxaAprovacao`, `taxaReprovacao`, `taxaAbandono`, `taxaDistorcao` | não aditiva | média ponderada por `qtMatriculas` da mesma linha |
| `desempenhoEscolar` | `notaMatematica`, `notaPortugues`, `notaPadronizada`, `indicadorRendimento`, `ideb` | não aditiva | média ponderada por `qtMatriculas` de `atendimentoEscolar` |
| `formacaoDocente` | `pcDocencias` | não aditiva | média ponderada por `qtTurmas`; dentro da escola, os cinco grupos somam 100% |
| `populacao` | `qtPessoas` | semiaditiva | soma entre idades e municípios; não no tempo |
| `infraestruturaEscola` | `qtSalasUtilizadas`, `qtEquipDvd`, `qtEquipSom`, `qtEquipTv`, `qtEquipMultimidia` | semiaditiva | soma entre escolas; não no tempo |

Dois cuidados que a banca pode perguntar:

- **IDEB médio é aproximação.** O INEP calcula o IDEB de uma rede a partir das notas e da aprovação da rede inteira; a média de N × P entre escolas não é o produto das médias. O valor por escola é o oficial.
- **`pcDocencias` usa turmas como peso.** O número de docências (professor × disciplina × turma) não é publicado; as turmas o aproximam.

Não há dados esparsos: matrícula zero ou nula e células `--` ou `ND` não geram linha de fato.

## As sete dimensões

| Dimensão | Atributos (PK primeiro) | Hierarquia | Fonte |
|---|---|---|---|
| `tempo` | chaveTempo, data, dia, mes, trimestre, semestre, ano, fase | data ≺ mes ≺ trimestre ≺ semestre ≺ ano ≺ fase | gerada |
| `escola` (SCD 2) | chaveEscola, coEntidade, nomeEscola, zona, dependencia, esfera | escola ≺ dependencia ≺ esfera | F1 |
| `localizacao` | chaveLocalizacao, codMunicipio, municipio, uf, regiao, pais | municipio ≺ uf ≺ regiao ≺ pais | F4 |
| `etapa` | chaveEtapa, etapaDetalhada, nivel, faixaEtariaReferencia | etapaDetalhada ≺ nivel | de-para |
| `infraestrutura` (bugiganga) | chaveInfraestrutura e os 10 indicadores `tem*` | — | F1 |
| `grupoAdequacao` | chaveGrupoAdequacao, grupo, descricao | — | Nota Técnica INEP 020/2014 |
| `faixaEtaria` | chaveFaixaEtaria, idade, faixaEscolar, etapaReferencia | idade ≺ faixaEscolar | F4 |

A notação `a ≺ b` significa que `a` é mais detalhado que `b`.

Detalhes de cada uma:

- **`tempo`** é um calendário diário, sem depender das fontes. `fase` marca pré-pandemia (até 2019), pandemia (2020 e 2021) e pós-pandemia (2022 em diante). Com 2022 a 2025, são 1.461 dias.
- **`escola`** traz o cadastro. A geografia **não** fica na escola: o município de cada escola em cada ano vai para `chaveLocalizacao` no fato. `esfera` (Pública ou Privada) é derivada de `dependencia`.
- **`localizacao`** traz todos os 5.571 municípios da API do IBGE, mesmo com o recorte em SP. `pais` é constante.
- **`etapa`** tem sete linhas fixas:

| etapaDetalhada | nivel | faixaEtariaReferencia |
|---|---|---|
| Creche | Educação infantil | 0-3 |
| Pré-escola | Educação infantil | 4-5 |
| Anos iniciais | Ensino fundamental | 6-10 |
| Anos finais | Ensino fundamental | 11-14 |
| Ensino médio | Ensino médio | 15-17 |
| EJA fundamental | EJA | — |
| EJA médio | EJA | — |

- **`grupoAdequacao`** tem os cinco grupos do AFD: (1) licenciatura na disciplina, ou bacharelado com complementação pedagógica; (2) bacharelado na disciplina, sem complementação; (3) licenciatura em outra área; (4) outra formação superior; (5) sem superior completo. O grupo 1 é a formação adequada.
- **`faixaEtaria`** tem as idades de 0 a 17. `faixaEscolar` agrupa as idades nas faixas das etapas e liga cada idade à etapa pelo mesmo valor de `etapa.faixaEtariaReferencia`; `etapaReferencia` guarda o nome da etapa.

## A constelação

As cinco estrelas formam uma constelação com sete dimensões, cinco delas compartilhadas:

| Dimensão | Estrelas |
|---|---|
| `tempo`, `localizacao` | todas (1 a 5) |
| `escola` | 1, 2, 3 e 5 |
| `etapa` | 1, 2 e 3 |
| `infraestrutura` | 1, 2 e 5 |
| `grupoAdequacao` | 3 |
| `faixaEtaria` | 4 |

A constelação foi projetada a partir das consultas: para cada par de estrelas comparado, verificou-se qual dimensão em comum as liga e em qual grão. Três mudanças em relação à 1ª entrega tornaram isso possível:

1. **`tempo` única, no nível de dia.** Antes havia um tipo de ano por fonte. Agora cada fato aponta para a data de referência do seu ano.
2. **Geografia só em `localizacao`.** Antes, a população só se juntava à matrícula comparando atributos de duas dimensões diferentes. Com `localizacao` compartilhada, a junção é pela chave da mesma dimensão.
3. **`infraestrutura` compartilhada pelas estrelas 1, 2 e 5.** A combinação de indicadores depende só de escola e ano, então a mesma chave vale para o atendimento, o desempenho e as salas. Com isso, a Q8 compara IDEB e abandono pelo mesmo perfil.

Também há escolhas que **não** foram feitas, com motivo: `tempo` com vários papéis (cada fato tem um único evento temporal); uma dimensão comum para etapa e faixa etária (são conceitos de grãos diferentes; a ligação é pelo atributo `faixaEtariaReferencia`, só na Q6); e tabelas agregadas de UF e país (o *roll-up* em `localizacao` já produz esses níveis, e tabelas à parte poderiam divergir).

## O tempo como conflito semântico

O mesmo número de ano significa coisas diferentes em cada fonte: retrato de maio (F1), ano letivo (F2), edição bienal (F3) e Censo Demográfico (F4). A solução:

| Fato | Data em `tempo` |
|---|---|
| Censo do ano *t* (F1) | data de referência do Censo *t*: última quarta-feira de maio (substituível em `datas_referencia_censo`) |
| Taxas do ano letivo *t* (F2) | a mesma data do Censo *t* |
| Edição *t* do IDEB (F3) | a mesma data do Censo *t* |
| População (F4) | 31/07/2022 |

As taxas do ano letivo *t* ficam na linha do Censo *t*, ao lado da matrícula de maio que é o peso delas. A limitação é que a taxa usa a situação do aluno no fim do ano, e o peso, a matrícula de maio. Como a matrícula de 2022 (25/05) e a população de 2022 (31/07) apontam para datas diferentes, a Q6 as compara pelo atributo `tempo.ano`.

# Integração: as regras T1 a T5

Os passos T1 a T3 gravam a silver, no grão de cada fonte; T4 e T5 gravam a gold. O código está em `src/censo_dw/c02_silver/` e `src/censo_dw/c03_gold/`.

## T1: limpeza (`c02_silver/limpeza.py`)

| Antes | Depois | Função |
|---|---|---|
| `--`, `***`, `ND`, `-`, 88888 | nulo | `numero` (marcas em `nulos` e `codigos_nulos` do YAML) |
| `95,3` | 95.3 | `numero` |
| `E E  PROF  JOAO` | `E E PROF JOAO` (maiúsculas, espaços únicos) | `normalizar_nome` |
| `Menos de 1 ano`, `12 anos` | 0, 12 | `idade_sidra` |
| `0 a 4 anos`, `Total`, meses | descartados | `linhas_sidra` |
| títulos e rodapés de planilhas | descartados (linha sem código de escola numérico) | `codigo_escola` |
| `TP_DEPENDENCIA` 1–4 | Federal, Estadual, Municipal, Privada | `mapear` |

`limpar_escola` monta a tabela `censo_escola` (escola × ano) com nome, zona, dependência, esfera, os dez indicadores de infraestrutura como booleanos (nulo = não informado), salas e equipamentos.

## T2: integração (`c02_silver/integracao.py`)

**Conflitos de nome.** A escola é `CO_ENTIDADE` em F1 e F2 (ou `PK_COD_ENTIDADE` em planilhas antigas) e `ID_ESCOLA` em F3; todas viram `coEntidade`. O município é `CO_MUNICIPIO` em F1 e o código do SIDRA em F4; ambos viram `codMunicipio`.

**Conflitos de valor.** Dependência e zona vêm em código em F1 e em texto em F2 e F3: **F1 prevalece**, e a dimensão `escola` vem só de F1. Nomes geográficos vêm de F1 e de F4: **F4 prevalece**.

**Conflitos de layout.** `juntar_tabelas_f1` reconstrói o layout de 2025 juntando as tabelas por `CO_ENTIDADE`; `selecionar_colunas` avisa colunas ausentes e as preenche com nulo; os de-paras do YAML resolvem os nomes técnicos de F2 por ano. Uma planilha sem nenhuma coluna conhecida gera erro, pedindo para atualizar o YAML.

**Recorte.** `recortar_f1` mantém só as UFs e municípios do recorte. F2 e F3 cobrem o país inteiro na silver; elas são recortadas na gold, quando `ligar_ao_censo` liga cada linha à escola do Censo do mesmo ano. Escolas fora do recorte são ignoradas; escolas do recorte sem registro no Censo do ano são descartadas, com aviso.

## T3: despivotagem (`c02_silver/despivotagem.py`)

As fontes publicam no formato "largo": uma coluna por etapa, por grupo ou por edição. O modelo precisa do formato "longo": uma linha por etapa. `despivotar` faz isso de forma genérica.

| Origem | Colunas (antes) | Linhas (depois) | Função |
|---|---|---|---|
| F1 | `QT_MAT_FUND_AF`, `QT_TUR_FUND_AF`, `QT_DOC_FUND_AF`... | (escola, etapa, ano) com matrículas, turmas e docentes | `f1_por_etapa` |
| F2 rendimento e distorção | uma coluna por medida e etapa (`1_CAT_FUN_AF`) | (escola, etapa, ano) com as quatro taxas | `taxas_por_etapa` |
| F2 AFD | `FUN_AF_CAT_1` ... `_5` | (escola, etapa, grupo, ano) | `afd_longo` |
| F3 | `VL_OBSERVADO_2023`, `VL_NOTA_MATEMATICA_2023`... | (escola, etapa, edição) | `ideb_por_edicao` |

Exemplo, para uma escola em F1:

```text
antes:  CO_ENTIDADE=35000001  QT_MAT_FUND_AI=320  QT_MAT_FUND_AF=280  QT_MAT_MED=0
depois: (35000001, Anos iniciais, 2025, 320)
        (35000001, Anos finais,   2025, 280)        -- matrícula zero não gera linha
```

A formação docente da educação infantil (`INF_CAT_*`) fica fora, porque não separa creche e pré-escola.

## T4: dimensões (`c03_gold/dimensoes.py`)

- `dim_tempo` gera o calendário e devolve também o mapa ano → chave da data do Censo e a chave de 31/07/2022.
- `dim_etapa`, `dim_faixa_etaria` e `dim_grupo_adequacao` geram as linhas fixas a partir do YAML.
- `dim_localizacao` numera os municípios do IBGE por `codMunicipio`.
- `dim_infraestrutura` monta uma assinatura de dez caracteres (S, N ou ? por indicador), cria uma linha por assinatura distinta e devolve a chave de cada (escola, ano).
- `dim_escola` implementa o SCD tipo 2: para cada escola, ordena os anos, compara a assinatura (nome, zona, dependência, esfera) com a do ano anterior (`lag`) e numera as versões com uma soma acumulada. Cada mudança vira uma nova linha; cada (escola, ano) recebe a chave da sua versão.

```python
anterior = F.lag("_assin").over(w)
e = e.withColumn("_mudou", (anterior.isNull() | (anterior != F.col("_assin"))).cast("int"))
e = e.withColumn("_versao", F.sum("_mudou").over(w.rowsBetween(Window.unboundedPreceding, 0)))
```

- `chave_artificial` numera com `row_number` sobre colunas estáveis, e por isso as chaves se repetem a cada execução.

## T5: fatos (`c03_gold/fatos.py`)

`chaves_escola_ano` monta, para cada (escola, ano) do Censo, a versão da escola, a chave do município e a chave de infraestrutura. Escolas cujo município não está na lista do IBGE são descartadas, com aviso. Depois:

- `fato_atendimento` junta as etapas de F1 às taxas de F2 da mesma escola, etapa e ano (junção à esquerda: nas etapas sem rendimento, como creche e EJA, as taxas ficam nulas) e troca os códigos pelas chaves. Taxas sem matrícula correspondente são descartadas, com aviso.
- `fato_desempenho` e `fato_formacao` ligam F3 e o AFD ao Censo com `ligar_ao_censo`.
- `fato_infraestrutura_escola` só inclui escolas com matrícula no ano.
- `fato_populacao` liga a população ao município, à idade e à chave de 31/07/2022.

A gold é gravada em Parquet e exportada em um CSV por tabela (`c03_gold/saida.py`), no formato que o `\copy` do PostgreSQL lê. Os totais de conferência (`conferenciaMatriculas` e `conferenciaPopulacao`) vão junto, fora do esquema estrela.

# Arquitetura e pipeline

## Camadas e passos

```text
Fontes: INEP (F1, F2, F3) e IBGE (F4)
   │  01_extrair      E1   download com TLS verificado
   ▼
01_BRONZE  arquivos/  como publicados;  tabelas/  02_bronze (E2): Parquet, tudo texto
   │  03_silver       T1–T3   limpeza, integração, despivotagem
   ▼
02_SILVER  tabelas limpas no grão da fonte
   │  04_gold         T4–T5   dimensões, chaves artificiais e fatos
   ▼
03_GOLD    parquet/ e csv/ (um CSV por tabela)
   │  05_carregar     C1   psql \copy numa transação
   ▼
SERVING    PostgreSQL (censo_dw), com PK, FK e restrições de domínio
   │  06_validar      C2   src/sql/04_validar.sql
   │  07_consultas         Q1 a Q8: CSVs, gráficos e apêndice do relatório
   ▼
Analista e gestor: resultados/, figuras do relatório, painel Dash
```

| Camada | Pasta | Passos | Regra |
|---|---|---|---|
| Bronze | `data/01_bronze/` | E1, E2 | nunca editar; tudo é refeito a partir daqui |
| Silver | `data/02_silver/` | T1, T2, T3 | tipos corretos, nulos explícitos, rótulos canônicos, grão da fonte |
| Gold | `data/03_gold/` | T4, T5 | chaves artificiais, grão único por fato, chaves estrangeiras íntegras |
| Serving | PostgreSQL | C1, C2, consultas | só recebe a gold; recarregado por inteiro |

**E1** baixa os pacotes anuais de F1, as planilhas de F2, os arquivos do IDEB 2025 (que trazem todas as edições) e, de F4, os municípios e a população em lotes de 100 municípios. Downloads interrompidos são refeitos com espera crescente; uma fonte que falha não interrompe as demais. **E2** grava cada arquivo em Parquet com as colunas como texto, sem alterar valores, de forma incremental (só reconverte o que mudou; `--forcar` refaz tudo).

## Por que estas tecnologias

- **Apache Spark (PySpark)** faz bronze → silver → gold, em modo local por padrão; para um cluster, basta definir `SPARK_MASTER`.
- **Parquet** em todas as camadas do *lake*. Não há Delta Lake: as cargas são completas, sem atualização parcial, e transações e versões não pagariam a dependência.
- **pandas** só lê as planilhas XLSX (o Spark não lê Excel sem pacotes extras) e faz os gráficos.
- **PostgreSQL** no serving, porque tem `ROLLUP`, `GROUPING` e `FILTER`, que as consultas usam, e restrições (PK, FK, `CHECK`) que fazem parte da validação. A carga usa `psql \copy`, sem driver Python.
- **Dash e Plotly** no painel.

## O modelo C4

O relatório desenha o pipeline no nível de **contêineres** do modelo C4: o Extrator (Python, `requests`) grava a bronze; o processamento (Spark) grava bronze, silver e gold; o `psql` carrega o data warehouse e roda a validação; a análise (pandas, matplotlib) executa as consultas e gera tabelas e gráficos; e o painel (Dash) executa o mesmo SQL sobre uma cópia do DW, só para leitura, em contêineres Docker.

## Idempotência

Cada passo lê só a camada anterior e grava a sua por inteiro (`overwrite`). A carga esvazia e recarrega tudo numa transação. Por isso qualquer passo pode ser repetido isoladamente, quantas vezes for preciso, com o mesmo resultado.

## Recorte territorial

O recorte fica em `config/pipeline.yaml`:

```yaml
periodo:
  anos: [2022, 2025]   # intervalo fechado
recorte:
  ufs: [35]            # códigos IBGE; lista vazia = Brasil inteiro
  municipios: []       # vazio = todos os municípios das UFs
```

| Camada | Efeito do recorte |
|---|---|
| bronze | F1 a F3 chegam com o país inteiro; o SIDRA é pedido só para as UFs do recorte |
| silver | F1 e a população ficam só no recorte; F2 e F3 cobrem o país inteiro |
| gold | F2 e F3 ficam só com as escolas do recorte, na ligação ao Censo; `localizacao` traz todos os municípios do país |

As consultas têm o recorte em variáveis do `psql` (`cod_municipio`, `uf`, `ano`), com o padrão do relatório: São Carlos, SP e o último ano.

## O que vai para o git

Vão o código, o SQL, a configuração, os testes, a documentação, o relatório e as figuras. Não vão os dados (`data/`) nem os resultados (`resultados/`), por causa da licença CC BY-ND do INEP e do volume. O gerador de dados sintéticos (`tests/sinteticos.py`) recusa gravar na pasta `data/`, para que dados falsos nunca se misturem aos reais.

# Mapa do código

## Estrutura

```text
config/pipeline.yaml   período, recorte, URLs, de-paras, datas (+ rnp.pem)
src/pipeline/          01_extrair ... 07_consultas: um script fino por passo
src/sql/               01_criar_tabelas, 02_carregar, 03_consultas, 04_validar
src/censo_dw/          o pacote com a lógica: c01_bronze ... c05_qualidade, utils
src/painel/            app Dash separado (não importa censo_dw)
tests/unit/            espelha src/censo_dw; tests/integracao/: camadas e PostgreSQL
```

As camadas do pacote têm o prefixo `c` (de camada) porque um nome de módulo Python não pode começar com dígito: `from censo_dw.c02_silver import limpeza`.

## Entrada: `cli.py` e os scripts

Cada script de `src/pipeline/` só chama `censo_dw.cli.main` com o nome do passo. `main` lê os argumentos (`--anos`, `--banco`, `--fontes`, `--forcar`...), carrega a configuração e despacha:

| Passo | O que chama |
|---|---|
| `extrair` | `c01_bronze.extracao_inep.extrair_f1/f2/f3` e `extracao_ibge.extrair_f4`, com o `utils.http.Cliente` |
| `bronze` | `c01_bronze.ingestao.executar` |
| `silver` | `c02_silver.executar` |
| `gold` | `c03_gold.executar` |
| `banco` | cria o banco e roda `01_criar_tabelas.sql` (recria as tabelas; fica fora de `tudo`) |
| `carregar` | `c04_serving.carga.executar` |
| `validar` | `c05_qualidade.validacao.executar`; termina com código 1 se alguma verificação achar problema |
| `consultas` | `c04_serving.consultas.executar` |
| `tudo` | todos os passos acima, menos `banco`, na ordem do Makefile |

A sessão Spark é criada uma vez (`censo_dw/spark.py`) e reaproveitada entre bronze, silver e gold.

## `config.py`

A classe `Config` lê o YAML e expõe tudo que muda por ano ou por fonte: caminhos das camadas, URLs (`url_f1`, `url_f2` com exceções por ano), de-paras (`etapas_f1`, `rendimento`, `distorcao`, `etapas_afd`), códigos de dependência e zona, indicadores de infraestrutura, etapas, grupos de adequação, marcas de nulo e datas de referência (`data_referencia_censo`, `data_censo_demografico`). `carregar` aceita sobrescrever anos, pasta de dados e recorte, o que os testes usam.

## `utils/`

- `http.py`: `bundle_tls` junta o `certifi` com `config/rnp.pem`; `Cliente.baixar` e `Cliente.obter_json` fazem as chamadas com novas tentativas e espera crescente.
- `banco.py`: chama o `psql` (sem driver Python). `blocos` divide um arquivo SQL em blocos rotulados; `consultar` devolve um DataFrame; `tem_tabela`, `existe` e `criar` cuidam do banco.

## `c01_bronze/`

- `extracao_inep.py`: `extrair_f1` baixa o ZIP do ano e extrai só as tabelas usadas (`extrair_do_zip`); `extrair_f2` baixa as planilhas de rendimento, distorção e AFD; `extrair_f3`, os arquivos do IDEB.
- `extracao_ibge.py`: `extrair_f4` baixa os municípios e a população, por UF do recorte, em lotes.
- `ingestao.py`: `ingerir_f1` a `ingerir_f4` gravam cada arquivo em Parquet; `planilha_para_parquet` acha o cabeçalho técnico das planilhas; `nomes_validos` limpa nomes de colunas que o Parquet não aceita; `atualizado` decide se precisa reconverter.

## `c02_silver/`

- `__init__.py`: `executar` lê F1 (`ler_f1`, já recortado e com as tabelas de 2025 juntadas), grava `censo_escola` e `censo_etapa`, as taxas (`_taxas`), o AFD (`_afd`), o IDEB (`_ideb`), os municípios e a população, e as duas tabelas de conferência (`conferencia_matriculas` e `conferencia_populacao`).
- `limpeza.py`, `integracao.py` e `despivotagem.py`: as regras T1, T2 e T3 descritas acima.

## `c03_gold/`

- `__init__.py`: `executar` gera as sete dimensões (T4), as cinco tabelas de fatos (T5) e as conferências, gravando cada uma em Parquet e em CSV.
- `dimensoes.py`, `fatos.py` e `saida.py`: T4, T5 e a exportação em CSV.

## `c04_serving/`

- `carga.py`: cria o banco e as tabelas se faltarem e roda `02_carregar.sql`.
- `consultas.py`: executa cada bloco Qx de `03_consultas.sql`, grava `resultados/<Qx>.csv`, gera os gráficos em `docs/relatorio/02/figuras/<Qx>.png` e o apêndice do relatório em `docs/relatorio/02/consultas/` (`<Qx>.sql` e `<Qx>.tex`). As funções `titulo_*` calculam o título-conclusão de cada gráfico a partir do resultado; `tabela_latex` e `sql_por_consulta` produzem o apêndice.

## `c05_qualidade/`

- `validacao.py`: executa os blocos `[verificacao]` e `[relatorio]` de `04_validar.sql` e devolve as verificações que encontraram problema.

## Os arquivos SQL

| Arquivo | Conteúdo |
|---|---|
| `01_criar_tabelas.sql` | DDL das dimensões e fatos, com PK, FK e `CHECK` (taxas entre 0 e 100, matrícula positiva), e o esquema `conferencia` |
| `02_carregar.sql` | `TRUNCATE` e `\copy` das dimensões, dos fatos e das conferências, numa transação; `ANALYZE` no fim |
| `03_consultas.sql` | Q1a a Q8, um bloco por consulta, com o recorte em variáveis do `psql` |
| `04_validar.sql` | as seis verificações e os relatórios do C2 |

# Carga, validação e qualidade

## C1: carga

`02_carregar.sql` abre uma transação, esvazia todas as tabelas (`TRUNCATE`), carrega primeiro as dimensões e depois os fatos (para que as chaves estrangeiras existam), e por fim os totais de conferência. Se qualquer linha violar uma restrição, a transação inteira é desfeita e o banco fica como estava.

## C2: validação

Cada bloco `[verificacao]` de `04_validar.sql` deve voltar vazio; cada linha devolvida é um problema.

| Verificação | O que pega |
|---|---|
| `versao_unica_da_escola_por_ano` | um fato apontando para duas versões da mesma escola no mesmo ano (erro no SCD) |
| `taxas_fora_das_etapas_com_rendimento` | taxa em creche, pré-escola ou EJA |
| `rendimento_nao_soma_100` | aprovação + reprovação + abandono diferente de 100% (tolerância de 1 ponto) |
| `grupos_de_formacao_nao_somam_100` | os cinco grupos do AFD diferentes de 100% |
| `matriculas_diferem_dos_totais_de_F1` | soma do DW por município, ano e nível diferente de `QT_MAT_INF` e `QT_MAT_FUND`, publicados no próprio F1 |
| `populacao_difere_dos_grupos_do_SIDRA` | idades simples somadas diferentes dos grupos 0–4, 5–9 e 10–14 do SIDRA |

As duas últimas são as mais fortes: comparam o resultado de todo o ETL (extração, limpeza, despivotagem, chaves) com totais que a própria fonte publica e que o ETL não usa para montar os fatos. Os blocos `[relatorio]` mostram linhas por tabela, a cobertura das taxas e do IDEB e os números de São Carlos levantados na 1ª entrega.

**Na carga atual, as seis verificações voltaram vazias.** As taxas estão em cerca de 98% das linhas das etapas com rendimento. Em São Carlos, as matrículas do fundamental em 2024 (28.258) e a população de 0 a 3 anos (10.626) coincidem com os valores da 1ª entrega.

# As consultas Q1 a Q8

Todas estão em `src/sql/03_consultas.sql`. O recorte é dado por variáveis do `psql` no topo do arquivo; sem elas, vale o do relatório:

```sql
\if :{?cod_municipio}
\else
  \set cod_municipio 3548906   -- São Carlos
\endif
\if :{?uf}
\else
  \set uf SP
\endif
\if :{?ano}
\else
  \set ano NULL                -- NULL = último ano carregado
\endif
```

Para outro recorte: `psql -d censo_dw -v cod_municipio=3550308 -v ano=2023 -f src/sql/03_consultas.sql`. As consultas de retrato escolhem o ano com uma CTE `ref` que usa o ano pedido ou, sem ele, o último carregado.

Os gráficos seguem três regras de *storytelling* com dados, comuns ao relatório, aos slides e ao painel: o **título afirma a conclusão** e é calculado do resultado (nunca escrito à mão); o que o título destaca fica em **roxo** e o contexto em **cinza**; e **cada rede tem cor fixa** (estadual azul, municipal laranja, privada verde, federal amarelo).

## Q1: matrículas no território (*drill-down* e *roll-up*)

**Pergunta.** Quantas matrículas cada nível e etapa tem, e como o município se compara à UF? **Decisão:** P1.

**Q1a** é *roll-up* em `localizacao`: `ROLLUP (l.uf, (l.codMunicipio, l.municipio))` gera numa consulta só as linhas do município, da UF e do total carregado. `GROUPING()` diz em que nível cada linha está, e o `HAVING` mantém só o município escolhido, a sua UF e o total:

```sql
CASE WHEN GROUPING(l.uf) = 1        THEN 'Total carregado'
     WHEN GROUPING(l.municipio) = 1 THEN l.uf
     ELSE l.municipio END AS territorio
...
GROUP BY t.ano, e.nivel, ROLLUP (l.uf, (l.codMunicipio, l.municipio))
```

Com só SP carregado, o topo aparece como "Total carregado"; com o país inteiro, seria o Brasil.

**Q1b** é *drill-down* em `etapa`: `ROLLUP (e.nivel, e.etapaDetalhada)` dá as etapas, o subtotal de cada nível e o total. A ordenação usa `chaveEtapa` para seguir a ordem escolar.

**Resultado, São Carlos, 2025.** 49.004 matrículas: 28.574 no fundamental (58%), 11.279 na educação infantil, 8.630 no médio e 521 na EJA.

![Q1a: matrículas por nível e território.](../relatorio/02/figuras/Q1a.png){width=90%}

## Q2: abandono e distorção por rede (*roll-up*)

**Pergunta.** Em que rede o fluxo dos anos finais do município está pior que o do estado? **Decisão:** P4.

É *roll-up* de escola para município e UF. A CTE `base` filtra os anos finais; `niveis` empilha as linhas do município e as da UF com `UNION ALL`; e a agregação faz a média ponderada só com as linhas em que a taxa não é nula:

```sql
ROUND(SUM(taxaAbandono * qtMatriculas) FILTER (WHERE taxaAbandono IS NOT NULL)
    / NULLIF(SUM(qtMatriculas) FILTER (WHERE taxaAbandono IS NOT NULL), 0), 2) AS abandono
```

O `FILTER` garante que numerador e denominador venham das mesmas escolas; o `NULLIF` evita divisão por zero.

**Título.** Fala da distorção da rede municipal: se cai ou sobe e se fica abaixo ou acima da média do estado, e desde quando fica acima.

**Resultado.** Na rede municipal, a distorção dos anos finais caiu de 11,0% (2023) para 7,7% (2025), mas está acima da do estado (7,1%) desde 2023. A rede municipal tem só duas escolas nessa etapa, e a EMEB Profa. Dalila Galli (12,1%) puxa a média. Na rede estadual, São Carlos fica abaixo do estado (5,5% contra 7,0%).

![Q2: distorção e abandono nos anos finais, município e UF.](../relatorio/02/figuras/Q2.png){width=90%}

## Q3: turmas e professores (*slice and dice*)

**Pergunta.** Como variam turmas e vínculos de professores nas redes públicas? **Decisão:** P3.

É *slice and dice*: *slice* em `localizacao` (São Carlos) e *dice* em etapa (anos finais e médio), rede (estadual e municipal) e tempo, sem mudar o nível de agregação. `qtDocentes` é somada só dentro de cada etapa, porque é semiaditiva.

**Resultado.** Na rede estadual, de 2022 a 2025, os vínculos de professores caíram 24% nos anos finais (818 para 621) e no médio (750 para 572); as turmas caíram 1% e 10%. A queda, concentrada em 2023, pode ser mudança de registro; antes de concluir que faltam professores, convém conferir com a Diretoria de Ensino.

![Q3: vínculos de professores e turmas da rede estadual.](../relatorio/02/figuras/Q3.png){width=90%}

## Q4: participação das redes (*pivot*)

**Pergunta.** Que rede atende cada etapa? **Decisão:** P2.

É *pivot*: os mesmos dados em duas orientações. **Q4a** põe as etapas nas linhas e as redes nas colunas, com uma coluna por rede feita com `SUM(...) FILTER (WHERE es.dependencia = 'Municipal')`. **Q4b** gira: redes nas linhas e anos nas colunas (de 2015 a 2025, porque o SQL precisa de colunas fixas; as sem dados saem do gráfico).

**Título.** Cita, por etapa, a rede com mais da metade das matrículas; a EJA fica fora.

**Resultado, 2025.** O município tem 64% da creche e 79% da pré-escola; o estado, 66% dos anos finais e 70% do médio. Nos anos iniciais, município e estado dividem o atendimento.

![Q4a: participação de cada rede nas matrículas por etapa.](../relatorio/02/figuras/Q4a.png){width=90%}

## Q5: escolas prioritárias (*drill-across*, estrelas 1, 2 e 3)

**Pergunta.** Que escolas de anos finais apoiar primeiro? **Decisão:** P5.

É *drill-across* de três estrelas. Cada uma vira uma CTE no grão comum escola × etapa × ano: `fluxo` (abandono, distorção e matrícula, da estrela 1), `desempenho` (IDEB, da 2) e `formacao` (percentual de docências fora do grupo 1, da 3). Os resultados são juntados pelas chaves das dimensões compartilhadas:

```sql
FROM desempenho d
JOIN fluxo fl    USING (chaveTempo, chaveEscola, chaveEtapa)
JOIN formacao fo USING (chaveTempo, chaveEscola, chaveEtapa)
```

A edição é a última do IDEB que tem formação docente no mesmo ano. A CTE `ref` é `MATERIALIZED`: sem isso, o PostgreSQL recalculava o máximo a cada linha, e a consulta levava 64 s na cidade de São Paulo.

**Regra das prioritárias.** Uma escola é prioritária se tem IDEB abaixo da mediana **e** abandono acima da mediana das escolas do município. São Carlos tem 21 escolas de anos finais com as quatro medidas; as medianas são IDEB 5,7 e abandono 0,2%.

**Resultado.** Cinco escolas, todas estaduais: Prof. Marivaldo Carlos Degan (IDEB 4,3; abandono 4,3%), Prof. Gabriel Felix do Amaral, Prof. Joao Batista Gasparin, Prof. Ary Pinto das Neves e Prof. Bento da Silva Cesar.

![Q5: IDEB × abandono por escola; prioritárias em roxo.](../relatorio/02/figuras/Q5.png){width=90%}

## Q6: taxa de escolarização bruta (*drill-across*, estrelas 1 e 4)

**Pergunta.** As matrículas cobrem a população na idade de cada etapa? **Decisão:** P1.

É *drill-across* entre matrícula (estrela 1) e população (estrela 4). Cada estrela é agregada em separado por município e faixa de idade em 2022 (`mat` e `pop`) e as duas são juntadas por `chaveLocalizacao` e pela faixa. A etapa se liga à faixa por `etapa.faixaEtariaReferencia = faixaEtaria.faixaEscolar`. A razão é calculada depois das somas:

```sql
ROUND(100.0 * mat.matriculas / NULLIF(pop.pessoas, 0), 1) AS taxa_escolarizacao_bruta
```

A taxa é **bruta**: conta todas as matrículas da etapa, inclusive de alunos fora da idade ou de outros municípios, e por isso pode passar de 100%.

**Resultado, São Carlos, 2022.** Creche 57,3% (6.084 matrículas para 10.626 crianças); pré-escola 90,9% (553 matrículas a menos que crianças de 4 e 5 anos, numa etapa obrigatória); anos iniciais, finais e médio entre 105% e 106%. A creche (57,3%) — embora superasse os 50% do plano 2014–2024 — fica abaixo dos 60% da Meta 1.a do PNE 2026–2036 (Lei nº 15.388/2026), que a taxa bruta só aproxima, porque a meta mede crianças atendidas na idade.

![Q6: taxa de escolarização bruta por etapa.](../relatorio/02/figuras/Q6.png){width=90%}

## Q7: turmas e matrículas por sala (*drill-across*, estrelas 1 e 5)

**Pergunta.** Onde faltam salas e equipamentos? **Decisão:** P3 e P6.

É *drill-across* entre atendimento (turmas e matrículas) e infraestrutura da escola (salas e equipamentos multimídia), somados em separado por rede e juntados pelas chaves de `tempo` e `localizacao` e pela rede. Cada razão usa só as escolas que informaram o seu denominador (a CTE `informou`), para numerador e denominador virem do mesmo conjunto de escolas.

**Título.** Redes a menos de 0,05 turma por sala da maior contam como empate e são destacadas juntas. Como uma sala atende mais de um turno, turmas por sala é a leitura principal: o dado mostra ocupação, não falta de sala.

**Resultado, 2025.** As redes estadual e municipal usam 1,5 turma por sala em uso (1,46 e 1,45); a privada, 1,0; a federal, 0,6.

![Q7: turmas e matrículas por sala em uso, por rede.](../relatorio/02/figuras/Q7.png){width=90%}

## Q8: resultados por perfil de infraestrutura (*drill-across* pela bugiganga, estrelas 1 e 2)

**Pergunta.** Escolas com biblioteca e banda larga têm melhores resultados? **Decisão:** P6.

É *drill-across* entre abandono (estrela 1) e IDEB (estrela 2), agregados em separado por perfil (biblioteca × banda larga, atributos da dimensão `infraestrutura`) e rede, e juntados pelo perfil e pela rede. O IDEB é ponderado pelas matrículas da estrela 1. O recorte é a UF inteira, porque São Carlos tem poucas escolas em cada perfil; território, etapa e edição são só filtros.

**Filtro do gráfico.** Perfis com menos de 10 escolas, de banda larga não informada e das redes federal e privada saem do gráfico e ficam só na tabela, para que uma ou duas escolas não pareçam uma tendência.

**Resultado, SP, 2025.** Nas redes municipais, escolas sem banda larga têm IDEB menor (4,84 a 4,94, contra 5,18 a 5,24); na estadual, o IDEB quase não muda entre os perfis (diferença menor que 0,1). É associação, não causa.

![Q8: IDEB e abandono por perfil de infraestrutura, em SP.](../relatorio/02/figuras/Q8.png){width=90%}

## Onde ver o SQL, a tabela e o gráfico de cada consulta

O Apêndice C do relatório traz, para cada consulta, o SQL, a tabela de resultado e o gráfico. Esses arquivos (`docs/relatorio/02/consultas/<Qx>.sql` e `.tex`) são gerados pelo passo `07_consultas`, a partir do mesmo `03_consultas.sql`, e por isso nunca ficam desatualizados.

# Resultados e conclusões para São Carlos

| Pergunta | O que os dados mostram |
|---|---|
| P1 Vagas | 49.004 matrículas em 2025. Em 2022, matrículas equivalentes a 57% das crianças de 0 a 3 anos e a 91% das de 4 e 5: a pré-escola, obrigatória, tem 553 matrículas a menos que crianças na idade |
| P2 Redes | o município tem 64% da creche e 79% da pré-escola; o estado, 66% dos anos finais e 70% do médio |
| P3 Professores e salas | na rede estadual, vínculos docentes −24% de 2022 a 2025, turmas −1% e −10%; redes públicas com 1,5 turma por sala |
| P4 Fluxo | distorção municipal dos anos finais caindo (11,0% para 7,7%), mas acima do estado desde 2023, puxada por uma escola |
| P5 Escolas | 5 escolas estaduais na metade com IDEB mais baixo e na metade com mais abandono |
| P6 Infraestrutura | em SP, nas redes municipais, sem banda larga o IDEB é menor; na estadual, quase não muda |

**Três decisões sustentadas pelos dados:**

1. completar a pré-escola e ampliar a creche;
2. acompanhar a EMEB Profa. Dalila Galli, que puxa a distorção da rede municipal;
3. propor à rede estadual um plano conjunto para as cinco escolas prioritárias.

A mesma base permite comparar cidades parecidas, acompanhar as escolas prioritárias ano a ano, medir as metas do PNE e antecipar a demanda da pré-escola a partir das crianças de 0 a 3 anos.

# O painel interativo

## O que é

Um app Dash em `src/painel/`, separado do pipeline (não importa `censo_dw`). Ele consulta o PostgreSQL ao vivo e mostra as oito análises para o **município e o ano** escolhidos.

![Painel aberto em São Carlos, 2025.](../relatorio/02/figuras/painel.png){width=85%}

## Mesmo SQL do relatório

O painel não tem cópia das consultas. `painel/consultas.py` lê os blocos de `src/sql/03_consultas.sql` e troca as variáveis do `psql` (`:cod_municipio`, `:'uf'`, `:ano`) por parâmetros do psycopg (`%(cod_municipio)s`), com uma expressão regular que preserva os *casts* (`::numeric`). Testes de integração conferem que o app e o `psql` devolvem o mesmo resultado no recorte padrão e em outro recorte.

## Capítulos e regras

Cada consulta vira um capítulo (`painel/capitulos/`), na ordem das perguntas P1 a P6: retrato (Q1), vagas (Q6), quem atende (Q4), professores e turmas (Q3), salas e equipamentos (Q7), atraso e abandono (Q2), escolas prioritárias (Q5) e infraestrutura (Q8). Cada capítulo tem:

| Parte | Regra |
|---|---|
| Rótulo | consulta, tema e recorte, como "Q5 · Escolas prioritárias · São Carlos · anos finais · IDEB 2025" |
| Título | a conclusão em uma frase, calculada dos dados do recorte, com a mesma regra do gráfico do relatório |
| Gráfico | destaca em roxo o que o título afirma; o contexto fica em cinza |
| Decisão | a decisão de gestão que o capítulo apoia |
| Tabela | os mesmos números, para ler sem cor nem mouse |
| Nota | a operação OLAP e as tabelas de fatos envolvidas |

Os títulos não afirmam mais do que os dados sustentam: concordam em número ("1 escola", "nenhuma escola"), tratam diferenças muito pequenas como empate e viram aviso quando faltam dados (por exemplo, sem edição do IDEB até o ano escolhido).

## Interação e segurança

- **Filtros** de município (com busca) e ano, numa barra fixa no topo; o recorte fica na URL (`?municipio=3548906&ano=2024`), para compartilhar uma visão.
- ***Drill-down* na Q1:** clicar num nível de ensino mostra as suas etapas; "Voltar aos níveis" refaz o *roll-up*.
- **Acesso:** no Docker Compose, o app conecta como `painel_leitura`, um papel só com `SELECT`; cada consulta tem limite de 30 s; as senhas ficam em `src/painel/.env`, fora do git; a porta só abre em `localhost`.
- **Como subir:** `make painel` (contêineres, banco próprio `censo_dw_painel`, carregado pelos mesmos scripts de C1) ou `make painel-local` (sem contêiner, contra o banco local).

# Testes

## Estratégia

- **TDD:** cada regra nova começa por um teste que falha, em `tests/unit/<subpacote>/`; só depois vem o código.
- **Transformações testáveis:** toda função Spark recebe a configuração e os DataFrames por parâmetro, sem estado global, e roda com `local[1]` nos testes.
- **Dados sintéticos:** `tests/sinteticos.py` gera arquivos falsos no formato exato de cada fonte (inclusive os códigos de ausência e os layouts de cada ano), para testar o pipeline inteiro sem baixar nada. Ele recusa gravar em `data/`.

## O que é testado

| Pasta | Conteúdo |
|---|---|
| `tests/unit/c01_bronze/` | extração de ZIP, cabeçalho das planilhas, nomes de colunas, ingestão incremental |
| `tests/unit/c02_silver/` | limpeza (nulos, vírgula, idade do SIDRA), integração (layout de 2025, recorte, ligação ao Censo), despivotagem |
| `tests/unit/c03_gold/` | chaves artificiais estáveis, SCD tipo 2, bugiganga, fatos e CSV |
| `tests/unit/c04_serving/` | formatação de números, títulos-conclusão, escolas prioritárias, tabelas e SQL do apêndice |
| `tests/unit/painel/` | capítulos (títulos, destaques, cores fixas, avisos), figuras, app |
| `tests/integracao/` | camadas sobre dados sintéticos; carga, validação e consultas num PostgreSQL de teste; SQL do painel igual ao do `psql` |

A suíte completa tem 173 testes (149 de unidade e 24 de integração).

```bash
make teste            # unidade + camadas, sem banco
make teste-integrado  # inclui carga, validação e consultas no banco censo_dw_teste
```

# Como rodar tudo do zero

**Requisitos:** Python 3.10 ou mais novo; Java 17 ou 21 (para o Spark); PostgreSQL com um usuário que cria bancos; Docker com Compose, para o painel; `pdflatex` com o pacote de português, para o relatório; `pandoc` e `xelatex`, para este guia.

```bash
make setup                 # cria .venv com requirements.txt
make tudo                  # 01_extrair ... 07_consultas, na ordem
make gold ANOS=2024        # um passo só, sobrescrevendo o período do YAML
make teste                 # testes sem banco
make teste-integrado       # testes com PostgreSQL
make painel                # painel em contêineres (precisa de src/painel/.env)
make painel-local          # painel contra o banco local
make relatorio             # compila docs/relatorio/02
make guia                  # compila este guia (docs/guia/guia.pdf)
```

Para mudar o recorte, edite `recorte` em `config/pipeline.yaml` e rode `make tudo`. Com o país inteiro, use `SPARK_DRIVER_MEMORY=8g`.

**Onde mexer:**

| Mudança | Onde |
|---|---|
| nova fonte, ano com layout diferente, outro recorte | `config/pipeline.yaml` |
| regra de limpeza, integração, dimensão ou fato | `src/censo_dw/cNN_<camada>/`, com teste antes |
| tabela do serving, consulta ou verificação | `src/sql/` |
| mudança no modelo | relatório, `docs/02-modelagem.md`, `01_criar_tabelas.sql`, `c03_gold/` e, se afetar consultas, `docs/05-consultas.md`, juntos |

# Limitações e próximos passos

**Limitações:**

- o grão mais fino é a escola: não há aluno, turma nem professor individuais;
- a população por idade só existe para 2022, então a Q6 fica nesse ano;
- o IDEB é bienal e só existe para três etapas;
- `qtDocentes` conta vínculos professor-escola, não professores distintos;
- o IDEB médio entre escolas é uma aproximação do IDEB oficial da rede;
- a Q8 mostra associação, não causa;
- a carga atual cobre só SP e 2022 a 2025, embora o pipeline tenha sido projetado para 2015 a 2025 e qualquer recorte.

**Próximos passos:** comparar São Carlos com cidades parecidas (Araraquara, Rio Claro); acompanhar as escolas prioritárias ano a ano; medir o caminho até as metas do PNE; antecipar a demanda da pré-escola; olhar a formação dos professores escola a escola; e somar dados da prefeitura, como a fila da creche e o transporte escolar, nas mesmas dimensões.

# Glossário

| Termo | Significado |
|---|---|
| AFD | Indicador de Adequação da Formação Docente: percentual das docências em cinco grupos de adequação; o grupo 1 é o adequado |
| Bugiganga (*junk*) | dimensão que agrupa indicadores de baixa cardinalidade; aqui, `infraestrutura` |
| C4 | modelo de diagramas de arquitetura; o relatório usa o nível de contêineres |
| Chave artificial | inteiro gerado pelo ETL para identificar uma linha de dimensão |
| `CO_ENTIDADE` | código INEP da escola (8 dígitos); `ID_ESCOLA` no IDEB |
| Constelação de fatos | conjunto de estrelas que compartilham dimensões |
| Dimensão conformada | dimensão com os mesmos atributos e valores em todas as estrelas que a usam |
| Distorção idade-série (TDI) | percentual de alunos dois anos ou mais acima da idade da série |
| Docência | um professor dando uma disciplina numa turma |
| *Drill-across* | comparação de medidas de tabelas de fatos diferentes por dimensões em comum |
| ELT | extrair, carregar sem alterar e só então transformar |
| Escolarização bruta | matrículas da etapa divididas pela população na idade da etapa; pode passar de 100% |
| Grão | o que uma linha da tabela de fatos representa |
| IDEB | nota padronizada do SAEB (N) vezes o indicador de rendimento (P), de 0 a 10 |
| *Lakehouse* medalhão | arquivos em camadas bronze, silver e gold, servidos por um banco de consulta |
| Medida semiaditiva | soma em algumas dimensões, não em todas (estoques no tempo, docentes entre etapas) |
| Parquet | formato de arquivo colunar e comprimido |
| PNE | Plano Nacional de Educação 2026–2036 (Lei nº 15.388/2026); a Meta 1.a prevê atender 100% da demanda manifesta e, no mínimo, 60% das crianças de até 3 anos em creche (acima dos 50% do plano 2014–2024) |
| SCD tipo 2 | dimensão versionada: cada mudança gera uma nova linha com nova chave |
| Serving | camada de consulta: o PostgreSQL |
| SIDRA | banco de tabelas do IBGE; a tabela 9514 tem a população do Censo 2022 por idade |
| Taxas de rendimento | aprovação, reprovação e abandono no fim do ano letivo |
| Vínculo docente | par professor-escola |
