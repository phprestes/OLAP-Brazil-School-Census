# Consultas OLAP

São 8 consultas, as mesmas do relatório, especificadas em linguagem natural; a implementação fica em `sql/queries/` (um arquivo por consulta). O enunciado exige pelo menos 2 *roll-up/drill-down*, 1 *slice and dice*, 1 *pivot* e 1 *drill-across*. O território é um parâmetro (nível e código, ver [`escopo-geografico.md`](escopo-geografico.md)); os exemplos usam São Carlos (código IBGE 3548906), com números dos arquivos oficiais.

| Operação | Definição |
|---|---|
| *drill-down* | analisa os dados em níveis de agregação progressivamente mais detalhados |
| *roll-up* | analisa os dados em níveis de agregação progressivamente menos detalhados |
| *slice and dice* | restringe os dados a um subconjunto: *slice* fixa um valor; *dice* seleciona faixas de valores |
| *pivot* | reorienta a visão multidimensional, oferecendo outra perspectiva dos mesmos dados |
| *drill-across* | compara medidas distintas, relacionadas entre si, por meio de pelo menos uma dimensão em comum |

| # | Operação | Estrelas | Decisão que apoia |
|---|---|---|---|
| Q1 | drill-down e roll-up | 1 | planejar vagas por etapa e território |
| Q2 | roll-up e drill-down | 2 (pesos da 1) | focar a política de fluxo escolar |
| Q3 | slice and dice | 3 | dimensionar turmas e professores |
| Q4 | pivot | 1 | repartir responsabilidades entre redes |
| Q5 | drill-across | 2, 4, 5 (pesos da 1 e da 3) | priorizar escolas para intervenção |
| Q6 | drill-across | 1, 6 | medir a cobertura de vagas |
| Q7 | drill-across | 1, 3, 7 | dimensionar salas e equipamentos |
| Q8 | slice and dice com dimensão bugiganga | 2, 4 | orientar investimento em infraestrutura |

As estrelas seguem a numeração de [`modelagem.md`](modelagem.md): 1 matrícula, 2 rendimento e distorção, 3 turmas e docentes, 4 desempenho escolar, 5 formação docente, 6 população, 7 infraestrutura.

## Q1 — Oferta por etapa e território (drill-down e roll-up)

**Pergunta:** como as matrículas se distribuem por etapa no território, indo do país até a escola e do nível de ensino até a etapa?

**Operação:** percorre duas hierarquias: a geográfica de `escola` (escola ≺ município ≺ UF ≺ região ≺ país) e a de `etapa` (etapa detalhada ≺ nível). O *drill-down* vai do país à escola e, na etapa, do fundamental para anos iniciais e finais; o sentido inverso é *roll-up*. Exemplo, São Carlos, 2024: fundamental 28.258 matrículas, sendo 16.066 nos anos iniciais e 12.192 nos anos finais.

**Decisão:** quantas vagas e turmas abrir em cada etapa; onde a demanda se concentra; como o município evolui em relação ao estado.

## Q2 — Distorção e abandono (roll-up e drill-down)

**Pergunta:** qual a taxa média de distorção idade-série e de abandono por dependência administrativa e etapa, por ano, no território, comparada à da UF e à do país?

**Operação:** *roll-up* de escola para município, UF, região e país, com abertura por dependência; o *drill-down* volta às escolas. As taxas são médias ponderadas pelas matrículas da estrela 1 na mesma escola, etapa e ano (o ano letivo *t* junta com o Censo *t* pelo atributo `ano`). Os valores da UF e do país vêm dos agregados de comparação que a Gold sempre materializa (`comparacao` em `config/settings.yaml`). Exemplo, São Carlos, anos finais, ano letivo de 2023: abandono de 0,87% na rede estadual, 0,21% na municipal e 0,0% na privada.

**Decisão:** em que etapa e rede concentrar a busca ativa e o reforço; se o território está melhor ou pior que a UF e o país.

## Q3 — Turmas e docentes (slice and dice)

**Pergunta:** em um município, quantas turmas e quantos docentes cada rede mantém em cada etapa, ano a ano?

**Operação:** *slice* fixa o município; *dice* restringe etapas (por exemplo, anos finais e médio) e dependências (estadual e municipal) e abre por ano. A soma de docentes conta vínculos professor-escola e não se faz entre etapas. Exemplo, São Carlos, 2024: a rede estadual mantém 260 turmas e 578 vínculos docentes nos anos finais e 217 turmas e 525 vínculos no médio.

