# Consultas OLAP

São 10 consultas, especificadas em linguagem natural e implementadas em `sql/queries/`. As cinco primeiras cobrem o que o enunciado exige (2 *roll-up/drill-down*, 1 *slice and dice*, 1 *pivot*, 1 *drill-across*); as cinco seguintes usam as estrelas adicionais. Cada consulta parte de uma **decisão** que um gestor precisa tomar, e não de um recorte técnico. Todas recebem o território como parâmetro (nível e código), de acordo com [`escopo-geografico.md`](escopo-geografico.md); os exemplos usam São Carlos (código IBGE 3548906) só como ilustração.

Definições usadas, do material de aula:

| Operação | Definição |
|---|---|
| *drill-down* | analisa os dados em níveis de agregação progressivamente mais detalhados (menor granularidade) |
| *roll-up* | analisa os dados em níveis de agregação progressivamente menos detalhados (maior granularidade) |
| *slice and dice* | restringe os dados a um subconjunto: *slice* é o corte para um valor fixo; *dice* é a seleção de faixas de valores |
| *pivot* | reorienta a visão multidimensional dos dados, oferecendo diferentes perspectivas dos mesmos dados |
| *drill-across* | compara medidas numéricas distintas, relacionadas entre si, por meio de pelo menos uma dimensão em comum |

| # | Operador | Estrelas | Decisão que apoia |
|---|---|---|---|
| Q1 | roll-up / drill-down | 1 | planejar vagas |
| Q2 | roll-up | 2 (pesos da 1) | focar a política de fluxo escolar |
| Q3 | slice and dice | 3 | dimensionar turmas e professores |
| Q4 | pivot | 1 | repartir a responsabilidade entre redes |
| Q5 | drill-across | 1, 2, 4, 5 | priorizar escolas para intervenção |
| Q6 | drill-across com população | 1, 7 | medir a cobertura de vagas |
| Q7 | consulta de ausência (fato sem fato) | 6, 7 | localizar desertos de oferta |
| Q8 | slice and dice com dimensão bugiganga | 2, 4 | orientar investimento em infraestrutura |
| Q9 | roll-up | 8 | combater desigualdades de aprendizagem |
| Q10 | drill-across | 1, 3, 9 | dimensionar salas e equipamentos |

## Q1 — Oferta e demanda de vagas (drill-down e roll-up)

**Pergunta:** como as matrículas se distribuem por etapa no território, indo do país até a escola e do nível de ensino até a etapa?

**Operação:** percorre **duas hierarquias**, uma em cada dimensão. (1) Geográfica, dentro de `escola`: escola ≺ município ≺ UF ≺ região ≺ país; o *drill-down* vai do país à UF, ao município e à escola. (2) De etapa, na dimensão `etapa`: série ≺ etapa detalhada ≺ nível ≺ Educação Básica; o *drill-down* vai, por exemplo, do ensino fundamental para anos iniciais e anos finais; a abertura por série só existe nos arquivos do Censo de 2023 em diante. Exemplo, São Carlos, 2024: fundamental 28.258 matrículas, que se abrem em anos iniciais 16.066 e anos finais 12.192. O sentido inverso é *roll-up*.

**Decisão:** quantas vagas e turmas abrir ou fechar em cada etapa; onde a demanda cresce ou encolhe; que escolas concentram cada etapa.

## Q2 — Onde a trajetória escolar falha (roll-up e drill-down)

**Pergunta:** qual a taxa média de distorção idade-série e de abandono por dependência administrativa e etapa, por ano, no território, comparada à da UF e à do país?

**Operação:** *roll-up* de escola para município, UF, região e país (hierarquia de `escola`), com a abertura por dependência; o sentido inverso (*drill-down*) leva de volta às escolas. As taxas são razões e a média é ponderada pelas matrículas da estrela 1, da mesma escola, etapa e ano (o ano letivo *t* junta com o Censo *t* pelo atributo `ano` da dimensão `tempo`). Exemplo, São Carlos, anos finais, ano letivo de 2023: abandono de 0,87% na rede estadual, 0,21% na municipal e 0,0% na privada.

