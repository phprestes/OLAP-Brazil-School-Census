# Integração entre fontes

A integração é necessária quando o mesmo dado vem de fontes diferentes ou de anos com codificações diferentes. Este documento reúne as regras que a camada Silver aplica.

## 1. Chaves

| Entidade | Chave canônica | Onde aparece |
|---|---|---|
| Escola | `CO_ENTIDADE` (código INEP, 8 dígitos) | Censo, Indicadores (`Código da Escola`) |
| Município | código IBGE de 7 dígitos | Censo (`CO_MUNICIPIO`), Indicadores, IBGE |
| UF | `ID_UF`/código IBGE de 2 dígitos | todas; única geografia real do SAEB |

`ID_ESCOLA` do IDEB é o mesmo código INEP de `CO_ENTIDADE` (8 dígitos) [V]. As planilhas podem trazê-lo como número; o ETL padroniza para texto de 8 dígitos antes de comparar e procura o código em todas as versões da dimensão `escola`, não só no Censo mais recente: em São Carlos, a única escola de ensino médio do IDEB sem par no Censo de 2024 (SESI 106, 35115228) foi extinta em 2022 e casa com os Censos anteriores.

O SAEB **não** se junta ao Censo por escola nem por município: os códigos são máscaras (fictícios, iniciados em 6).

## 2. Padronização de valores

| Tema | Fontes e representações | Regra canônica |
|---|---|---|
| Dependência | Censo: código 1–4; Indicadores: texto (Estadual, Municipal…; em 2015, coluna `Rede`); SAEB: só pública/privada | `escola.dependencia` (federal, estadual, municipal, privada) e `esfera` (pública, privada); SAEB entra só em `esfera` |
| Cor/raça | Censo: colunas `QT_MAT_BAS_*`; SAEB: resposta `A`–`F` | não declarada, branca, preta, parda, amarela, indígena; SAEB `F` (não quero declarar) = não declarada; `.` e `*` = nulo. Terceiros relatam troca entre parda e amarela entre INEP e IBGE: testar |
| Sexo | colunas feminino/masculino | feminino, masculino |
| Etapa e série | colunas `QT_MAT_*` por etapa, colunas de etapa dos Indicadores, etapas do IDEB e do AFD, série do SAEB | tabela de-para única (série ≺ etapa ≺ nível); Censo e Indicadores entram no nível de etapa |
| Localização da escola | Censo `TP_LOCALIZACAO`; Indicadores `Localização` em texto | urbana, rural |
| Tempo | ano-censo (maio); ano letivo do rendimento; edição bienal do IDEB e do SAEB; ano do Censo Demográfico | uma linha por par (`ano`, `tipoAno`) na dimensão `tempo`; cada fato aponta para a linha da sua origem, e estrelas diferentes se juntam pelo atributo `ano` |
| Faixa etária × etapa | idades simples do IBGE; etapas do Censo | tabela de-para versionada: 0–3 creche, 4–5 pré-escola, 6–10 anos iniciais, 11–14 anos finais, 15–17 médio (o Dicionário de Indicadores usa 4–6 para a pré-escola e 7–14 para o fundamental) |
| Notas do IDEB | colunas de nota, taxa de aprovação e Ideb por etapa; `ND` e `-` | valores especiais viram nulo; `ID_ESCOLA` = `CO_ENTIDADE` |

## 3. Layouts por ano

| Fonte | Mudança | Tratamento |
|---|---|---|
| Censo | arquivo único até 2024; seis tabelas em 2025 (`Escola`, `Matricula`, `Turma`, `Docente`, `Gestor`, `Curso Tecnico`) | `censo_arquivo_unico.yaml` e `censo_tabelas_2025.yaml`; junção por `CO_ENTIDADE` |
| Censo | variáveis surgem e somem (ex.: computadores e funcionários só até 2018; desktops por aluno e profissionais por categoria a partir de 2019; acessibilidade a partir de 2019) | consultar a matriz de coleta do dicionário; medidas sem continuidade ficam fora das séries |
| Indicadores | rendimento com nomes técnicos antigos (`tap_*`, `TIPOLOCA`, `Dependad`) até 2020 e novos (`1_CAT_*`, `NO_DEPENDENCIA`) a partir de 2021; distorção com nomes antigos (`TDI_FUN`, `DEPENDAD`) até 2018 e novos (`FUN_CAT_0`) a partir de 2019; 2015 usa `Código da UF`; colunas vazias que variam | `indicadores_*.yaml` por ano |
| Censo, séries | matrícula por série só nos arquivos de 2023 em diante; antes, só por etapa | grão de etapa em todos os anos |
| IDEB | arquivo da edição de 2025 com todas as edições em colunas (`VL_OBSERVADO_2005` … `_2025`) | despivotar por edição |
| SAEB (estrela 8) | arquivos por série; edições de 2021 e 2023 têm infantil à parte; a cor/raça é `TX_RESP_Q002` em 2019 e `TX_RESP_Q04` em 2021 e 2023 | `saeb.yaml` |

## 4. Valores especiais

| Valor | Origem | Regra |
|---|---|---|
| `--` | Indicadores | nulo |
| 88888, 99999, 77777 | colunas `QT_*` do Censo (relato de terceiros, a conferir no dicionário) | nulo, nunca somar |
| ausência gravada como 0 até 2021 e nulo depois | Censo (relato de terceiros) | tratar como dado faltante conforme o ano; testar |
| linha sem nenhum valor | Indicadores (escolas que não ofertam fundamental ou médio) | manter na Silver com marca `_dq_sem_valor`; fora das estrelas |

## 5. Rendimento e defasagem

O INEP define que o rendimento do ano letivo só é apurado no Censo do ano seguinte, porque o Censo ocorre no início do ano letivo e o rendimento fica disponível apenas no encerramento. O ano no nome do arquivo de rendimento é o **ano letivo** avaliado: as taxas do arquivo de 2021 coincidem com as do IDEB 2021 [V]. O modelo guarda os dois papéis de `tempo` (ano letivo e ano de coleta, igual ao letivo + 1) e alinha com a matrícula pelo ano letivo.

## 6. Docentes antes de 2022

O INEP publicou uma nota (01/11/2022) informando que as contagens de docentes dos microdados de 2007 a 2021 tinham um deslocamento de linhas e que as demais estatísticas não foram afetadas; as versões corrigidas foram republicadas. A carga deve usar sempre a versão corrigida e registrar a versão no manifesto.