**Decisão:** contratação de professores e abertura de turmas; comparação do que cada rede sustenta.

## Q4 — Quem atende cada etapa (pivot)

**Pergunta:** que parcela das matrículas de cada etapa é atendida por cada rede, e como esse quadro mudou ao longo dos anos?

**Operação:** *pivot*, que só reorienta a visão dos mesmos dados: etapas nas linhas e dependências nas colunas; o giro leva as dependências para as linhas e os anos para as colunas. Exemplo, São Carlos, 2024, anos finais: estadual 8.112, municipal 847, privada 3.233.

**Decisão:** repartição de responsabilidades entre município, estado e rede privada; planejamento de expansão por rede.

## Q5 — Priorização de escolas (drill-across)

**Pergunta:** quais escolas combinam IDEB baixo, distorção ou abandono elevados e muitas disciplinas dadas por professores sem a formação adequada?

**Operação:** *drill-across* entre as estrelas 2, 4 e 5, juntadas por escola, etapa e ano (atributos `coEntidade`, `etapaDetalhada` e `ano`). A formação inadequada é a soma de `pcDocencias` fora do grupo 1. No nível da escola, as medidas já estão no grão e não precisam de peso; os pesos das estrelas 1 e 3 entram só quando a lista é resumida por rede ou município. Só etapas com IDEB (anos iniciais, anos finais e médio). Em São Carlos, 24 escolas de anos finais têm as quatro medidas em 2023.

**Decisão:** lista priorizada de escolas para apoio pedagógico, formação continuada e busca ativa.

## Q6 — Cobertura de vagas (drill-across)

**Pergunta:** qual a taxa de escolarização bruta (matrículas da etapa ÷ população na faixa etária de referência) por etapa e município, e onde ela é menor?

**Operação:** a estrela 1 sobe de escola para município; as estrelas 1 e 6 se juntam pelo município (`codMunicipio`), pela ligação entre etapa e faixa etária e pelo ano, fixado em 2022, o único com população. Exemplo, São Carlos, 2022: creche 57,3%, pré-escola 90,9%, anos iniciais 105,0%, anos finais 106,0%, médio 105,7%. A taxa bruta pode passar de 100% (alunos com atraso e de outros municípios); só valores abaixo de 100% indicam cobertura incompleta.

**Decisão:** onde construir creches e escolas; acompanhamento das metas de atendimento do PNE (a taxa bruta é aproximação, porque o PNE usa a idade do aluno, que o Censo público não traz).

## Q7 — Salas e equipamentos (drill-across)

**Pergunta:** quantas turmas e quantos alunos há por sala de aula utilizada, e quantos alunos por equipamento multimídia, em cada rede e município?

**Operação:** *drill-across* entre as estrelas 1, 3 e 7 pelas dimensões `tempo` e `escola`; as razões são calculadas depois de somar numerador e denominador. Como a sala é usada em vários turnos, matrículas por sala sozinha engana (São Carlos, 2024: 43,9 na rede estadual, 27,2 na municipal, 16,5 na privada); turmas por sala mostra quantos turnos a sala sustenta e é a leitura principal.

**Decisão:** onde faltam salas e equipamentos e onde investir em ampliação.

## Q8 — Infraestrutura e resultado (slice and dice com a bugiganga)

**Pergunta:** como o IDEB e a taxa de abandono variam conforme o perfil de infraestrutura da escola (biblioteca, laboratório, quadra, internet, banda larga, alimentação) em cada rede?

**Operação:** *slice* fixa o território e o ano; *dice* restringe rede e etapa e abre o resultado pelas combinações de indicadores da dimensão `infraestrutura`. Em São Carlos, as 28 escolas de anos finais do arquivo do IDEB, com os indicadores do Censo de 2023, se distribuem em 8 combinações, por isso a consulta é mais informativa por UF ou país.

**Decisão:** onde investir em infraestrutura primeiro; comparação descritiva, não prova de causa.

## Parâmetros

| Parâmetro | Significado | Exemplo |
|---|---|---|
| `:nivel` | `brasil`, `uf` ou `municipio` | `municipio` |
| `:codigo` | código IBGE do território | `3548906` |
| `:ano`, `:ano_ini`, `:ano_fim` | período | `2024` |
