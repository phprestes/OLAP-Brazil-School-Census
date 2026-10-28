# Viabilidade: o modelo cabe nos dados?

Verificação do modelo dimensional ([`modelagem.md`](modelagem.md)) contra o conteúdo real das fontes. Estado de verificação: **[V]** conferido nos arquivos oficiais; **[P]** pendente.

## 1. Resumo

| Item | Veredito |
|---|---|
| Estrela 1, matrícula | cabe |
| Estrela 2, rendimento e distorção | cabe |
| Estrela 3, turmas e docentes | cabe |
| Estrela 4, desempenho escolar (IDEB) | cabe; 2015, 2019 e 2021 confirmados |
| Estrela 5, formação docente | cabe; 2016–2024 |
| Estrela 6, oferta de etapa | cabe |
| Estrela 7, população residente | cabe; um ponto no tempo (2022) |
| Estrela 8, desempenho por perfil (SAEB) | cabe só por UF; nível socioeconômico só em 2021 e 2023 |
| Dimensões | cabem; Infraestrutura (bugiganga) limitada às flags contínuas |
| Estrela 9, infraestrutura | cabe; medidas contínuas limitadas a salas, alguns equipamentos e transporte |
| Consultas Q1 a Q10 | cabem, com as ressalvas da seção 4 |
| Dimensão degenerada | não usada: nenhuma fonte pública traz identificador de transação |

## 2. Estrelas

### Estrela 1: matrícula, grão escola × série × ano

| Verificação | Resultado |
|---|---|
| colunas por etapa e série (`QT_MAT_INF_CRE`, `QT_MAT_INF_PRE`, `QT_MAT_FUND_AI`, `QT_MAT_FUND_AF`, `QT_MAT_MED`, `QT_MAT_PROF`, `QT_MAT_EJA`, `QT_MAT_ESP` e por série) | existem; **78 das 80** colunas `QT_MAT_*` são contínuas de 2015 a 2024 [V] |
| 2025 | tabela de matrícula própria, com as mesmas famílias de colunas (237 colunas `QT_MAT_*`; só as de ensino médio integrado-curso técnico `QT_MAT_MED_CT*` do layout de 2024 não aparecem) [V] |
| dependência da escola | `TP_DEPENDENCIA` presente em todos os anos; distribuição 2024: federal 724, estadual 33.254, municipal 128.999, privada 52.568 [V] |
| exemplo, São Carlos 2024 | 52.453 (educação básica), 11.982 (infantil), 6.332 (creche), 5.650 (pré), 28.258 (fundamental), 16.066 (anos iniciais), 12.192 (anos finais), 9.390 (médio) [V] |

### Estrela 2: rendimento e distorção, grão escola × série × ano letivo

| Verificação | Resultado |
|---|---|
| arquivos por escola, 2015 a 2025, rendimento e distorção | 22 planilhas lidas; chave `CO_ENTIDADE` e `CO_MUNICIPIO` de 7 dígitos [V] |
| layout | estável de 2016 a 2025; 2015 tem nomes técnicos e rótulo de dependência diferentes (`TDI_FUN`, `TIPOLOCA`, `DEPENDAD`, `Rede`) [V] |
| linhas de São Carlos | 72 a 82 por ano; na distorção de 2015 há 140, das quais 68 sem nenhum valor (escolas sem fundamental ou médio) e 72 com valor [V] |
| etapas cobertas | ensino fundamental (anos iniciais, anos finais e séries) e médio; sem creche, pré-escola ou EJA [V] |
| definição | TDI e taxas de rendimento definidos no Dicionário de Indicadores (D.2 e D.5) [V] |
| ano de referência do rendimento | o dicionário diz que o rendimento do ano letivo só é apurado no Censo do ano seguinte; falta confirmar, em um arquivo, se o ano no nome é o letivo ou o do Censo [P] |

### Estrela 3: turmas e docentes, grão escola × etapa × ano