**Decisão:** em que etapa e em que rede concentrar a busca ativa, o reforço e a correção de fluxo; verificar se o território está melhor ou pior que a UF e o país.

## Q3 — Capacidade instalada (slice and dice)

**Pergunta:** em um município, quantas turmas e quantos docentes cada rede mantém em cada etapa, ano a ano?

**Operação:** *slice* fixa o município; *dice* restringe etapas (por exemplo, anos finais e médio) e dependências (estadual e municipal) e abre por ano. A soma de `qtDocentes` entre escolas conta vínculos docente-escola, não pessoas; por isso a consulta não soma docentes entre etapas e apresenta o total como vínculos.

**Decisão:** dimensionar contratação de professores, salas e turmas; identificar etapas sem cobertura de docentes; comparar o que cada rede sustenta.

## Q4 — Quem atende cada etapa (pivot)

**Pergunta:** que parcela das matrículas de cada etapa é atendida por cada rede, e como esse quadro mudou ao longo dos anos?

**Operação:** *pivot*, que só **reorienta a visão** dos mesmos dados, sem mudar o nível de agregação nem o filtro: as etapas ficam nas linhas e as dependências nas colunas, e o giro leva as dependências para as linhas e os anos para as colunas. Exemplo, São Carlos, 2024, anos finais: estadual 8.112, municipal 847, privada 3.233. A participação percentual da rede é uma medida derivada exibida na matriz; ela não faz parte do *pivot*.

**Decisão:** repartição de responsabilidades entre município, estado e rede privada (por exemplo, municipalização do fundamental e do infantil), pactuação de transporte e repasses e planejamento de expansão por rede.

## Q5 — Priorização de escolas (drill-across)

**Pergunta:** quais escolas combinam IDEB baixo, distorção ou abandono altos e muitas disciplinas dadas por professores sem a formação adequada (AFD fora do grupo 1)?

**Operação:** *drill-across* entre as estrelas 2 (rendimento e distorção), 4 (desempenho escolar), 5 (formação docente) e 1 (matrículas, para os pesos). Cada estrela é agregada em separado ao nível escola × etapa × ano e depois juntada pelas dimensões Escola, Etapa e Tempo. Vale para as etapas que têm IDEB (anos iniciais, anos finais e médio). O IDEB vem do arquivo da edição de 2025, que traz todas as edições. Em São Carlos, 24 escolas de anos finais têm as quatro medidas em 2023.

**Decisão:** lista priorizada de escolas para intervenção (apoio pedagógico, formação continuada de professores, busca ativa, reforço de equipe).

## Q6 — Cobertura de vagas (drill-across com população)

**Pergunta:** qual a taxa de escolarização bruta (matrículas da etapa ÷ população na faixa etária de referência) por etapa e município, e onde ela é menor?

**Operação:** *drill-across* entre a estrela 1 (matrículas, subida até município) e a estrela 7 (população do Censo 2022): as medidas são comparadas pela dimensão conformada reduzida `localizacao` (os atributos de município de `escola` têm os mesmos valores), pela ligação entre `etapa` e `faixaEtaria` e pela dimensão `tempo`, fixada em 2022 nas duas estrelas, o único ano com população. Exemplo, São Carlos, 2022: creche 57,3%, pré-escola 90,9%, anos iniciais 105,0%, anos finais 106,0%, médio 105,7% (matrículas e população de 2022; a taxa bruta pode passar de 100%, porque a matrícula inclui alunos com atraso e de outros municípios). Valores acima de 100% não indicam sobra de vagas; só valores abaixo de 100% sugerem cobertura incompleta, e mesmo esses são indicativos, porque nem toda família busca vaga (na creche, por exemplo).

