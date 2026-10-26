# Modelagem dimensional

Segue o material das aulas (pasta `material/`): processo de quatro passos (processo de negócio, grão, dimensões, fatos), esquema estrela com tabelas de dimensão desnormalizadas e chaves artificiais, constelação de fatos, tabela de fatos sem fatos, dimensão bugiganga, dimensão que muda lentamente e as classes de medidas (aditiva, semiaditiva, não aditiva). O desenho dos esquemas, na notação da disciplina, está no relatório (`docs/relatorio/`).

O modelo tem **9 estrelas** em uma constelação, **10 tabelas de dimensão** e **10 consultas**. O enunciado exige pelo menos 3 assuntos de interesse, 2 estrelas e 5 consultas; as estrelas 1 a 3 formam o núcleo e as demais ampliam as perguntas que o modelo responde.

## 1. Assuntos de interesse e grão

| # | Tabela de fatos | Assunto | Pergunta de gestão que sustenta | Grão (uma linha) | Fonte |
|---|---|---|---|---|---|
| 1 | `matricula` | Matrícula | Quanta oferta existe, em que etapa e rede? | escola × etapa × ano-censo | Censo |
| 2 | `rendimentoDistorcao` | Rendimento e distorção | Onde a trajetória escolar falha? | escola × série/etapa × ano letivo | Indicadores |
| 3 | `turmasDocentes` | Turmas e docentes | Qual a capacidade instalada? | escola × etapa × ano-censo | Censo |
| 4 | `desempenhoEscolar` | Desempenho escolar | Onde se aprende menos? | escola × etapa (anos iniciais, anos finais, médio) × edição bienal | IDEB por escola |
| 5 | `formacaoDocente` | Formação docente | Os professores têm a formação da disciplina que ensinam? | escola × etapa × grupo de adequação × ano | Indicadores (AFD) |
| 6 | `ofertaEtapa` | Oferta de etapa (fato sem fatos) | Que escola oferta que etapa? | escola × etapa × ano | Censo |
| 7 | `populacao` | População residente | Quantas pessoas estão na idade de cada etapa? | município × idade × ano do Censo Demográfico | IBGE |
| 8 | `desempenhoSaeb` | Desempenho por perfil | Quanto a aprendizagem difere por cor/raça e nível socioeconômico? | UF × série × rede (esfera) × perfil × edição | SAEB (microdados) |
| 9 | `infraestruturaEscola` | Infraestrutura | Que condições físicas cada escola oferece? | escola × ano-censo (retrato anual) | Censo |

O grão é o mais detalhado que cada fonte publica (o material das aulas observa que um DW quase sempre requer o nível mais detalhado). A ideia inicial do projeto era o grão de **matrícula individual**; isso deixou de ser possível porque o INEP deixou de publicar dados individuais para atender à LAI e à LGPD, e o menor grão público do Censo passou a ser a escola. As estrelas 1 a 6 e 9 têm grão de escola; a 7, de município; a 8, de UF.

## 2. Tabelas de dimensão

As tabelas de dimensão são **desnormalizadas** (esquema estrela, não floco de neve), com chave primária artificial e a hierarquia geográfica dentro da própria tabela, como a dimensão `filial` do material de aula (cidade, estado, região, país).

