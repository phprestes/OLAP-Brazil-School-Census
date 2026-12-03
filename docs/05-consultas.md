# Consultas OLAP

São 8 consultas, as mesmas do relatório 02 (Seção 6, com o SQL, a tabela e o gráfico de cada uma no Apêndice C), implementadas em `src/sql/03_consultas.sql`. O arquivo tem um bloco por consulta (`Q1a`, `Q1b`, `Q2`, `Q3`, `Q4a`, `Q4b`, `Q5`, `Q6`, `Q7`, `Q8`). `src/pipeline/07_consultas.py` executa cada bloco, grava o resultado em `resultados/<Qx>.csv` gera o gráfico em `docs/relatorio/02/figuras/<Qx>.png` e grava o SQL e a tabela de cada consulta em `docs/relatorio/02/consultas/` (`<Qx>.sql` e `<Qx>.tex`), que o apêndice do relatório inclui. Os gráficos seguem as regras do painel e dos slides: o título afirma a conclusão, calculada a partir do resultado; o que o título destaca fica em roxo e o contexto em cinza; cada rede tem cor fixa; a Q8 omite os perfis com menos de 10 escolas, os de banda larga não informada e a rede federal. O painel interativo (última seção) roda as mesmas consultas para o município e o ano escolhidos.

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

**Território.** O recorte fica em variáveis do psql no topo de `03_consultas.sql`: `cod_municipio` (padrão São Carlos, 3548906), `uf` (padrão SP) e `ano` (padrão NULL, o último ano). Outro recorte: `psql -d censo_dw -v cod_municipio=3550308 -v ano=2023 -f src/sql/03_consultas.sql`. Com só SP carregado, o topo da hierarquia geográfica é o "total carregado", que coincide com a UF; com todas as UFs carregadas, o mesmo nível é o país. Os números de exemplo abaixo foram levantados nos arquivos oficiais na 1ª entrega; os da carga atual estão no relatório 02.

## Q1: distribuição das matrículas no território (drill-down e roll-up)

**Pergunta:** quantas matrículas cada etapa tem e onde elas se concentram, do total carregado ao município?

**Operação:**
- **Q1a:** *roll-up* em `localizacao` (município → UF → total carregado), com `ROLLUP (uf, municipio)`, por nível de ensino.
- **Q1b:** *drill-down* em `etapa` (nível → etapa detalhada) em São Carlos.

`qtMatriculas` é aditiva e é somada em cada nível. Exemplo, São Carlos, 2024: fundamental 28.258 matrículas, das quais 16.066 nos anos iniciais e 12.192 nos anos finais.

## Q2: abandono e distorção por rede comparados à UF (roll-up)

**Pergunta:** a taxa de abandono e a de distorção nos anos finais, por rede e ano, no município são piores que no estado?

**Operação:** *roll-up* das taxas da escola para município e UF, na hierarquia de `localizacao`, mantendo a abertura por `dependencia` e por ano. As taxas são não aditivas: em cada nível, entram como média ponderada por `qtMatriculas` da mesma linha, sem as linhas com taxa nula. O gráfico mostra a distorção (em cima) e o abandono (embaixo), nas redes municipal e estadual. Exemplo, São Carlos, anos finais, ano letivo de 2023: abandono de 0,87% na rede estadual, 0,21% na municipal e 0,0% na privada.

## Q3: turmas e docentes por rede e etapa num município (slice and dice)

**Pergunta:** quantas turmas e vínculos docentes as redes estadual e municipal mantêm nos anos finais e no médio, ano a ano?

**Operação:**
- *slice:* município = São Carlos;
- *dice:* etapas = anos finais e médio; redes = estadual e municipal; anos = todos os carregados.

`qtDocentes` é somada só dentro de cada etapa. O gráfico mostra os vínculos docentes da rede estadual, com as turmas sob cada ano; a rede municipal fica na tabela. Exemplo, São Carlos, 2024: a rede estadual tem 260 turmas e 578 vínculos nos anos finais, e 217 turmas e 525 vínculos no médio.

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
- A lista é ordenada pelo IDEB e depois pelo abandono, e só entram escolas com as quatro medidas: IDEB, abandono, distorção e formação docente.