| Verificação | Resultado |
|---|---|
| colunas | `QT_TUR_*`: 26 de 26 contínuas; `QT_DOC_*`: 16 de 16 contínuas em 2015–2024 [V] |
| etapas disponíveis | creche, pré-escola, anos iniciais, anos finais, médio, profissional, EJA e especial, para turmas e docentes [V] |
| exemplo, São Carlos 2024 | anos finais: 12.192 matrículas, 442 turmas (cerca de 27,6 alunos por turma) e 970 docentes [V] |
| 2025 | tabelas próprias de turma e docente, com mais detalhe [V] |
| qualidade | contagens de docentes dos microdados de 2007 a 2021 tinham deslocamento de linhas; o INEP republicou versões corrigidas (nota de 01/11/2022) [V]. Usar sempre a versão corrigida |

### Estrela 4: desempenho escolar (IDEB por escola), grão escola × etapa × edição

| Verificação | Resultado |
|---|---|
| arquivos | 2015 (anos iniciais e finais), 2019 e 2021 (as três etapas) [V]. 2017 e 2023: link não localizado [P] |
| conteúdo | taxa de aprovação por série, indicador de rendimento (P), nota de matemática, nota de português, nota média padronizada (N) e Ideb observado (N × P) [V] |
| chave | `ID_ESCOLA` coincide com `CO_ENTIDADE` do Censo: em São Carlos, 2021, 29 de 29 escolas de anos iniciais, 28 de 28 de anos finais e 22 de 22 de ensino médio casam [V] |
| cobertura de valores | anos finais 2021, São Carlos: 24 das 28 escolas com Ideb observado; ensino médio: 8 das 22 (valores `ND` e `-` nas demais) [V] |

### Estrela 5: formação docente, grão escola × etapa × grupo × ano

| Verificação | Resultado |
|---|---|
| arquivos | `AFD_{ano}_ESCOLAS.zip` de 2016 a 2024 [V] |
| conteúdo | percentual de docentes nos grupos 1 a 5 de adequação, por etapa (educação infantil, fundamental total, anos iniciais, anos finais, médio, EJA); `--` quando não há docentes [V] |
| chave | `CO_ENTIDADE` e `CO_MUNICIPIO`; São Carlos tem 165 linhas de escola em 2024 [V] |
| definição dos grupos | a descrição de cada grupo deve ser conferida na nota técnica do INEP [P] |

### Estrela 9: infraestrutura, grão escola × ano

| Verificação | Resultado |
|---|---|
| medidas numéricas contínuas em 2015–2024 | `QT_SALAS_UTILIZADAS`, `QT_EQUIP_DVD`, `QT_EQUIP_SOM`, `QT_EQUIP_TV`, `QT_EQUIP_MULTIMIDIA`, `QT_TRANSP_PUBLICO` [V] |
| medidas sem continuidade | `QT_COMPUTADOR` e `QT_FUNCIONARIOS` existem só de 2007 a 2018; `QT_DESKTOP_ALUNO`, `QT_COMP_PORTATIL_ALUNO`, `QT_TABLET_ALUNO` e `QT_PROF_*` só de 2019 em diante [V] |
| indicadores booleanos | ficam na dimensão `infraestrutura` (bugiganga): 89 de 254 flags existem em todos os anos [V] |
| exemplo | a escola recebe a chave da combinação de flags do ano; as medidas somam entre escolas |

### Estrela 6: oferta de etapa (fato sem fato), grão escola × etapa × ano

Flags `IN_INF_CRE`, `IN_INF_PRE`, `IN_FUND_AI`, `IN_FUND_AF`, `IN_MED`, `IN_EJA` indicam que a escola “possui uma ou mais matrículas” na etapa [V]. A estrela se deriva diretamente delas, para 2015 a 2024; para 2025, das colunas equivalentes da tabela de escola ou de matrícula [P].