| Dimensão | Atributos (PK em primeiro) | Hierarquias (ordem parcial) | Fonte |
|---|---|---|---|
| `tempo` | chaveTempo, ano, tipoAno (censo, letivo, edição bienal, censo demográfico), fase (pré-pandemia, 2020–2021, pós), versaoLayout | ano ≺ fase | anos das fontes |
| `escola` | chaveEscola, coEntidade, nomeEscola, localizacaoEscola (urbana/rural), localidadeDiferenciada, endereco, bairro, distrito, dependencia, esfera, municipio, codMunicipio, microrregiao, mesorregiao, regiaoImediata, regiaoIntermediaria, uf, regiao, pais | escola ≺ município ≺ microrregião ≺ mesorregião ≺ UF ≺ região ≺ país; município ≺ região imediata ≺ região intermediária ≺ UF; dependência ≺ esfera | Censo, IBGE |
| `etapa` | chaveEtapa, serie, etapaDetalhada, nivel, faixaEtariaReferencia | série ≺ etapa detalhada ≺ nível ≺ Educação Básica | Censo, Indicadores, IDEB, SAEB |
| `infraestrutura` (bugiganga) | chaveInfraestrutura, temBiblioteca, temLabCiencias, temLabInformatica, temQuadra, temInternet, temBandaLarga, temAlimentacao, temAguaRedePublica, temEnergiaRedePublica, temEsgotoRedePublica | — | Censo |
| `grupoAdequacao` | chaveGrupoAdequacao, grupo (1 a 5), descricao | — | Indicadores (AFD) |
| `faixaEtaria` | chaveFaixaEtaria, idade, faixaEscolar (0–3, 4–5, 6–10, 11–14, 15–17), etapaReferencia | idade ≺ faixa escolar ≺ etapa de referência | IBGE |
| `localizacao` (grão de município) | chaveLocalizacao, codMunicipio, municipio, microrregiao, mesorregiao, regiaoImediata, regiaoIntermediaria, uf, regiao, pais | município ≺ microrregião ≺ mesorregião ≺ UF ≺ região ≺ país; município ≺ região imediata ≺ região intermediária ≺ UF | IBGE |
| `unidadeFederacao` (grão de UF) | chaveUF, uf, regiao, pais | UF ≺ região ≺ país | IBGE |
| `rede` | chaveRede, esfera (pública/privada) | — | SAEB |
| `perfilAluno` | chavePerfil, corRaca (branca, preta, parda, amarela, indígena, não declarada), nivelSocioeconomico (grupos 1 a 8) | — | SAEB |

**Conformidade.** Os atributos geográficos (município, microrregião, mesorregião, regiões imediata e intermediária, UF, região e país) têm o mesmo nome, significado e valores em `escola`, `localizacao` e `unidadeFederacao`; essas duas últimas são níveis agregados da hierarquia de `escola`, e é por esses atributos que o *drill-across* cruza estrelas de grãos diferentes. `dependencia` e `esfera` de `escola` têm os mesmos valores de `esfera` em `rede`. A dimensão `faixaEtaria` se liga a `etapa` pelo atributo `etapaReferencia` = `faixaEtariaReferencia` (0–3 anos = creche, 4–5 = pré-escola, 6–10 = anos iniciais, 11–14 = anos finais, 15–17 = médio).

**Dimensão que muda lentamente.** `escola` usa a **técnica 2** do material de aula (inserir uma nova tupla, com nova chave artificial, quando um atributo cadastral muda, como a dependência ou o endereço); a tabela de fatos referencia a chave vigente no ano. Mudanças nos limites municipais são raras e tratadas pela técnica 1 (sobrescrever). Os indicadores de infraestrutura mudam com mais frequência e por isso ficam fora de `escola`, na dimensão `infraestrutura`, associada às tabelas de fatos (solução de “dimensão que muda rapidamente”, também dimensão bugiganga).

## 3. Constelação: dimensões por estrela

| Tabela de fatos | tempo | escola | etapa | infraestrutura | grupoAdequacao | faixaEtaria | localizacao | unidadeFederacao | rede | perfilAluno |
|---|---|---|---|---|---|---|---|---|---|---|
| matricula | ✓ | ✓ | ✓ | | | | | | | |
| rendimentoDistorcao | ✓ | ✓ | ✓ | ✓ | | | | | | |
| turmasDocentes | ✓ | ✓ | ✓ | | | | | | | |
| desempenhoEscolar | ✓ | ✓ | ✓ | ✓ | | | | | | |
| formacaoDocente | ✓ | ✓ | ✓ | | ✓ | | | | | |
| ofertaEtapa | ✓ | ✓ | ✓ | | | | | | | |
| populacao | ✓ | | | | | ✓ | ✓ | | | |
| desempenhoSaeb | ✓ | | ✓ | | | | | ✓ | ✓ | ✓ |
| infraestruturaEscola | ✓ | ✓ | | ✓ | | | | | | |

A chave primária de cada tabela de fatos é a combinação das suas chaves estrangeiras, como no material de aula. Para o *drill-across*, cada estrela é agregada, em separado, ao nível comum (escola, município ou UF; etapa; ano) antes da junção, para não multiplicar linhas.

## 4. Fatos e agregação

Usa as classes do material de aula: **aditiva** (soma em todas as dimensões, função SOMA), **semiaditiva** (soma em algumas dimensões) e **não aditiva** (funções AVG, MAX, MIN, COUNT ou outra função complexa).

