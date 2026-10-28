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
| **SAEB** | Sistema de Avaliação da Educação Básica: provas de língua portuguesa e matemática, bienal. Seus microdados mascaram escola e município e não entram no modelo; as notas entram já calculadas por escola, no IDEB. |
| **IDEB** | Índice de Desenvolvimento da Educação Básica, de 0 a 10: nota padronizada do SAEB (N) vezes o indicador de rendimento (P). O INEP publica o valor por escola, rede, município, UF e Brasil. |
| **LAI / LGPD** | Lei de Acesso à Informação (12.527/2011) e Lei Geral de Proteção de Dados Pessoais (13.709/2018); motivam a divulgação dos microdados apenas ao nível de escola. |
| **SIDRA** | Sistema IBGE de Recuperação Automática: banco de tabelas do IBGE, consultável por API; a tabela 9514 traz a população do Censo 2022 por município e idade simples. |
| **Medalhão** | Organização em camadas: Bronze (fonte como foi publicada), Silver (dados limpos e padronizados), Gold (modelo para análise). |
| **Lakehouse** | Arquitetura que combina o armazenamento de arquivos de um *data lake* com tabelas transacionais de um *data warehouse*. |
| **Grão** | O que exatamente uma linha da tabela de fatos representa. |
| **Dimensão conformada** | Dimensão com os mesmos atributos, hierarquias e valores em todas as estrelas que a usam; permite o *drill-across*. `localizacao` é a versão reduzida da hierarquia geográfica de `escola`, a partir do município. |
| **Dimensão bugiganga (*junk*)** | Dimensão pequena que agrupa indicadores de baixa cardinalidade; aqui, `infraestrutura`. |
| **Dimensão que muda lentamente** | Dimensão cujos atributos mudam às vezes; aqui, `escola` ganha uma nova tupla a cada versão cadastral. |
| **Dimensão degenerada** | Identificador mantido na tabela de fatos, sem tabela de dimensão própria; não usada no modelo. |
| **Fato sem fato** | Tabela de fatos sem medida numérica, que registra só a ocorrência; não usada no modelo. |
| **Aditivo, semiaditivo, não aditivo** | Medida que se soma em todas as dimensões; só em algumas (por exemplo, não no tempo ou não entre etapas); ou em nenhuma (taxas, médias). |