Exemplo, São Carlos, 2023: 24 escolas de anos finais com as quatro medidas.

## Q6: taxa de escolarização bruta (drill-across)

**Pergunta:** qual a razão matrículas da etapa ÷ população na faixa etária da etapa, por município, em 2022?

**Operação:** *drill-across* entre `qtMatriculas` (estrela 1) e `qtPessoas` (estrela 4).
- Cada estrela é agregada em separado por município, faixa de idade da etapa e ano 2022.
- Os resultados são juntados por `chaveLocalizacao` e pela faixa: `etapa.faixaEtariaReferencia` = `faixaEtaria.faixaEscolar`.
- O ano é comparado pelo atributo `tempo.ano`, porque a matrícula aponta para 25/05/2022 e a população para 31/07/2022.
- A taxa é calculada depois das somas.

A taxa pode passar de 100%, porque conta alunos com atraso e alunos de outros municípios; só valores abaixo de 100% indicam cobertura incompleta. Exemplo, São Carlos, 2022: creche 57,3%, pré-escola 90,9%, anos iniciais 105,0%, anos finais 106,0%, médio 105,7%. Como métrica de referência, adota-se o **PNE 2026–2036 (Lei nº 15.388/2026)**: a creche (57,3%), embora superasse os 50% do plano 2014–2024, fica abaixo dos 60% da Meta 1.a (além de 100% da demanda manifesta), e a pré-escola (90,9%) fica abaixo da universalização (Meta 1.c).

## Q7: turmas e matrículas por sala e por equipamento (drill-across)

**Pergunta:** quantas turmas cada sala sustenta e quantos alunos dividem cada equipamento multimídia, por rede?

**Operação:** *drill-across* entre `qtTurmas` e `qtMatriculas` (estrela 1) e `qtSalasUtilizadas` e `qtEquipMultimidia` (estrela 5), pelas chaves de `tempo` e `localizacao` e pela rede.
- Cada estrela é somada em separado por rede, em São Carlos, no último ano.
- As razões são calculadas depois das somas.
- Cada razão usa só as escolas que informaram o seu denominador (salas > 0, ou equipamentos não nulos), para numerador e denominador virem do mesmo conjunto de escolas.

Como a sala é usada em mais de um turno, turmas por sala é a leitura principal. Exemplo de matrículas por sala, São Carlos, 2024, levantado nos arquivos na 1ª entrega: 43,9 na rede estadual, 27,2 na municipal e 16,5 na privada; a carga atual dá 44,7, 27,2 e 16,0.

## Q8: desempenho e abandono por perfil de infraestrutura (drill-across)

**Pergunta:** escolas com e sem biblioteca e banda larga têm IDEB e abandono diferentes, em cada rede?

**Operação:** *drill-across* entre `taxaAbandono` (estrela 1) e `ideb` (estrela 2).
- As estrelas são comparadas pelos atributos `temBiblioteca` e `temBandaLarga` da dimensão compartilhada `infraestrutura`, e pela rede.
- Cada estrela é agregada em separado por perfil e rede, com média ponderada por `qtMatriculas`, e os resultados são juntados pelo perfil e pela rede.
- Território (SP), etapa (anos finais) e edição (a última do IDEB) são só filtros de *slice and dice*.

A comparação é descritiva, não prova de causa. Perfis com uma ou duas escolas devem ser lidos com cautela.

## Painel das consultas

O painel é um app Dash separado do pipeline, em `src/painel/`. Ele consulta o PostgreSQL ao vivo e mostra as oito consultas para o **município e o ano** escolhidos, a quem decide no município. Uma segunda aba, **Explorar o cubo**, deixa todas as dimensões livres (ver "Explorador do cubo", abaixo). Sobe com `make painel` (Docker Compose), num banco próprio, `censo_dw_painel`, que o serviço `carga` preenche com os mesmos `01_criar_tabelas.sql` e `02_carregar.sql` do passo C1. Para desenvolver, `make painel-local` roda o app contra o banco local. A execução está no `README.md`.

