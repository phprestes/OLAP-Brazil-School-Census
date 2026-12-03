# Dados utilizados e perguntas de negócio

Legenda de verificação: **[V]** conferido nos arquivos oficiais; **[P]** ainda não verificado.

## 1. Escopo

| Item | Valor |
|---|---|
| Período | projetado para 2015–2025; carga atual 2022–2025 (`periodo.anos` em `config/pipeline.yaml`) |
| Território | configurável: Brasil, UFs ou municípios ([`06-escopo-geografico.md`](06-escopo-geografico.md)); carga atual: estado de São Paulo; exemplos em São Carlos (código IBGE 3548906) |
| Grão mais fino público do Censo | escola × ano; nenhum arquivo público traz aluno, turma ou docente individuais |
| Modelo | 5 estrelas, 7 dimensões e 8 consultas ([`02-modelagem.md`](02-modelagem.md), [`05-consultas.md`](05-consultas.md)) |

## 2. Fontes

| Fonte | O que povoa |
|---|---|
| F1. Microdados do Censo Escolar (INEP) | estrelas 1 (`atendimentoEscolar`: matrícula, turmas e docentes) e 5 (`infraestruturaEscola`); dimensões `escola` e `infraestrutura`; município de cada escola |
| F2. Indicadores Educacionais (INEP) | estrela 1 (taxas de rendimento e distorção) e estrela 3 (`formacaoDocente`); dimensão `grupoAdequacao` |
| F3. IDEB por escola (INEP) | estrela 2 (`desempenhoEscolar`) |
| F4. IBGE: SIDRA e API de Localidades | estrela 4 (`populacao`); dimensões `localizacao` e `faixaEtaria` |

### 2.1 F1 — Microdados do Censo Escolar

| Item | Detalhe |
|---|---|
| URL | `https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_AAAA.zip` (2025 termina em `_`) [V] |
| Licença | CC BY-ND 3.0 [V] |
| Formato | CSV com separador `;`, codificação latin-1 [V] |
| 2015–2024 | um único CSV por ano, uma linha por escola [V] |
| 2025 | seis tabelas (Escola, Matrícula, Turma, Docente, Gestor, Curso Técnico), todas por escola e ligadas por `CO_ENTIDADE` [V] |
| Chave | `CO_ENTIDADE` (código INEP da escola, 8 dígitos) [V] |

- **Matrícula, turmas e docentes por etapa** (`QT_MAT_*`, `QT_TUR_*`, `QT_DOC_*`) existem em todos os anos conferidos (2015, 2020, 2022, 2023, 2024 e 2025) [V].
- **Matrícula por série** só existe nos arquivos de 2023 em diante: os de 2015, 2020 e 2022 têm 40 colunas `QT_MAT_*`, só por etapa; os de 2023 e 2024, 78 [V]. O dicionário indica coleta desde 2007, mas os arquivos publicados não trazem as séries.
- **Infraestrutura:** as 10 flags `IN_*` da dimensão `infraestrutura` e as quantidades `QT_SALAS_UTILIZADAS` e `QT_EQUIP_*` existem em todos os anos conferidos (2015, 2020 e 2022 a 2025) [V]. `QT_TRANSP_PUBLICO` só existe de 2023 em diante e fica fora [V]. Desde 2019, valores extremos de equipamentos vêm com o código 88888 [V].
- **Cadastro:** `NO_DISTRITO` só existe de 2024 em diante; `DS_ENDERECO` e `NO_BAIRRO` não vêm em 2025 [V]. Por isso não entram na dimensão `escola`.
- **Perfil:** sexo, cor/raça e faixa etária existem só sobre o total da escola, sem cruzamento com etapa ou rede [V].
- **Docentes:** o INEP republicou em 2022 as contagens de docentes de 2007 a 2021, que tinham deslocamento de linhas; usa-se sempre a versão corrigida [V].

### 2.2 F2 — Indicadores Educacionais

| Item | Detalhe |
|---|---|
| Planilhas usadas | rendimento (aprovação, reprovação, abandono) e distorção idade-série, 2015–2025; adequação da formação docente (AFD), 2016–2025 [V] |
| Chaves | `CO_ENTIDADE`, `CO_MUNICIPIO` [V] |
| Formato | largo: três linhas de título, rótulos em dois níveis, uma linha de nomes técnicos; célula sem dado = `--` [V] |
| Etapas | taxas por etapa (anos iniciais, anos finais, médio) em todos os anos [V] |
| Definições | Dicionário de Indicadores Educacionais, itens D.2 (distorção), D.5 (rendimento) e C.3 (escolarização bruta) [V]; Nota Técnica INEP nº 020/2014 (AFD) [V] |

