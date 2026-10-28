# Dados utilizados e perguntas de negócio

Legenda de verificação: **[V]** conferido na fonte oficial ou no arquivo; **[T]** apenas fonte secundária ou de terceiros; **[P]** ainda não verificado.

---

## 1. Escopo

| Item | Valor |
|---|---|
| Período | 2015–2025 (ano-censo) |
| Território | configurável: Brasil, qualquer UF ou qualquer município (ver [`escopo-geografico.md`](escopo-geografico.md)); o foco inicial é São Carlos/SP (código IBGE 3548906), com o Estado de São Paulo como comparação |
| Grão mais fino do Censo | **escola × ano**: nenhuma tabela pública do INEP traz aluno, turma ou docente individuais |
| Estrelas | 9: matrícula, rendimento e distorção, turmas e docentes, desempenho escolar, formação docente, oferta de etapa, população residente, desempenho por perfil e infraestrutura |
| Consultas | 10: as 5 exigidas pelo enunciado e 5 que usam as estrelas adicionais |

**Mudança em relação à ideia inicial.** O projeto partia da **matrícula individual** (aluno × turma × escola × ano). Isso deixou de ser possível com os dados públicos do INEP: a divulgação de microdados por aluno, turma e docente foi substituída por arquivos ao nível de escola, em atendimento à LAI e à LGPD, e o estudo da UFMG para o INEP mostrou o risco de reidentificação dos dados individuais (ver [`glossario.md`](glossario.md) e o relatório). Por isso o modelo trabalha com contagens por escola. Isso impede análises de trajetória individual; a possibilidade de incluí-las se vierem a ser fornecidas está discutida no relatório.

---

## 2. Fontes

| Fonte | Estrelas e dimensões que povoa |
|---|---|
| Microdados do Censo Escolar (2.1) | estrelas 1, 3, 6 e 9; dimensões `escola` (dependência incluída) e `infraestrutura` |
| Indicadores Educacionais (2.2) | estrelas 2 e 5 (e conferência de alunos por turma) |
| IDEB por escola (2.3) | estrela 4 |
| SAEB, microdados (2.4) | estrela 8 |
| IBGE (2.5) | estrela 7; dimensões `localizacao`, `unidadeFederacao`, `faixaEtaria` e a hierarquia geográfica de `escola` |

### 2.1 Fonte 1: Microdados do Censo Escolar (INEP)

| Item | Detalhe |
|---|---|
| Origem | Portal de Dados Abertos do INEP; um ZIP por ano, 1995–2025 [V] |
| URL | `https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_AAAA.zip` (2025 termina em `_`) [V] |
| Licença | CC BY-ND 3.0: não redistribuir o dado bruto modificado [V] |
| Formato | CSV com separador `;` [V] |
| Chave | `CO_ENTIDADE` (código INEP da escola) em todas as tabelas [V] |
| Documentação no pacote | dicionário de dados XLSX (com matriz de coleta por ano, 2007–2024), questionários em PDF, leia-me, `md5` dos arquivos [V] |

**Composição dos pacotes:**

| Anos | Conteúdo | Tamanho |
|---|---|---|
| 2015–2024 | **um único CSV** `microdados_ed_basica_AAAA.csv`; 2023 e 2024 também `suplemento_cursos_tecnicos` | ZIP de 25 a 33 MB; CSV de 190 a 225 MB |
| 2025 | **seis tabelas**: Escola (290 colunas), Matrícula (263), Turma (218), Docente (184), Gestor Escolar (88), Curso Técnico (49, antigo suplemento) | ZIP de 513 MB |

**O que a documentação oficial diz** (leia-me de 2015, 2020, 2024 e 2025):
- os microdados são estruturados ao nível de estabelecimento de ensino em atendimento à LAI e à LGPD; o leia-me de 2015 também descreve “um único arquivo… ao nível de escolas”, ou seja, os anos antigos foram republicados no formato novo [V];
- todas as bases se relacionam por `CO_ENTIDADE`, e o leia-me de 2025 mostra a junção Escola × Matrícula e a agregação por Brasil, região, UF e município [V];
- o pacote de 2025 inclui a nota técnica da UFMG (TED 8750), o relatório de impacto à proteção de dados (RIP) e um parecer jurídico sobre a divulgação [V];
- uma nota de 01/11/2022 informa que as contagens de docentes de 2007 a 2021 tinham um deslocamento de linhas, corrigido em versões republicadas [V].