**Mesmo SQL do relatório.** O app não tem cópia das consultas: lê os blocos de `src/sql/03_consultas.sql` e troca as variáveis do psql (`:cod_municipio`, `:'uf'`, `:ano`) por parâmetros do psycopg. Sem filtro, o recorte é o do relatório (São Carlos, SP, último ano), e os números são os das figuras. Testes de integração conferem que o app e o `psql` devolvem o mesmo resultado no recorte padrão e em outro recorte. O ano escolhido vale assim:

| Consulta | Ano |
|---|---|
| Q1, Q4a, Q7 | o ano escolhido (retrato); sem ele, o último carregado |
| Q2, Q3, Q4b | todos os anos; o escolhido fica destacado no gráfico |
| Q5 | a última edição do IDEB com formação docente até o ano escolhido; a nota diz qual |
| Q8 | a última edição do IDEB até o ano escolhido, na UF do município |
| Q6 | sempre 2022, ano do Censo Demográfico; a nota avisa que o filtro não se aplica |

Q5 e Q8 calculam o ano de referência uma vez só (`WITH ref AS MATERIALIZED`): sem isso, o PostgreSQL recalculava o máximo a cada linha, e a Q5 levava 64 s em São Paulo e 2 s em São Carlos, em vez de menos de meio segundo.

As consultas viram capítulos, na ordem das perguntas P1 a P6 do relatório e dos slides: retrato (Q1), vagas (Q6), quem atende (Q4), professores e turmas (Q3), salas e equipamentos (Q7), atraso e abandono (Q2), escolas prioritárias (Q5) e infraestrutura (Q8). Cada capítulo segue o mesmo roteiro de storytelling com dados:

| Parte | Regra |
|---|---|
| Rótulo | a consulta, o tema e o recorte (território, etapa, ano ou edição do IDEB), por exemplo "Q5 · Escolas prioritárias · São Carlos · anos finais · IDEB 2025" |
| Título | a conclusão em uma frase, calculada dos dados do recorte (nunca um número fixo no código), com a mesma regra do gráfico do relatório; o território e o ano que o título não diz ficam no rótulo |
| Gráfico | destaca o que o título afirma, na cor de destaque, e só essa barra traz o número; o contexto fica em cinza |
| Decisão | a decisão de gestão que o capítulo apoia |
| Tabela | os mesmos números do gráfico, para ler sem cor nem mouse |
| Nota | a operação OLAP e as tabelas de fatos envolvidas |

O título não afirma mais do que os dados sustentam:

- **Q2:** fala da distorção idade-série (alunos atrasados) da rede municipal, como no relatório: diz se ela cai ou sobe e se fica abaixo ou acima da média da UF, e desde quando fica acima. Usa só os anos até o escolhido; sem rede municipal, o título só descreve o gráfico.
- **Q3:** fala da rede estadual, que tem a maior parte das turmas públicas dos anos finais e do médio: a variação dos vínculos de professores e das turmas, do primeiro ano ao escolhido.
- **Q4:** cita, por etapa, a rede com mais da metade das matrículas; a EJA fica fora do título, e as etapas sem rede majoritária (como os anos iniciais) não entram.
- **Q5:** concorda em número ("1 escola", "nenhuma escola"). Com menos de 4 escolas de anos finais com IDEB, as medianas caem sobre as próprias escolas, e o capítulo vira um aviso.
- **Q6:** lê a taxa bruta como matrículas em relação à população da idade, não como cobertura, porque ela inclui alunos fora da idade e de outros municípios. O título cita todas as etapas abaixo de 100% e o ano do Censo Demográfico (2022).
- **Q7:** redes a menos de 0,05 turma por sala da maior contam como empate, são destacadas juntas e entram no título pela média; as demais aparecem como faixa.
- **Q8:** é um contexto da UF, não do município. O título compara o IDEB das escolas com e sem banda larga nas redes municipal e estadual; diferenças menores que 0,1 contam como "quase não muda".

As etapas e redes de cada consulta são as do relatório (por exemplo, anos finais em Q2, Q5 e Q8); os capítulos só trocam o município e o ano. Para variar etapa, rede, território ou qualquer outra dimensão, existe o explorador do cubo.

Interação:

- **Abas:** "Capítulos" (as oito consultas, abaixo) e "Explorar o cubo" (seção seguinte). A barra de município e ano só aparece na primeira.
- **Filtros:** município (com busca) e ano, numa barra que fica fixa no topo ao rolar. O recorte fica na URL (`?municipio=3548906&ano=2024`), para compartilhar uma visão; um valor inválido na URL volta ao padrão (São Carlos, último ano), e a URL é corrigida. O servidor confere de novo o município e o ano recebidos do navegador.
- **Drill-down na Q1:** clicar num nível de ensino mostra as suas etapas; "Voltar aos níveis" refaz o *roll-up*.
- **Legenda:** clicar numa rede a esconde ou mostra; passar o mouse sobre uma marca mostra o valor em formato brasileiro.
- **Sem dados:** um capítulo sem dados para o recorte (por exemplo, sem edição do IDEB até o ano) mostra um aviso no lugar do gráfico; com o banco fora do ar, a página diz isso em vez de ficar vazia.

Convenções visuais:

- **Cor e ordem fixas por rede** em todo o painel: Estadual, Municipal, Privada e Federal ocupam sempre as mesmas quatro cores, de uma paleta validada para daltonismo, e aparecem nessa ordem nas legendas.
- **Sem eixo duplo.** Medidas de escalas diferentes (turmas e matrículas por sala; IDEB e abandono) ficam em gráficos lado a lado.
- **Comparações com muitas séries viram painéis pequenos com a mesma escala:** a Q2 tem um painel por rede, com a rede municipal primeiro, e a Q3, um por etapa.
- **Q5:** as escolas prioritárias ficam na cor de destaque, com o nome ao lado (até 5, das de maior abandono para baixo, pulando as que ficariam na mesma altura de outro nome), e as demais em cinza; a área do ponto é a matrícula. O percentual de docências fora do grupo 1, que na figura do relatório é a cor, fica no tooltip e na tabela, para a cor servir só ao destaque.
- **Q8:** os perfis têm nomes curtos no gráfico ("Biblioteca e banda larga", "Só biblioteca", "Só banda larga", "Nenhum dos dois"), e o IDEB vem antes do abandono, porque é dele que o título fala.
- **Eixos** em formato brasileiro (10.000; 1,5), sem abreviações como "10k".
- A Q4b tem as redes nas linhas e os anos de 2015 a 2025 nas colunas, e os anos sem dados saem do gráfico.
- **Na Q8, o gráfico usa o mesmo filtro do relatório:** perfis com menos de 10 escolas, de banda larga não informada e das redes federal e privada saem do gráfico, mas continuam na tabela, para que uma ou duas escolas não pareçam uma tendência.

**Acesso.** No compose, o app conecta como `painel_leitura`, um papel só com `SELECT`, recriado a cada carga porque `01_criar_tabelas.sql` apaga as permissões junto com as tabelas; `make painel-local` usa o usuário do desenvolvedor. Cada consulta tem limite de 30 s (`statement_timeout`). As senhas ficam em `src/painel/.env`, fora do git (modelo em `src/painel/.env.exemplo`), e a porta só abre em `localhost`.

### Explorador do cubo

As oito consultas fixam a etapa, a rede e o território de cada pergunta. A aba **Explorar o cubo** do painel mostra que o modelo não depende dessas escolhas. Nela se escolhem:

- uma das cinco estrelas;
- uma medida da estrela;
- um atributo nas linhas e, se quiser, outro nas colunas;
- filtros sobre qualquer atributo das dimensões da estrela.

O app monta o SQL e o executa ao vivo. O código fica em `src/painel/cubo.py` (catálogo) e `src/painel/explorador.py` (SQL, operações e tela).

**Atributos.** São os de [`02-modelagem.md`](02-modelagem.md), Seção 2, com estas exceções:

- `nomeEscola` fica de fora, por ter milhares de valores;
- dia, mês, trimestre e semestre ficam de fora, porque cada fato tem uma data só por ano;
- o município aparece com a UF ("São Carlos (SP)"), para não misturar municípios homônimos;
- os indicadores da `infraestrutura` aparecem como Sim, Não e Não informado.