### Estrela 7: população residente, grão município × idade × ano

| Verificação | Resultado |
|---|---|
| fonte | SIDRA 9514, Censo Demográfico 2022: população por município e idade simples [V] |
| consulta | uma chamada por UF devolve idades de 0 a 17 anos de todos os municípios (SP: 645 municípios × 18 idades = 11.610 linhas); limite de 50.000 valores por chamada [V] |
| exemplo, São Carlos | 0 a 3 anos: 10.626; 4 e 5: 6.082; 6 a 10: 15.013; 11 a 14: 11.558; 15 a 17: 9.187 [V] |
| definição do indicador | taxa de escolarização bruta (C.3 do Dicionário de Indicadores): matrícula total ÷ população na faixa etária adequada; pode passar de 100% [V] |
| taxa líquida | não é possível: o Censo público não traz a idade dos alunos em cada etapa |
| limite | um ponto no tempo (2022); a matrícula de outros anos é comparada à população de 2022 |

### Estrela 8: desempenho por perfil, grão UF × série × perfil × rede × edição

| Verificação | Resultado |
|---|---|
| nível dos dados | uma linha por aluno; proficiência em língua portuguesa e matemática, peso amostral, resposta de cor/raça [V] |
| edições | 2019, 2021 e 2023: mesma estrutura; `ID_ESCOLA` e `ID_MUNICIPIO` são máscaras nas três (0 das 177 escolas de São Carlos casam com o Censo); só `IN_PUBLICA` (pública ou privada) [V] |
| cor/raça | `TX_RESP_Q002` em 2019 e `TX_RESP_Q04` em 2021 e 2023 [V] |
| nível socioeconômico | `NU_TIPO_NIVEL_INSE` (8 grupos) nas edições de 2021 e 2023; a edição de 2019 não traz o indicador por aluno [V] |
| teste | 9º ano de SP, média ponderada de matemática por cor/raça na rede pública, branca/preta/parda: 2019 271,4/249,3/262,8; 2021 267,9/247,1/259,0; 2023 265,4/244,3/254,4 [V] |
| precisão | a rede privada tem cerca de mil alunos na amostra paulista; suas médias por cor/raça têm pouca precisão [V] |

## 3. Dimensões

| Dimensão | Fonte e verificação |
|---|---|
| Tempo | anos das fontes; trivial |
| Escola | `CO_ENTIDADE`, `NO_ENTIDADE`, `TP_LOCALIZACAO`, `DS_ENDERECO`, `NO_BAIRRO`, `CO_CEP`, `NO_DISTRITO` existem em todos os anos [V] |
| `escola` (com a hierarquia geográfica e a dependência) | `CO_ENTIDADE`, `CO_MUNICIPIO`, `TP_DEPENDENCIA` no Censo; API de Localidades do IBGE (5.571 municípios) e Censo (5.570); códigos 1 a 4 no Censo e texto nos Indicadores e no IDEB [V] |
| `localizacao`, `unidadeFederacao` | níveis agregados da mesma hierarquia (IBGE) [V] |
| `rede` | pública ou privada (`IN_PUBLICA`, SAEB) [V] |
| Etapa | de-para a montar entre colunas do Censo, séries dos Indicadores, etapas do IDEB e séries do SAEB; o mapeamento em si é trabalho da Silver |
| Infraestrutura (bugiganga) | 89 de 254 flags `IN_*` existem em todos os anos de 2015 a 2024, entre elas biblioteca, laboratórios, quadra, internet, banda larga, alimentação, água, energia e esgoto de rede pública [V]. Flags sem continuidade ficam de fora: acessibilidade (rampas) só de 2019 em diante; biblioteca só de 2009 em diante |
| Grupo de adequação docente | grupos 1 a 5 do AFD [V] |
| Faixa etária | idades de 0 a 17 anos do SIDRA; mapeamento para etapas pela definição C.3 do Dicionário de Indicadores (que usa 0–3, 4–6, 7–14 e 15–17; o modelo usa 0–3, 4–5, 6–10, 11–14 e 15–17 para separar anos iniciais e finais, e a escolha fica versionada no de-para) |
| Perfil do aluno | cor/raça e grupo de nível socioeconômico do SAEB [V] |