**O que as tabelas trazem:**
- **Matrícula:** total (`QT_MAT_BAS`); por etapa (`QT_MAT_INF_CRE`, `QT_MAT_FUND_AI`, `QT_MAT_FUND_AF`, `QT_MAT_MED`, `QT_MAT_PROF`, `QT_MAT_EJA`, `QT_MAT_ESP`) em todos os anos; **por série** (`QT_MAT_FUND_AF_6` a `_9`, `QT_MAT_MED_PROP_1`…) só nos arquivos de 2023 em diante, apesar de o dicionário indicar coleta desde 2007 [V]; tempo integral por etapa (`*_INT`); turno por etapa (`*_D`, `*_DM`, `*_DV`, `*_N`) e EAD. Em 2025, a tabela de matrícula descrita no leia-me tem também nacionalidade, deficiência, TEA e altas habilidades [V].
- **Escola (2025):** 213 colunas `IN_*` (infraestrutura), 32 `QT_*` e 16 `TP_*`; endereço, bairro, CEP e distrito existem em todos os anos [V].
- **Cor/raça, sexo e faixa etária:** existem **apenas sobre o total da educação básica** da escola (`QT_MAT_BAS_FEM/_MASC`; `QT_MAT_BAS_ND/_BRANCA/_PRETA/_PARDA/_AMARELA/_INDIGENA`; `QT_MAT_BAS_0_3` … `_18_MAIS`), sem cruzamento com etapa ou dependência. Isso vale para 2007–2024 e para a tabela de 2025 [V]. As consequências estão no relatório e em [`viabilidade.md`](viabilidade.md).

**Cuidados:** códigos sentinela 88888, 99999 e 77777 em colunas `QT_*`; ausência gravada como 0 até 2021 e como nulo depois [T]; um docente pode aparecer em mais de uma etapa.

**Alimenta:** estrelas 1 (matrícula) e 3 (turmas e docentes); a dimensão `escola`, com a dependência.

### 2.2 Fonte 2: Indicadores Educacionais (INEP)

| Item | Detalhe |
|---|---|
| Origem | `gov.br/inep/.../dados-abertos/indicadores-educacionais` [V] |
| Usados | taxa de distorção idade-série (TDI) e taxas de rendimento (aprovação, reprovação, abandono), por escola |
| Também usados | formação docente (AFD) e média de alunos por turma (ATU, só para conferir o cálculo a partir do Censo) |
| Não usados | complexidade de gestão (ICG, avaliado e sem consulta que o use), horas-aula (HAD), docentes com curso superior (DSU), regularidade docente (IRD), esforço docente e taxas de transição |
| Níveis publicados | Brasil/regiões/UFs, municípios e **escolas** [V] |
| Arquivos conferidos | planilhas `ESCOLAS` de **2015 a 2025**, rendimento e distorção (22 arquivos) [V] |
| Chaves | `Ano`, `Código do Município` (IBGE, 7 dígitos), `Código da Escola` (= `CO_ENTIDADE`), `Localização` (Urbana/Rural), `Dependência Administrativa` em **texto** [V] |
| Valores | porcentagens; célula sem dado vem como `--` [V] |
| Definições | Dicionário de Indicadores Educacionais, itens D.2 (distorção) e D.5 (rendimento) [V] |

**Formato (uma planilha por ano):** título de 3 linhas, rótulos legíveis em dois níveis, uma linha de nomes técnicos (`NU_ANO_CENSO`, `CO_ENTIDADE`, `NO_DEPENDENCIA`…) e uma linha por escola. É **largo**: a distorção tem `FUN_CAT_0`, `FUN_AI_CAT_0`, `FUN_AF_CAT_0`, `FUN_01…09_CAT_0`, `MED_CAT_0`, `MED_01…04_CAT_0`; o rendimento tem três blocos (aprovação `1_CAT_*`, reprovação `2_CAT_*`, abandono `3_CAT_*`) com total, anos iniciais, anos finais, séries e não seriado.