- **Nomes técnicos por ano [V]:** o rendimento usa nomes antigos (`Ano`, `TIPOLOCA`, `Dependad`, `tap_*`, `tre_*`, `tab_*`) de 2015 a 2020 e novos (`NU_ANO_CENSO`, `NO_CATEGORIA`, `NO_DEPENDENCIA`, `1_CAT_*`, `2_CAT_*`, `3_CAT_*`) de 2021 a 2025; a distorção, antigos (`TDI_*`, `DEPENDAD`) até 2018 e novos (`FUN_CAT_0`…) de 2019 em diante. Nos arquivos antigos de rendimento os nomes não correspondem às séries (`tap_F04` = anos finais, `tap_F58` = 1º ano); o mapeamento usa os rótulos legíveis.
- **Ano do rendimento:** o ano do arquivo é o ano letivo, coletado no Censo seguinte. As taxas de aprovação por série do arquivo de 2021 coincidem com as do IDEB 2021 em 96 de 96 casos em São Carlos (o arquivo de 2022, em 53) [V].
- **AFD:** percentual das docências (professor × disciplina × turma) em cada grupo de adequação, por etapa (infantil, fundamental, anos iniciais, anos finais, médio, EJA fundamental, EJA médio); os grupos somam 100% [V]. O grupo 1 é a métrica sugerida pelo INEP para a meta de formação docente do PNE.
- **Links sem padrão único:** padrão e exceções por ano (rendimento de 2015 a 2018, distorção de 2015) em `fontes.f2` de `config/pipeline.yaml`.
- **AFD da educação infantil** (`INF_CAT_*`) não separa creche e pré-escola e fica fora; entram anos iniciais, anos finais, médio e as duas etapas da EJA.

### 2.3 F3 — IDEB por escola

| Item | Detalhe |
|---|---|
| URL | `https://download.inep.gov.br/ideb/resultados/divulgacao_{anos_iniciais\|anos_finais\|ensino_medio}_escolas_2025.zip` (xlsx, ods e md5) [V] |
| Conteúdo | por escola e etapa, uma coluna por edição de 2005 a 2025: aprovação por série, indicador de rendimento (P), notas de matemática e português, nota padronizada (N), Ideb (`VL_OBSERVADO`, N × P) e metas até 2021 [V] |
| Chave | `ID_ESCOLA` = `CO_ENTIDADE` do Censo [V] |
| Valores especiais | `ND` e `-` [V] |

Em São Carlos, escolas com Ideb observado: anos iniciais 22, 25, 26, 19, 25 e 25 (2015 a 2025); anos finais 20, 17, 22, 24, 24 e 21; médio 0, 9, 18, 8, 19 e 14 [V]. Entram só as edições dentro do período (na carga atual, 2023 e 2025).

### 2.4 F4 — IBGE

| Item | Detalhe |
|---|---|
| SIDRA 9514 | população do Censo 2022 por município e idade simples, pedida em lotes de 100 municípios; a silver fica com as idades de 0 a 17 (SP: 645 × 18 = 11.610 linhas) e com os grupos 0–4, 5–9 e 10–14, usados na validação [V] |
| API de Localidades | municípios com UF e região [V] |
| Exemplo, São Carlos | 0–3 anos: 10.626; 4–5: 6.082; 6–10: 15.013; 11–14: 11.558; 15–17: 9.187 [V] |

A população vale só para 2022; a comparação com a matrícula (Q6) usa a matrícula de 2022.

### 2.5 Avaliadas e não adotadas

| Fonte | Motivo |
|---|---|
| Microdados do SAEB | códigos de escola e município mascarados; só a UF é real. O desempenho por escola vem do IDEB (F3) |
| SEDUC-SP (dados por aluno) | cobre só a rede estadual paulista e traz quase-identificadores (nascimento, escola, CEP) com risco de reidentificação |
| Base dos Dados | espelho tratado; só para conferência |

## 3. Decisões e perguntas

| Quem decide | Decisão | Consulta |
|---|---|---|
| Prefeitura, estado | quantas vagas e turmas abrir, e onde | Q1 |
| Secretarias | onde concentrar a política de permanência | Q2 |
| Secretarias | contratar professores e abrir turmas | Q3 |
| Prefeitura e estado | repartir responsabilidades entre redes | Q4 |
| Secretarias | quais escolas apoiar primeiro | Q5 |
| Prefeituras e estados | onde a cobertura de vagas é menor | Q6 |
| Secretarias | onde ampliar salas e equipamentos | Q7 |
| Secretarias | onde investir em infraestrutura | Q8 |

### 3.1 Limites

O modelo não responde: trajetória de aluno entre anos ou escolas; evasão individual; perfil por bairro de residência; fluxo ao longo do ano; perfil de cor/raça por etapa e rede; número de professores distintos (só vínculos professor-escola).