| Tabela de fatos | Medida | Classe | Agregação |
|---|---|---|---|
| matricula | `qtMatriculas` | semiaditiva | SOMA entre escolas, etapas e níveis geográficos; **não** no tempo (cada ano é um retrato dos mesmos alunos) |
| rendimentoDistorcao | `taxaAprovacao`, `taxaReprovacao`, `taxaAbandono`, `taxaDistorcao` | não aditiva (derivada) | média ponderada por `qtMatriculas` (função complexa) |
| turmasDocentes | `qtTurmas` | semiaditiva | SOMA entre escolas, etapas e níveis geográficos; não no tempo |
| | `qtDocentes` | semiaditiva | SOMA entre escolas e níveis geográficos dentro de uma etapa; **não** entre etapas (um docente atua em mais de uma) nem no tempo |
| desempenhoEscolar | `notaMatematica`, `notaPortugues`, `notaPadronizada`, `indicadorRendimento`, `ideb` | não aditiva (derivada) | média ponderada por `qtMatriculas` |
| formacaoDocente | `pcDocentes` | não aditiva (derivada) | média ponderada por `qtDocentes` |
| infraestruturaEscola | `qtSalasUtilizadas`, `qtEquipDvd`, `qtEquipSom`, `qtEquipTv`, `qtEquipMultimidia`, `qtTransportePublico` | semiaditiva | SOMA entre escolas e níveis geográficos; não no tempo (retrato anual) |
| ofertaEtapa | `qtOferta` (campo artificial, igual a 1) | aditiva | SOMA = número de escolas que ofertam a etapa; fato sem fatos |
| populacao | `qtPessoas` | aditiva | SOMA entre idades e municípios (a dimensão `tempo` tem um único valor) |
| desempenhoSaeb | `proficienciaLp`, `proficienciaMt` | não aditiva (derivada) | média ponderada pelo peso amostral do aluno |
| | `qtAlunosAvaliados` | semiaditiva | SOMA entre perfis, redes e níveis geográficos; não no tempo (amostral) |

**Fatos derivados.** Taxas, notas, percentuais e proficiências são razões ou médias calculadas pela fonte ou na carga, e por isso não se somam. Ao subir de escola para município, UF ou país, a agregação é média ponderada pelo denominador adequado. O indicador de rendimento do IDEB (P) é o mesmo conceito da aprovação da estrela 2 (P = 1 ÷ média de 1/aprovação por série, reproduzido exatamente em 33.946 escolas do IDEB de anos finais de 2021), o que permite conferir uma contra a outra.

**Razões calculadas nas consultas.** *Alunos por turma* = soma das matrículas ÷ soma das turmas; *alunos por docente* = soma das matrículas ÷ soma dos docentes; *taxa de escolarização bruta* = soma das matrículas da etapa ÷ soma da população na faixa etária de referência (C.3 do Dicionário de Indicadores do INEP, que pode passar de 100%). Razões não são aditivas: calculam-se no nível pedido, depois de somar numerador e denominador. O arquivo de média de alunos por turma por escola, publicado pelo INEP, serve de teste para o cálculo a partir do Censo.

**Tabelas de fatos finas e longas, sem dados esparsos.** Linhas sem nenhuma medida (por exemplo, escola sem fundamental na estrela 2, valores `--` ou `ND`) ficam na camada Silver com marca de qualidade e não entram na Gold.

## 5. Recursos de modelagem

| Recurso (visto em aula) | Uso |
|---|---|
| Chave artificial | todas as dimensões |
| Esquema estrela com dimensões desnormalizadas | todas as estrelas |
| Dimensão bugiganga | `infraestrutura`: indicadores booleanos de baixa cardinalidade, fora das tabelas de fatos, ligada às estrelas `rendimentoDistorcao`, `desempenhoEscolar` e `infraestruturaEscola` |
| Tabela de fatos sem fatos | `ofertaEtapa`, com o campo artificial `qtOferta` |
| Dimensão que muda lentamente | `escola`, técnica 2 |
| Dimensão degenerada | não usada: nenhuma fonte pública traz identificador de matrícula, turma ou docente |
| Dimensão com vários papéis, minidimensão, particionamento da dimensão, dimensão multivalorada | não necessárias |