**Estabilidade do layout, 2015–2025 [V]:**

| Série | Variações entre anos |
|---|---|
| Distorção | nomes técnicos antigos (`TDI_FUN`, `TDI_F14`, `TIPOLOCA`, `DEPENDAD`) de 2015 a 2018 e novos (`FUN_CAT_0`, `NO_DEPENDENCIA`) de 2019 a 2025; 2015 usa ainda `Código da UF` e `Rede`; 27 colunas de 2015 a 2021 e 26 de 2022 a 2025; o rótulo do nível muda de “Ensino Fundamental de 8 e 9 anos” para “Ensino Fundamental” em 2021 |
| Rendimento | nomes técnicos antigos (`Ano`, `TIPOLOCA`, `Dependad`, `tap_*`, `tre_*`, `tab_*`) de 2015 a 2020 e novos (`NU_ANO_CENSO`, `1_CAT_*`, `2_CAT_*`, `3_CAT_*`) de 2021 a 2025; 63 colunas em 2015–2018 e 2023–2025, 64 em 2019–2020, 84 em 2021–2022; o conjunto de rótulos com conteúdo coincide entre 2019, 2021 e 2025; a diferença de contagem vem de colunas vazias de células mescladas |
| Linhas de escolas | São Carlos tem 72 a 82 por ano. Na distorção de 2015 há 140, das quais 68 sem nenhum valor (escolas sem fundamental ou médio) e 72 com valor, em linha com os demais anos |

**Ano de referência do rendimento:** o ano do arquivo é o **ano letivo** avaliado, coletado no Censo do ano seguinte: as taxas de aprovação por série do arquivo de 2021 coincidem com as do IDEB 2021 em 96 de 96 casos em São Carlos, e as do arquivo de 2022 em só 53 [V].

**Links, sem padrão único entre anos [V]** (por isso ficam em `config/sources.yaml`): rendimento 2019–2025 `AAAA/tx_rend_escolas_AAAA.zip`; 2018 `TX_REND_ESCOLAS_2018.zip`; 2016–2017 `TAXA_REND_AAAA_ESCOLAS.zip`; 2015 `taxa_rendimento/tx_rendimento_escolas_2015.zip`; distorção 2016–2025 `TDI_AAAA_ESCOLAS.zip`; 2015 `distorcao_idade_serie/tdi_escolas_2015.zip`.

**Formação docente (AFD), 2016–2025 [V]:** uma planilha por ano, por escola, com o percentual de **docências** (cada professor em cada disciplina e turma) em cada um dos **grupos 1 a 5** de adequação da formação à disciplina, por etapa (educação infantil, fundamental total, anos iniciais, anos finais, médio, EJA fundamental e EJA médio); `--` quando não há docentes. São Carlos tem 165 linhas de escola em 2024 e em 2025. Grupos (Nota Técnica INEP nº 020/2014) [V]: 1, licenciatura na disciplina ou bacharelado com complementação pedagógica; 2, bacharelado na disciplina sem complementação; 3, licenciatura em outra área; 4, outra formação superior; 5, sem superior completo. O grupo 1 é a métrica sugerida para a meta de formação do PNE.

**Complexidade de gestão (ICG), 2016–2024 [V], avaliado e não usado:** uma coluna com o nível de 1 a 6 por escola (2024: nível 1: 46.245 escolas; nível 2: 55.665; nível 3: 35.352; nível 4: 23.917; nível 5: 14.330; nível 6: 3.777).

**Média de alunos por turma (ATU), 2016–2024 [V]:** por escola, etapa e série; serve de teste para o cálculo de alunos por turma a partir do Censo.

**Alimenta:** estrelas 2 (rendimento e distorção) e 5 (formação docente).

### 2.3 IDEB por escola (INEP)

