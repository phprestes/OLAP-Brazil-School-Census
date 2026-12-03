# Glossário

Termos que aparecem na documentação.

| Termo | Significado |
|---|---|
| **INEP** | Instituto Nacional de Estudos e Pesquisas Educacionais Anísio Teixeira, autarquia do MEC que produz as estatísticas e avaliações da educação. |
| **Censo Escolar** | Levantamento anual obrigatório de todas as escolas de educação básica, públicas e privadas. A Matrícula Inicial tem como referência a última quarta-feira de maio; a Situação do Aluno (rendimento) é coletada no Censo do ano seguinte. |
| **Microdados** | Arquivos públicos do Censo. Por causa da LAI e da LGPD, são ao **nível de escola** (contagens por escola), não de aluno. |
| **`CO_ENTIDADE`** | Código INEP da escola (8 dígitos); chave de ligação entre o Censo, os Indicadores e o IDEB (onde se chama `ID_ESCOLA`). |
| **Indicadores Educacionais** | Indicadores calculados pelo INEP a partir do Censo, publicados por escola, município, UF e Brasil. |
| **TDI** | Taxa de Distorção Idade-Série: percentual de alunos de uma série com dois anos ou mais acima da idade recomendada para ela (item D.2 do Dicionário de Indicadores). |
| **Taxas de rendimento** | Aprovação, reprovação e abandono, como percentual da matrícula no fim do ano letivo (item D.5 do Dicionário de Indicadores). |
| **AFD** | Indicador de Adequação da Formação Docente (Nota Técnica INEP nº 020/2014): percentual das docências de cada escola e etapa em cinco grupos de adequação da formação à disciplina; o grupo 1 é a formação adequada. |
| **Docência** | Unidade do AFD: um professor dando uma disciplina em uma turma. |
| **Vínculo docente** | Par professor-escola. A soma de docentes entre escolas conta vínculos, porque o mesmo professor pode atuar em mais de uma escola. |
| **Taxa de escolarização bruta** | Matrícula total em uma etapa dividida pela população na faixa etária adequada à etapa (item C.3 do Dicionário de Indicadores); pode passar de 100%. |
| **PNE (2026–2036)** | Plano Nacional de Educação aprovado pela Lei nº 15.388/2026 (decênio 2026–2036, em substituição ao PNE 2014–2024): define 19 objetivos e 73 metas, incluindo atender 100% da demanda manifesta por creche e, no mínimo, 60% das crianças de até 3 anos (Meta 1.a), universalizar a pré-escola (Meta 1.c) e o acesso dos 6 aos 17 anos (Meta 4.a), além da formação docente específica (Meta 17.a). |
| **SAEB** | Sistema de Avaliação da Educação Básica: provas de língua portuguesa e matemática, bienal. Seus microdados mascaram escola e município e não entram no modelo; as notas entram já calculadas por escola, no IDEB. |
| **IDEB** | Índice de Desenvolvimento da Educação Básica, de 0 a 10: nota padronizada do SAEB (N) vezes o indicador de rendimento (P). O INEP publica o valor por escola, rede, município, UF e Brasil. |
| **LAI / LGPD** | Lei de Acesso à Informação (12.527/2011) e Lei Geral de Proteção de Dados Pessoais (13.709/2018); motivam a divulgação dos microdados apenas ao nível de escola. |
| **SIDRA** | Sistema IBGE de Recuperação Automática: banco de tabelas do IBGE, consultável por API; a tabela 9514 traz a população do Censo 2022 por município e idade simples. |
| **Medalhão** | Organização do *lake* em camadas numeradas: `01_bronze` (fonte como foi publicada, mais cópia fiel em Parquet), `02_silver` (dados limpos, integrados e despivotados), `03_gold` (modelo dimensional). Ver [`04-arquitetura-medalhao.md`](04-arquitetura-medalhao.md). |
| **Lakehouse** | Arquitetura que guarda os dados em arquivos de um *data lake* (aqui, Parquet) organizados em camadas e entrega o resultado a um banco de consulta (aqui, o PostgreSQL, na camada *serving*). |
| **ELT** | *Extract, Load, Transform*: os arquivos são extraídos, carregados sem alteração (bronze) e só então transformados. |
| **Parquet** | Formato de arquivo colunar e comprimido; uma leitura traz só as colunas usadas. |
| **Serving** | Camada de consulta: o PostgreSQL que recebe a gold e responde às consultas Q1 a Q8. |
| **C4** | Modelo de diagramas de arquitetura de software (contexto, contêineres, componentes, código); o relatório 02 usa o nível de contêineres. |
| **Constelação de fatos** | Conjunto de esquemas estrela que compartilham dimensões; aqui, as 5 estrelas. |
| **Drill-across** | Operação que compara medidas de tabelas de fatos distintas por pelo menos uma dimensão em comum; cada estrela é agregada em separado e os resultados são juntados. |
| **Grão** | O que exatamente uma linha da tabela de fatos representa. |
| **Dimensão conformada** | Dimensão com os mesmos atributos, hierarquias e valores em todas as estrelas que a usam; permite o *drill-across*. Aqui, `tempo`, `escola`, `localizacao`, `etapa` e `infraestrutura`. |
| **Dimensão bugiganga (*junk*)** | Dimensão pequena que agrupa indicadores de baixa cardinalidade; aqui, `infraestrutura`. |
| **Dimensão que muda lentamente (SCD)** | Dimensão cujos atributos mudam às vezes. Na técnica 2 (tipo 2), cada mudança gera uma nova tupla com nova chave artificial; aqui, `escola` ganha uma versão quando nome, zona ou dependência mudam. |
| **Dimensão degenerada** | Identificador mantido na tabela de fatos, sem tabela de dimensão própria; não usada no modelo. |
| **Fato sem fato** | Tabela de fatos sem medida numérica, que registra só a ocorrência; não usada no modelo. |
| **Aditivo, semiaditivo, não aditivo** | Medida que se soma em todas as dimensões (`qtMatriculas`, `qtTurmas`); só em algumas (estoques como `qtPessoas` e salas não se somam no tempo; `qtDocentes` não se soma entre etapas); ou em nenhuma (taxas, notas, IDEB, `pcDocencias`). |
| **CUBE** | Cláusula do SQL (`GROUP BY CUBE (a, b)`) que agrega por todas as combinações dos atributos: as células `a × b`, os totais de `a`, os de `b` e o total geral. O explorador do painel a usa para os totais da tabela dinâmica, com a mesma regra de agregação das células. |
