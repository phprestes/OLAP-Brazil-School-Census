# Consultas OLAP

São 8 consultas, as mesmas do relatório 02 (Seção 5), implementadas em `src/sql/03_consultas.sql`. O arquivo tem um bloco por consulta (`Q1a`, `Q1b`, `Q2`, `Q3`, `Q4a`, `Q4b`, `Q5`, `Q6`, `Q7`, `Q8`). `src/pipeline/07_consultas.py` executa cada bloco, grava o resultado em `resultados/<Qx>.csv` e gera o gráfico em `docs/relatorio/02/figuras/<Qx>.png`.

O enunciado exige pelo menos 2 *roll-up/drill-down*, 1 *slice and dice*, 1 *pivot* e 1 *drill-across*. As definições seguem a aula de operações analíticas:

| Operação | Definição |
|---|---|
| *drill-down* | analisa os dados em níveis de agregação progressivamente mais detalhados |
| *roll-up* | analisa os dados em níveis de agregação progressivamente menos detalhados |
| *slice and dice* | restringe os dados a um subconjunto: *slice* fixa um valor; *dice* seleciona faixas de valores |
| *pivot* | reorienta a visão multidimensional, oferecendo outra perspectiva dos mesmos dados |
| *drill-across* | compara medidas numéricas distintas, relacionadas entre si por pelo menos uma dimensão em comum |

| # | Operação | Estrelas | Junção | Decisão que apoia |
|---|---|---|---|---|
| Q1 | drill-down e roll-up | 1 | — | (i) planejar vagas por etapa e território |
| Q2 | roll-up | 1 | — | (iv) focar a correção de fluxo |
| Q3 | slice and dice | 1 | — | (iii) dimensionar turmas e professores |
| Q4 | pivot | 1 | — | (ii) repartir responsabilidades entre redes |
| Q5 | drill-across | 1, 2, 3 | chaves de `tempo`, `escola`, `etapa` | (v) priorizar escolas |
| Q6 | drill-across | 1, 4 | `chaveLocalizacao` e `tempo.ano` | (i) medir a cobertura de vagas |
| Q7 | drill-across | 1, 5 | chaves de `tempo` e `localizacao`, e a rede (`escola.dependencia`) | (iii), (vi) dimensionar salas e equipamentos |
| Q8 | drill-across | 1, 2 | atributos de `infraestrutura` e a rede | (vi) orientar investimento em infraestrutura |

Estrelas: 1 `atendimentoEscolar`, 2 `desempenhoEscolar`, 3 `formacaoDocente`, 4 `populacao`, 5 `infraestruturaEscola` ([`02-modelagem.md`](02-modelagem.md)). As decisões (i) a (vi) são as da Seção 1 do relatório.

**Ano de cada consulta.**
- Q1, Q4a e Q7 mostram um retrato, no último ano carregado. As matrículas e turmas se somam no tempo, mas essa soma conta registros de vários Censos; as salas são estoque.
- Q5 usa a última edição do IDEB que tem formação docente no mesmo ano; Q8, a última edição do IDEB.
- Q6 fica em 2022, ano do Censo Demográfico.
- Q2, Q3 e Q4b percorrem todos os anos carregados.

**Território.** Os exemplos fixam São Carlos (3548906) ou SP no SQL. Com só SP carregado, o topo da hierarquia geográfica é o "total carregado", que coincide com a UF; com todas as UFs carregadas, o mesmo nível é o país. Os números de exemplo abaixo foram levantados nos arquivos oficiais na 1ª entrega; os da carga atual estão no relatório 02.

## Q1: distribuição das matrículas no território (drill-down e roll-up)

**Pergunta:** quantas matrículas cada etapa tem e onde elas se concentram, do total carregado ao município?

**Operação:**
- **Q1a:** *roll-up* em `localizacao` (município → UF → total carregado), com `ROLLUP (uf, municipio)`, por nível de ensino.
- **Q1b:** *drill-down* em `etapa` (nível → etapa detalhada) em São Carlos.