**Decisão:** onde construir creches e escolas, que municípios priorizar na expansão e como acompanhar as metas de atendimento do Plano Nacional de Educação (a taxa bruta é uma aproximação: o PNE mede atendimento com a idade do aluno, que o Censo público não traz).

## Q7 — Desertos de oferta (fato sem fato)

**Pergunta:** que municípios têm população na idade de uma etapa e nenhuma escola que a ofereça?

**Operação:** consulta de ausência: combina a população por faixa etária (estrela 7) com a estrela de oferta (estrela 6, sem medida) e retém os municípios sem linha de oferta para a etapa de referência. Como a flag de oferta equivale a haver matrícula na etapa, a mesma resposta sai da ausência de linha na estrela 1; a tabela sem fatos torna a cobertura explícita e a consulta mais simples (ver a ressalva em [`modelagem.md`](modelagem.md), seção 5). No nível de município, a consulta tende a devolver poucos casos; a ausência de oferta dentro do município exige a localização das escolas e a população por setor censitário (extensão).

**Decisão:** onde há necessidade de transporte escolar ou de abrir uma escola, especialmente para creche e ensino médio.

## Q8 — Infraestrutura e resultado (slice and dice usando a dimensão bugiganga)

**Pergunta:** como o IDEB e a taxa de abandono variam conforme o perfil de infraestrutura da escola (biblioteca, laboratório, quadra, internet, banda larga, alimentação) em cada rede?

**Operação:** a consulta é *slice and dice*; a bugiganga é a **dimensão** `infraestrutura`, que reúne indicadores booleanos da escola (biblioteca, laboratórios, quadra, internet, banda larga, alimentação…) em combinações. *Slice* fixa o território; *dice* restringe rede e etapa e abre o resultado por essas combinações, por exemplo escolas com biblioteca e banda larga contra escolas sem nenhuma das duas.

**Decisão:** onde investir em infraestrutura primeiro; é uma comparação descritiva, não uma prova de causa.

## Q9 — Desigualdade de aprendizagem (roll-up)

**Pergunta:** qual a diferença de proficiência em matemática e português entre grupos de cor/raça e de nível socioeconômico em cada UF, e como ela mudou nas edições do SAEB?

**Operação:** *roll-up* de UF para região e país (hierarquia de `unidadeFederacao`), comparando os grupos de `perfilAluno` em cada nível; vale por UF porque o SAEB mascara escola e município. A média de cada nível é ponderada por `somaPesosLp` ou `somaPesosMt` (soma dos pesos amostrais da disciplina), e não pelo número de alunos avaliados. Rede privada tem poucos alunos por UF na amostra, então suas médias por cor/raça têm pouca precisão.

**Decisão:** onde as desigualdades de aprendizagem são maiores, a que grupos dirigir políticas de equidade e como comparar o estado com os demais.

## Q10 — Capacidade física (drill-across)

**Pergunta:** quantas turmas e quantos alunos há por sala utilizada, e quantos alunos por equipamento multimídia, em cada rede e município?

**Operação:** *drill-across* entre a estrela 1 (matrículas), a estrela 3 (turmas) e a estrela 9 (salas e equipamentos), que se comparam pelas dimensões em comum `tempo` e `escola`. As razões são calculadas depois de somar numerador e denominador no nível pedido. Uma sala é usada em vários turnos, então matrículas por sala sozinha engana (São Carlos, 2024: 43,9 na rede estadual, 27,2 na municipal, 16,5 na privada); turmas por sala indica quantos turnos a sala sustenta e é a leitura principal.

**Decisão:** onde faltam salas e equipamentos e onde investir em ampliação.

## Parâmetros

| Parâmetro | Significado | Exemplo |
|---|---|---|
| `:nivel` | `brasil`, `uf` ou `municipio` | `municipio` |
| `:codigo` | código IBGE do território | `3548906` |
| `:ano`, `:ano_ini`, `:ano_fim` | período | `2024` |