| Item | Detalhe |
|---|---|
| O que é | resultados do Ideb publicados por escola e etapa, com o código real da escola e do município; é o caminho para usar o desempenho do SAEB no nível da escola, já que os microdados do SAEB têm escola e município mascarados [V] |
| URL | `https://download.inep.gov.br/ideb/resultados/divulgacao_{anos_iniciais\|anos_finais\|ensino_medio}_escolas_2025.zip` (edição de 2025, publicada em julho de 2026; xlsx, ods e md5) [V]. As edições anteriores ficam em `educacao_basica/portal_ideb/planilhas_para_download/{ano}/` |
| Edições | o arquivo de 2025 traz, por escola, **todas as edições de 2005 a 2025** (bienais), inclusive 2017 e 2023 [V] |
| Colunas | `SG_UF`, `CO_MUNICIPIO`, `ID_ESCOLA`, `REDE` e, para cada edição, taxa de aprovação por série, indicador de rendimento (P), nota de matemática, nota de português, nota média padronizada (N) e `VL_OBSERVADO_{ano}` (Ideb = N × P); metas `VL_PROJECAO_{ano}` de 2007 a 2021 [V] |
| Valores especiais | `ND` (não disponível) e `-` [V] |
| Tamanho (2025) | anos finais 48.021 linhas, anos iniciais 66.154, médio 22.185; em São Carlos, 28, 29 e 26 escolas [V] |

O Ideb combina o desempenho no SAEB com o fluxo escolar do Censo (o indicador de rendimento P é o mesmo conceito da aprovação da estrela 2).

**Alimenta:** estrela 4 (desempenho escolar).

### 2.4 SAEB (INEP), microdados

| Item | Detalhe |
|---|---|
| Origem | `gov.br/inep/.../dados-abertos/microdados/saeb` [V] |
| Edições | 1995–2023, bienais; 2021 e 2023 têm arquivo separado de educação infantil [V] |
| URL | `https://download.inep.gov.br/microdados/microdados_saeb_AAAA.zip` (2021: `..._ensino_fundamental_e_medio.zip`) [V] |
| Licença | CC BY-ND 3.0 para o site [V] |
| Conteúdo (2023) | **uma linha por aluno**, em arquivos por série (`TS_ALUNO_2EF`, `5EF`, `9EF`, `34EM`), mais escola, professor, diretor, secretário municipal e itens [V] |
| Variáveis úteis | `TX_RESP_Q04` (cor ou raça: `A` Branca, `B` Preta, `C` Parda, `D` Amarela, `E` Indígena, `F` Não quero declarar), `ID_SERIE`, `IN_PUBLICA` (pública ou privada), `PROFICIENCIA_LP_SAEB`, `PROFICIENCIA_MT_SAEB`, `PESO_ALUNO_LP/MT`, `INSE_ALUNO`, `ID_UF` [V] |
| Documentação no pacote | dicionário, leia-me, nota técnica de população, relatório de amostragem, escalas de proficiência [V] |

**O SAEB não permite isolar um município nem uma escola.** O dicionário e o leia-me descrevem `ID_ESCOLA` e `ID_MUNICIPIO` como **máscaras (códigos fictícios iniciados em 6)** usadas por causa da LGPD [V]. Conferido nos dados de 2023: o código de São Carlos não existe em `ID_MUNICIPIO` e nenhuma das 177 escolas de São Carlos do Censo 2024 aparece em `ID_ESCOLA` [V]. Só `ID_UF` é real; `IN_PUBLICA` não separa estadual de municipal.

**Uso:** estrela 8, no nível de UF (UF × série × cor/raça × nível socioeconômico × rede pública/privada × edição), agregando os microdados com o peso amostral; nenhum aluno entra no DW. O nível socioeconômico (`NU_TIPO_NIVEL_INSE`, 8 grupos) existe nas edições de 2021 e de 2023 [V]. Teste com o 9º ano de SP em 2023 (matemática, rede pública): branca 265,4; preta 244,3; parda 254,4; amarela 252,4; indígena 245,1; não declarada 242,5 [V]. A rede privada tem cerca de mil alunos na amostra paulista, então suas médias por cor/raça têm pouca precisão.