`qtMatriculas` é aditiva e é somada em cada nível. Exemplo, São Carlos, 2024: fundamental 28.258 matrículas, das quais 16.066 nos anos iniciais e 12.192 nos anos finais.

## Q2: abandono e distorção por rede comparados à UF (roll-up)

**Pergunta:** a taxa de abandono e a de distorção nos anos finais, por rede e ano, no município são piores que no estado?

**Operação:** *roll-up* das taxas da escola para município e UF, na hierarquia de `localizacao`, mantendo a abertura por `dependencia` e por ano. As taxas são não aditivas: em cada nível, entram como média ponderada por `qtMatriculas` da mesma linha, sem as linhas com taxa nula. O gráfico mostra o abandono; a distorção está no CSV. Exemplo, São Carlos, anos finais, ano letivo de 2023: abandono de 0,87% na rede estadual, 0,21% na municipal e 0,0% na privada.

## Q3: turmas e docentes por rede e etapa num município (slice and dice)

**Pergunta:** quantas turmas e vínculos docentes as redes estadual e municipal mantêm nos anos finais e no médio, ano a ano?

**Operação:**
- *slice:* município = São Carlos;
- *dice:* etapas = anos finais e médio; redes = estadual e municipal; anos = todos os carregados.

`qtDocentes` é somada só dentro de cada etapa. O gráfico mostra as turmas; os vínculos docentes estão no CSV. Exemplo, São Carlos, 2024: a rede estadual tem 260 turmas e 578 vínculos nos anos finais, e 217 turmas e 525 vínculos no médio.

## Q4: participação de cada rede nas matrículas (pivot)

**Pergunta:** que parcela das matrículas de cada etapa cada rede atende, e como isso muda no tempo?

**Operação:** *pivot* com os mesmos dados e o mesmo nível de agregação.
- **Q4a:** etapas nas linhas e redes nas colunas.
- **Q4b:** redes nas linhas e anos nas colunas (anos finais). As colunas de ano vão de 2015 a 2025, e as vazias saem do gráfico.

Exemplo, São Carlos, 2024, anos finais: estadual 8.112, municipal 847, privada 3.233.

## Q5: priorização de escolas (drill-across)

**Pergunta:** quais escolas de anos finais combinam IDEB baixo, abandono e distorção altos e muitas docências fora do grupo 1?

**Operação:** *drill-across* entre `taxaAbandono` e `taxaDistorcao` (estrela 1), `ideb` (estrela 2) e `pcDocencias` (estrela 3), pelas chaves de `tempo`, `escola` e `etapa`.
- Cada estrela é agregada em separado no grão comum (escola × etapa × ano), e os resultados são juntados pelas chaves.
- O percentual fora do grupo 1 é a soma de `pcDocencias` dos grupos 2 a 5.
- No grão da escola, as medidas não precisam de peso.
- A lista é ordenada pelo IDEB e depois pelo abandono, e só entram escolas com as três medidas.

Exemplo, São Carlos, 2023: 24 escolas de anos finais com as quatro medidas.

## Q6: taxa de escolarização bruta (drill-across)

**Pergunta:** qual a razão matrículas da etapa ÷ população na faixa etária da etapa, por município, em 2022?

**Operação:** *drill-across* entre `qtMatriculas` (estrela 1) e `qtPessoas` (estrela 4).
- Cada estrela é agregada em separado por município, faixa de idade da etapa e ano 2022.
- Os resultados são juntados por `chaveLocalizacao` e pela faixa: `etapa.faixaEtariaReferencia` = `faixaEtaria.faixaEscolar`.
- O ano é comparado pelo atributo `tempo.ano`, porque a matrícula aponta para 25/05/2022 e a população para 31/07/2022.
- A taxa é calculada depois das somas.