| Hierarquia (*drill-down* →) | Dimensão |
|---|---|
| região → UF → município | `localizacao` |
| nível → etapa | `etapa` |
| esfera → rede | `escola` |
| fase → ano | `tempo` |
| faixa escolar → idade | `faixaEtaria` |

**Agregação.** Cada medida segue a regra de [`02-modelagem.md`](02-modelagem.md), Seção 3:

- **soma:** matrículas, turmas, vínculos docentes, pessoas, salas e equipamentos;
- **média ponderada pelas matrículas da mesma linha:** as taxas da estrela 1;
- **média ponderada pelas matrículas de `atendimentoEscolar` na mesma escola, etapa e ano:** IDEB e notas (estrela 2), na mesma junção da Q8;
- **média ponderada pelas turmas de `atendimentoEscolar`:** `pcDocencias` (estrela 3).

Nas médias, as linhas sem valor ou sem peso ficam de fora. O SQL agrupa com `GROUP BY CUBE (linhas, colunas)`, então os totais da tabela seguem a mesma regra das células. O total de uma taxa, por exemplo, também é uma média ponderada.

**Recusas.** Uma medida semiaditiva só é calculada quando o atributo pelo qual ela não se soma está fixo, isto é, nas linhas, nas colunas ou num filtro de um valor só:

| Medida | Precisa fixar |
|---|---|
| vínculos docentes (`qtDocentes`) | a etapa e o ano |
| `pcDocencias` | o grupo de adequação (os grupos somam 100% na escola) |
| pessoas, salas e equipamentos (estoques) | o ano |

Com o atributo solto, a consulta não roda, e a tela explica o motivo e como resolver. O total que colapsaria esse atributo (por exemplo, o total entre etapas dos vínculos docentes) sai em branco ("–"). Matrículas e turmas somadas entre anos são calculadas, mas com um aviso: a soma conta registros de vários Censos, não alunos distintos.

**Operações na tela.** O estado inicial mostra matrículas por nível e rede no último ano. Cada ação mostra o nome da operação OLAP que ela fez:

| Ação | Operação |
|---|---|
| clicar num valor sublinhado das linhas (tabela ou gráfico) | *drill-down*: desce um nível da hierarquia e filtra o valor clicado |
| "Subir (roll-up)" | *roll-up*: sobe um nível e solta o filtro do nível de cima |
| "Girar (pivot)" | *pivot*: troca linhas e colunas |
| filtro com um valor | *slice* |
| filtro com vários valores | *dice* |
| trocar a estrela | as linhas, colunas e filtros que a nova estrela não tem saem; a medida volta à primeira da estrela; um filtro de ano que a nova estrela não tem vira o último ano dela (a população só tem 2022; o IDEB, os anos de edição) |

Os filtros ativos aparecem como etiquetas, e o "×" de cada uma o remove. A tela traz a consulta descrita em palavras, o gráfico, a tabela dinâmica com totais e o SQL gerado com os parâmetros. O gráfico é de linhas quando as linhas são anos e de barras nos demais casos; a rede tem as cores fixas do painel.

**Limites.** A tabela mostra até 200 linhas e 12 colunas, e o gráfico, até 30 categorias e 8 séries (o máximo de cores distintas da paleta). Acima disso, ficam as de maior total, e a tela diz quantas foram omitidas; os totais incluem todas. Cada consulta tem o mesmo limite de 30 s das outras.

**Segurança.** Estrelas, medidas e atributos vêm de uma lista fechada no catálogo. O navegador manda só identificadores dessa lista; um identificador fora dela, ou de outra estrela, faz a consulta não ser executada. Os valores dos filtros vão como parâmetros do psycopg, nunca como texto SQL.

**Paridade.** Testes de integração (`tests/integracao/test_painel.py`) conferem que o explorador devolve os mesmos números das consultas do relatório:

- Q1b: matrículas por nível;
- Q4a: matrículas por etapa e rede;
- Q2: distorção e abandono por rede e ano, nos anos finais;
- Q3: vínculos docentes por rede e ano.

Eles também rodam uma consulta por estrela com o papel somente leitura do app.