**Edições de 2019 e 2021:** mesma estrutura e as mesmas máscaras; a variável de cor/raça chama-se `TX_RESP_Q002` em 2019 e `TX_RESP_Q04` em 2021 e 2023 [V]. Matemática do 9º ano de SP, rede pública, branca/preta/parda: 2019 271,4/249,3/262,8; 2021 267,9/247,1/259,0; 2023 265,4/244,3/254,4 [V].


### 2.5 IBGE

| Item | Detalhe |
|---|---|
| API de Localidades | hierarquia territorial dos 5.571 municípios; São Carlos: microrregião 35025, mesorregião 3505, região imediata 350037, região intermediária 3509, UF 35, Sudeste [V] |
| SIDRA 9514 (Censo 2022) | população por município e por idade simples (0 a 100+ anos); São Carlos: 254.857 habitantes [V] |
| Consulta | uma chamada por UF retorna as idades de 0 a 17 anos de todos os municípios (SP: 645 municípios × 18 idades = 11.610 linhas); o limite é de 50.000 valores por chamada [V] |
| Exemplo, São Carlos | população de 0 a 3 anos: 10.626; 4 e 5: 6.082; 6 a 10: 15.013; 11 a 14: 11.558; 15 a 17: 9.187 [V] |
| Estimativa 2025 | 266.427 para São Carlos (via resultado de busca) [T] |

O Dicionário de Indicadores do INEP define a **taxa de escolarização bruta** (item C.3) como a matrícula total em um nível de ensino dividida pela população na faixa etária adequada, e diz que ela pode passar de 100% [V]; é a base da Q6. A população só vale para 2022 (um ponto no tempo); a matrícula é comparada à população de 2022.

**Alimenta:** estrela 7 (população residente) e as dimensões `localizacao`, `unidadeFederacao` e `faixaEtaria`.

### 2.6 Avaliadas e não adotadas

| Fonte | Situação |
|---|---|
| SEDUC-SP | avaliada e **excluída por decisão do grupo**: escopo pequeno e risco de desanonimização (justificativa abaixo) |
| SME-SP (rede municipal da capital) | não é a rede de São Carlos; não resolve as consultas |
| Painéis do INEP (Oracle BI e Power BI) | a página informa consulta por município, rede, etapa e cor/raça [V]; o cruzamento e a exportação não foram testados [P] |
| Base dos Dados (BigQuery) | espelho tratado; só para conferência |
| Dados individuais via Sedap | exigem solicitação formal; ver relatório |
| Arquivo de INSE por escola e taxas de transição | link não localizado [P] |

**Por que a SEDUC-SP ficou de fora.** O portal de dados abertos da Secretaria da Educação do Estado de São Paulo publica microdados de matrícula por aluno (2004 a 2026), com cor/raça, série, rendimento, situação do aluno, deficiências e bairro e CEP de residência, e conjuntos de endereços e de fluxo por escola. Duas razões levaram a excluí-la:

1. **Escopo pequeno.** Cobre só a **rede estadual de um único estado**. O modelo foi desenhado para funcionar em qualquer território (Brasil, UF ou município) e em todas as redes; uma estrela alimentada por uma fonte que existe só para uma rede de uma UF não se generaliza: outras UFs têm portais e layouts próprios, e a rede municipal e a privada ficam de fora. Também exigiria um mapeamento próprio entre o código de escola da SEDUC e o do INEP, que não existe pronto.
2. **Risco de desanonimização.** O arquivo remove nome e documentos, mas mantém identificador de aluno, mês e ano de nascimento, sexo, cor/raça, escola e CEP. O estudo da UFMG para o INEP (nota técnica 5/2021) mostrou que, no Censo da Educação Básica de 2019, três quase-identificadores (mês e ano de nascimento e escola) reidentificavam até 29,64% dos alvos, e dez (incluindo sexo, cor/raça, escola e dependência) até 75,51%. A SEDUC combina esses mesmos atributos, de modo que o conjunto deve ser tratado como dado pessoal, o que exigiria ambiente restrito, supressão de células pequenas e cuidados que o projeto, baseado em dados públicos agregados, não pretende assumir.