A taxa pode passar de 100%, porque conta alunos com atraso e alunos de outros municípios; só valores abaixo de 100% indicam cobertura incompleta. Exemplo, São Carlos, 2022: creche 57,3%, pré-escola 90,9%, anos iniciais 105,0%, anos finais 106,0%, médio 105,7%.

## Q7: turmas e matrículas por sala e por equipamento (drill-across)

**Pergunta:** quantas turmas cada sala sustenta e quantos alunos dividem cada equipamento multimídia, por rede?

**Operação:** *drill-across* entre `qtTurmas` e `qtMatriculas` (estrela 1) e `qtSalasUtilizadas` e `qtEquipMultimidia` (estrela 5), pelas chaves de `tempo` e `localizacao` e pela rede.
- Cada estrela é somada em separado por rede, em São Carlos, no último ano.
- As razões são calculadas depois das somas.
- Cada razão usa só as escolas que informaram o seu denominador (salas > 0, ou equipamentos não nulos), para numerador e denominador virem do mesmo conjunto de escolas.

Como a sala é usada em mais de um turno, turmas por sala é a leitura principal. Exemplo de matrículas por sala, São Carlos, 2024: 43,9 na rede estadual, 27,2 na municipal e 16,5 na privada.

## Q8: desempenho e abandono por perfil de infraestrutura (drill-across)

**Pergunta:** escolas com e sem biblioteca e banda larga têm IDEB e abandono diferentes, em cada rede?

**Operação:** *drill-across* entre `taxaAbandono` (estrela 1) e `ideb` (estrela 2).
- As estrelas são comparadas pelos atributos `temBiblioteca` e `temBandaLarga` da dimensão compartilhada `infraestrutura`, e pela rede.
- Cada estrela é agregada em separado por perfil e rede, com média ponderada por `qtMatriculas`, e os resultados são juntados pelo perfil e pela rede.
- Território (SP), etapa (anos finais) e edição (a última do IDEB) são só filtros de *slice and dice*.

A comparação é descritiva, não prova de causa. Perfis com uma ou duas escolas devem ser lidos com cautela.

## Painel das consultas

`src/pipeline/08_painel.py` (`make painel`) lê os CSVs de `resultados/` e grava `resultados/painel.html`. É uma página única, sem servidor nem banco, para apresentar as consultas a quem decide no município. O código fica em `src/censo_dw/c04_serving/painel.py`.

As consultas viram capítulos, na ordem das perguntas de um gestor: retrato (Q1), vagas (Q6), quem atende (Q4), fluxo (Q2), escolas prioritárias (Q5), turmas e professores (Q3), salas e equipamentos (Q7) e infraestrutura (Q8). Cada capítulo segue o mesmo roteiro de storytelling com dados:

| Parte | Regra |
|---|---|
| Título | a conclusão em uma frase, calculada dos dados da consulta (nunca um número fixo no código) |
| Gráfico | destaca o que o título afirma, na cor de destaque; o contexto fica em cinza |
| Decisão | a decisão de gestão que o capítulo apoia |
| Tabela | os mesmos números do gráfico, para ler sem cor nem mouse |
| Nota | a operação OLAP e o recorte (território, ano, etapa) |

Convenções visuais:

- **Cor fixa por rede** em todo o painel: Estadual, Municipal, Privada e Federal ocupam sempre as mesmas quatro cores. A paleta de referência foi validada para daltonismo nos temas claro e escuro.
- **Sem eixo duplo.** Medidas de escalas diferentes (turmas por sala e matrículas por equipamento; IDEB e abandono) ficam em painéis lado a lado.
- **Comparações com muitas séries viram painéis pequenos com a mesma escala:** a Q2 tem um painel por rede, e a Q3, um por etapa.
- **Na Q8, perfis com menos de 10 escolas saem do gráfico,** mas continuam na tabela, para que uma ou duas escolas não pareçam uma tendência.
- **Interação:** passar o mouse ou focar com o teclado sobre qualquer marca mostra os valores, e o painel segue o tema claro ou escuro do sistema.
