# Glossário

Termos que aparecem na documentação.

| Termo | Significado |
|---|---|
| **INEP** | Instituto Nacional de Estudos e Pesquisas Educacionais Anísio Teixeira, autarquia do MEC que produz as estatísticas e avaliações da educação. |
| **Censo Escolar** | Levantamento anual obrigatório de todas as escolas de educação básica, públicas e privadas. A Matrícula Inicial ocorre no início do ano letivo (referência: última quarta-feira de maio) e a Situação do Aluno ao final. |
| **Microdados** | Arquivos públicos do Censo. Desde a divulgação reestruturada por causa da LAI e da LGPD, são ao **nível de escola** (contagens por escola), não de aluno. |
| **`CO_ENTIDADE`** | Código INEP da escola; chave de ligação entre as tabelas do Censo e os Indicadores. |
| **Indicadores Educacionais** | Indicadores calculados pelo INEP a partir do Censo, publicados por escola, município, UF e Brasil. |
| **TDI** | Taxa de Distorção Idade-Série: percentual de alunos de uma série com idade superior à recomendada. O INEP considera 7 anos a idade adequada de ingresso no ensino fundamental; o aluno está em distorção quando completa dois anos ou mais acima da idade adequada da série. Fórmula: matrículas na série com idade acima da recomendada ÷ matrículas totais na série × 100. |
| **Taxas de rendimento** | Aprovação, reprovação e abandono, como percentual da matrícula total (saldo final da matrícula inicial). O rendimento só é apurado no Censo do ano seguinte. |
| **AFD** | Indicador de Adequação da Formação Docente (Nota Técnica INEP nº 020/2014): percentual das docências (cada professor em cada disciplina e turma) de cada escola e etapa em cinco grupos de adequação da formação à disciplina; o grupo 1 é a formação adequada. |
| **ICG** | Indicador de Complexidade de Gestão da Escola: nível de 1 a 6 por escola. |
| **Taxa de escolarização bruta** | Matrícula total em uma etapa dividida pela população na faixa etária adequada à etapa (item C.3 do Dicionário de Indicadores do INEP); pode passar de 100%. |
| **SAEB** | Sistema de Avaliação da Educação Básica: provas de língua portuguesa e matemática (e, em algumas séries, ciências) e questionários de contexto, bienal, aplicado a estudantes de escolas públicas e privadas; a participação e a amostragem variam por edição, e os microdados trazem pesos amostrais. |
| **IDEB** | Índice de Desenvolvimento da Educação Básica, de 0 a 10, criado em 2007; combina desempenho no SAEB com fluxo escolar (aprovação, do Censo). Resultados existem por escola, município, UF e Brasil. |
| **INSE** | Indicador de Nível Socioeconômico: construído a partir dos questionários do SAEB; classifica escolas e alunos em grupos de nível socioeconômico. |
| **Sedap** | Serviço de Acesso a Dados Protegidos do INEP: acesso controlado, para fins institucionais ou científicos, a bases com dados protegidos (por exemplo, dados individuais). |
| **LAI / LGPD** | Lei de Acesso à Informação (12.527/2011) e Lei Geral de Proteção de Dados Pessoais (13.709/2018); motivam a divulgação dos microdados apenas ao nível de escola. |
| **Máscara (SAEB)** | Código fictício que substitui os códigos reais de escola e município nos microdados do SAEB. |
| **SIDRA** | Sistema IBGE de Recuperação Automática: banco de tabelas do IBGE, consultável pelo site ou por API; a tabela 9514 traz a população do Censo 2022 por município e idade simples. |
| **Medalhão** | Organização em camadas: Bronze (fonte como foi publicada), Silver (dados limpos e padronizados), Gold (modelo para análise). |
| **Lakehouse** | Arquitetura que combina o armazenamento barato de arquivos de um *data lake* com tabelas transacionais de um *data warehouse*. |
| **Grão** | O que exatamente uma linha da tabela de fatos representa. |
| **Dimensão conformada** | Dimensão com a mesma chave, atributos e hierarquia em todas as estrelas que a usam. |
| **Dimensão degenerada** | Identificador mantido na tabela de fatos, sem tabela de dimensão própria (por exemplo, número da transação). |
| **Dimensão bugiganga (*junk*)** | Dimensão pequena que agrupa várias flags de baixa cardinalidade. |
| **Dimensão conformada reduzida** | Versão de uma dimensão com só os níveis mais altos da hierarquia, com os mesmos nomes e valores (aqui, `localizacao` e `unidadeFederacao` em relação a `escola`); permite o *drill-across* entre estrelas de grãos diferentes. |
| **Dimensão com vários papéis** | Uma única tabela de dimensão referenciada mais de uma vez pela tabela de fatos, uma vez por papel (avaliada para `tempo` e não usada: o modelo guarda o tipo de ano na própria dimensão). |
| **Minidimensão** | Dimensão separada com atributos que mudam com frequência ou são muito analisados (aqui, `infraestrutura` e `perfilAluno`). |
| **Fato sem fato** | Tabela de fatos sem medida numérica; registra apenas a ocorrência. |
| **Aditivo, semiaditivo, não aditivo** | Medida que se soma em todas as dimensões; só em algumas (por exemplo, não no tempo ou não entre etapas); ou em nenhuma (taxas, médias). |