Se a decisão for revista, o desenho mais seguro seria agregado (escola × série × perfil × situação × ano), sem guardar identificador, data de nascimento ou CEP na Gold, e conciliado com o Censo.

### 2.7 Conferência dos totais

Totais por ano e município são comparados com o INEP e com o QEdu.

---

## 3. Mapa dados → fatos

| Estrela | Grão | Fonte |
|---|---|---|
| 1 Matrícula | escola × etapa × ano | Censo |
| 2 Rendimento e distorção | escola × etapa × ano letivo | Indicadores |
| 3 Turmas e docentes | escola × etapa × ano | Censo |
| 4 Desempenho escolar | escola × etapa × edição | IDEB |
| 5 Formação docente | escola × etapa × grupo × ano | Indicadores (AFD) |
| 6 Oferta de etapa | escola × etapa × ano | Censo |
| 7 População residente | município × idade × ano | IBGE |
| 8 Desempenho por perfil | UF × série × perfil × rede × edição | SAEB |
| 9 Infraestrutura | escola × ano | Censo |

Dimensões: `tempo`, `escola`, `etapa`, `infraestrutura` (bugiganga), `grupoAdequacao`, `faixaEtaria`, `localizacao`, `unidadeFederacao`, `rede` e `perfilAluno`. Definições em [`modelagem.md`](modelagem.md).

---

## 4. Decisões e perguntas

As perguntas vêm de decisões que gestores precisam tomar. As 10 consultas formais estão em [`consultas.md`](consultas.md).

| Quem decide | Decisão | Pergunta | Consulta |
|---|---|---|---|
| Prefeitura, governo estadual, nível federal | quantas vagas e turmas abrir ou fechar, e onde | Como as matrículas se distribuem por etapa e rede, do nível nacional até a escola? | **Q1** |
| Secretarias e conselhos | onde concentrar a política de permanência | Qual a distorção e o abandono por rede e etapa, comparados à UF e ao país? | **Q2** |
| Secretarias | contratar professores e abrir salas | Quantas turmas e docentes cada rede mantém por etapa no município? | **Q3** |
| Prefeitura e estado | repartir responsabilidades entre redes | Que parcela de cada etapa cada rede atende, e como mudou? | **Q4** |
| Secretarias | quais escolas receber apoio primeiro | Quais escolas somam IDEB baixo, abandono alto e docentes sem formação adequada? | **Q5** |
| Prefeituras e estados | onde a cobertura de vagas é menor | Qual a taxa de escolarização bruta por etapa e município? | **Q6** |
| Estado e prefeituras | onde abrir escola ou garantir transporte | Que municípios têm população na idade de uma etapa e nenhuma escola que a ofereça? | **Q7** |
| Secretarias | onde investir em infraestrutura | Como IDEB e abandono variam com o perfil de infraestrutura? | **Q8** |
| Estados e nível federal | a que grupos dirigir políticas de equidade | Qual a diferença de aprendizagem por cor/raça e nível socioeconômico em cada UF? | **Q9** |
| Secretarias | onde ampliar salas e equipamentos | Quantos alunos há por sala e por equipamento em cada rede e município? | **Q10** |

### 4.1 Limites

O modelo **não** responde:
- trajetória de aluno entre anos ou escolas;
- evasão individual;
- perfil por bairro de residência do aluno (só a escola tem endereço);
- fluxo ao longo do ano (matrícula é retrato do dia de referência do Censo);
- perfil de cor/raça por etapa e rede no município: nenhuma fonte pública do escopo cruza cor/raça com dependência; o perfil de cor/raça só existe, para a aprendizagem, no nível da UF (estrela 8);
- desempenho em avaliação por município ou escola a partir dos microdados do SAEB (use o IDEB por escola, estrela 4).

---

## 5. Pendências

Ver a seção 5 de [`viabilidade.md`](viabilidade.md).