## 4. Consultas

| Consulta | Veredito | Observação |
|---|---|---|
| Q1 | cabe | estrela 1 |
| Q2 | cabe | estrela 2; creche e pré-escola não têm taxa |
| Q3 | cabe | estrela 3 |
| Q4 | cabe | estrela 1 |
| Q5 | cabe | estrelas 2, 4, 5 e 1 em escola × etapa × ano; IDEB só para anos iniciais, finais e médio; 2019 e 2021 são as edições confirmadas |
| Q6 | cabe | estrelas 1 e 7; tempo fixado em 2022 nas duas; taxa bruta |
| Q7 | cabe | estrelas 6 e 7 (ou ausência de linha na estrela 1); exige o mapeamento etapa ↔ faixa etária; no nível de município tende a devolver poucos casos |
| Q8 | cabe | estrelas 2 e 4 com a dimensão Infraestrutura; comparação descritiva |
| Q9 | cabe só por UF | estrela 8; nível socioeconômico só em 2021 e 2023; média ponderada pela soma dos pesos da disciplina |
| Q10 | cabe | estrelas 1 e 9; razão calculada depois de somar numerador e denominador |

## 5. O que falta confirmar

| Item | Como confirmar |
|---|---|
| ano de referência dos arquivos de rendimento | abrir um arquivo e comparar uma escola com o rendimento do ano letivo publicado em outra fonte |
| IDEB de 2017 e 2023 | localizar os links dos arquivos de resultados por escola |
| definição dos grupos 1 a 5 do AFD | nota técnica do INEP |
| layouts do Censo para 2016–2019 e 2021–2023 | dicionários de cada ano |
| mapeamento de etapas e de faixas etárias | montar a tabela de-para e testar |
| código sentinela 88888, 99999, 77777 e zeros como ausência | conferir no dicionário e nos dados |
| indicadores de INSE por escola e taxas de transição | localizar os links; não fazem parte do modelo atual |
| soma das séries igual ao total da etapa (`QT_MAT_FUND_AF` = soma de `QT_MAT_FUND_AF_6` a `_9`) | conferir em um ano; define se o grão de série não perde matrículas |
| taxa de escolarização bruta com matrícula de 2022 | recalcular a Q6 com o mesmo ano da população |
| `TP_SITUACAO_FUNCIONAMENTO` em 2015–2025 | conferir no dicionário; base da alternativa ao fato sem fatos |
| peso amostral para o *roll-up* do SAEB | conferir no leia-me qual peso usar por disciplina (`PESO_ALUNO_LP`, `PESO_ALUNO_MT`) |

## 6. Limites que ficam fora do modelo

- **Perfil de cor/raça por etapa e rede no município:** no Censo público, sexo, cor/raça e faixa etária só existem sobre o total da educação básica da escola, sem cruzamento com etapa ou dependência. Tentar contornar usando escolas de uma etapa só cobre pouco: em São Carlos, 2024, apenas 16% das matrículas estaduais dos anos finais estão em escolas só de anos finais (0% das municipais, 5% das privadas) [V]. A desigualdade de aprendizagem por cor/raça é tratada no nível da UF pela estrela 8.
- **Infraestrutura como fato numérico:** só salas, alguns equipamentos e transporte são contínuos em 2015–2024; `QT_COMPUTADOR` e `QT_FUNCIONARIOS` existem só de 2007 a 2018 [V]. A estrela de infraestrutura (estrela 9) usa só as medidas contínuas; os indicadores booleanos ficam na dimensão bugiganga.
