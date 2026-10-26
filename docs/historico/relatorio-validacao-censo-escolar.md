> **Documento histórico, superado.** Foi escrito antes da análise dos arquivos das fontes e assume microdados de matrícula, turma e docente individuais até 2025, o que não é o caso: os microdados públicos do Censo são publicados ao nível de escola. Para o estado atual, ver `docs/dados-e-perguntas.md`, `docs/modelagem.md` e `docs/viabilidade.md`.

# Relatório de Validação — Data Warehouse do Censo Escolar para São Carlos

**Disciplina:** SCC0245 — Processamento Analítico de Dados (ICMC/USP)
**Trabalho:** Primeiro Trabalho Prático — modelagem de problema real + aplicação de *data warehousing*
**Data:** 2026-08-29
**Escopo:** validar o Censo Escolar (microdados INEP) como tema/fonte do DW, revisar literatura branca e cinzenta, levantar fontes e integração, e **recomendar a melhor opção para o contexto de São Carlos** — inclusive frente à alternativa "queimadas" do relatório anterior.

---

## 1. Resumo executivo

**A ideia é válida e, para os critérios da disciplina + contexto de São Carlos, é a opção de menor risco e maior rendimento** — mais do que o tema de queimadas (comparação na Seção 9).

Motivos:

1. **Modelo dimensional "cai pronto".** Os microdados já vêm em quatro entidades (Escola, Turma, Matrícula, Docente) com granularidades claras — um fato de Matrícula com dimensões conformadas (Tempo, Escola, Município, Dependência Administrativa, Etapa de Ensino, Perfil do Aluno) é quase transcrição direta. Os "extras" de sala de aula mapeiam limpo: `id_matricula` como **dimensão degenerada**, *flags* de infraestrutura como **junk dimension (bugiganga)**, contagem de matrículas como **fato sem fato**, e ≥3 estrelas compartilhando dimensões = **constelação**.
2. **Dados reais, volumosos e limpos.** ~47–48 milhões de matrículas por ano no Brasil; a tabela de matrícula no *datalake* da Base dos Dados passa de 90 GB. Esquema estável, anual, desde 1995, com **dicionário de dados oficial (XLSX)** e script de importação em cada pacote. Recorte São Carlos: ~40–50 mil matrículas/ano — bom para desenvolver, e a série nacional/estadual garante volume.
3. **Integração genuína exigida pelo enunciado.** Microdados (INEP) + Indicadores Educacionais agregados (INEP) + IBGE (população por idade) usam códigos e granularidades diferentes: cor/raça como código 0–5, dependência administrativa 1–4, dezenas de códigos de etapa de ensino a agrupar, código INEP da escola vs. código da rede municipal, ano-censo (data de referência em maio) vs. ano-rendimento (fim do ano letivo).
4. **Utilidade real para analista e para ML.** Literatura consolidada de DW/BI sobre indicadores do INEP (precedente direto) e de ML para predição de evasão/abandono usando microdados do Censo Escolar (XGBoost, SVM, Gradient Boosting, AdaBoost; variáveis de infraestrutura — biblioteca, quadra, cantina — com alta relevância preditiva).
5. **Encaixe forte em política pública municipal.** A Secretaria Municipal de Educação de São Carlos já monitora IDEB (rede municipal 6,59 em 2025), e temas como **distorção idade-série, abandono, busca ativa escolar, demanda por vagas em creche, transporte escolar e investimento em infraestrutura** são decisões municipais concretas alimentáveis por um painel OLAP. O Censo Escolar é a base oficial dessas decisões (PNE, PME).

**Ressalvas** (Seção 8): identificação do aluno via `id_aluno` tem restrições de sigilo (LGPD) e o INEP anonimiza/rotaciona o identificador — acompanhamento longitudinal individual é limitado; taxas de rendimento não vêm no microdado de matrícula (vêm dos Indicadores/Censo do ano seguinte); mudanças metodológicas ao longo dos anos (2007, 2015, ajustes de EJA e de educação especial) exigem cuidado na série; "bairro" é factível (escola tem CEP/endereço) mas o aluno não tem endereço no microdado público.

---

## 2. O problema do mundo real

### 2.1 Contexto

O **Censo Escolar da Educação Básica** é o principal levantamento estatístico da educação básica brasileira, feito anualmente pelo **INEP/MEC**, respondido por todas as escolas públicas e privadas do país (infantil, fundamental, médio, EJA, educação especial, profissional). É a base de cálculo do **FUNDEB**, do **IDEB**, dos **indicadores educacionais** e do monitoramento do **Plano Nacional de Educação (PNE)** e dos planos municipais (PME).

### 2.2 Recorte São Carlos

- Rede **municipal**: ~10 escolas de ensino fundamental (2 de 1º ao 9º ano, 8 de 1º ao 5º) + ~50 unidades de educação infantil. IDEB anos iniciais da rede municipal: 6,5 (2025); média geral da rede 6,59 (era 6,18 em 2023).
- Além da rede municipal, o município tem rede **estadual** (anos finais e médio), rede **privada**, e instituições **federais** (contexto de USP, UFSCar, IFSP) — o recorte "município de São Carlos, todas as dependências" permite *slice* por rede.
- Questões locais típicas: fila por vaga em creche/pré-escola, distorção idade-série nos anos finais, abandono no ensino médio (rede estadual), adequação da formação docente, infraestrutura (internet, laboratórios, acessibilidade), transporte escolar rural.

### 2.3 Usuários-alvo e perguntas de negócio

| Usuário | Perguntas típicas |
|---|---|
| Analista / pesquisador | Como evoluíram as matrículas por etapa e dependência? Qual a distorção idade-série por escola e ano? Há relação entre infraestrutura (internet, biblioteca, quadra) e abandono/rendimento? Qual o perfil (cor/raça, sexo, deficiência) das matrículas por rede? |
| Modelo de ML | *Feature store* escola-ano: infraestrutura, corpo docente, tamanho de turma, perfil de matrícula, histórico de fluxo — rótulo = taxa de abandono/reprovação ou distorção idade-série do ano seguinte. |
| Gestor público (SME São Carlos) | Onde a demanda por creche está reprimida? Quais escolas concentram distorção idade-série e abandono (priorização de busca ativa)? Onde investir infraestrutura? A matrícula está crescendo ou caindo por bairro/etapa (planejamento de vagas)? Como a rede se compara à estadual e à média nacional? |

---

## 3. Os microdados do Censo Escolar

### 3.1 O que é

Menor nível de desagregação dos dados coletados no Censo Escolar. Cobre estabelecimentos, matrículas, funções docentes, movimento e rendimento escolar. Publicado no portal de **Dados Abertos do INEP**, um pacote **ZIP por ano** (1995–2025; 2025 publicado em jul/2026), licença **Creative Commons Atribuição-SemDerivações 3.0**.

### 3.2 Entidades, arquivos e granularidade

| Arquivo (microdado) | Unidade de análise / grão | Chaves | Conteúdo principal |
|---|---|---|---|
| `ESCOLAS.CSV` | **escola × ano** | `CO_ENTIDADE` (código INEP), `NU_ANO_CENSO`, `CO_MUNICIPIO` | Dependência administrativa, localização (urbana/rural), infraestrutura (água, energia, esgoto, internet, banda larga, nº de salas, laboratórios, biblioteca/sala de leitura, quadra, acessibilidade, alimentação), etapas ofertadas |
| `TURMAS.CSV` | **turma × ano** | `ID_TURMA`, `CO_ENTIDADE`, `NU_ANO_CENSO` | Etapa/modalidade de ensino, horário, turno, tipo de atendimento (regular, especial, AEE), atividades complementares |
| `MATRICULA_<REGIÃO>.CSV` | **matrícula** (aluno × turma × escola × ano) | `ID_MATRICULA`, `ID_ALUNO` (anonimizado), `ID_TURMA`, `CO_ENTIDADE` | Idade/data de nascimento, sexo, cor/raça, nacionalidade, deficiência/TGD/altas habilidades, transporte escolar público, uso de recursos, etapa de ensino |
| `DOCENTES_<REGIÃO>.CSV` | **função docente** (docente × turma/escola × ano) | `ID_DOCENTE` (anonimizado), `CO_ENTIDADE`, `NU_ANO_CENSO` | Escolaridade, formação/licenciatura, tipo de vínculo, disciplinas lecionadas, área de atuação |
| Anexos | — | — | **Dicionário de dados (XLSX)**, notas técnicas, script de leitura (SAS/R) |

`MATRICULA_*` e `DOCENTES_*` são divididos por **região geográfica** por causa do tamanho. A tabela de matrícula é a maior: dezenas de milhões de linhas/ano; no espelho da Base dos Dados passa de **90 GB** (todas as UFs, todos os anos), particionada por ano e UF.

### 3.3 Indicadores Educacionais do INEP (fonte agregada, derivada)

Publicados à parte, por **escola / município / UF / Brasil**, prontos para servir de segunda fonte e para *drill-across*:

- **Taxas de rendimento**: aprovação, reprovação, abandono (por etapa).
- **Distorção idade-série (TDI)**: % de alunos com 2+ anos de atraso.
- **Adequação da formação docente (AFD)**.
- **Média de alunos por turma**, **horas-aula diárias**, **taxa de docentes com curso superior (DSU)**.
- **Complexidade de Gestão da Escola (ICG)**, **Esforço Docente (ESF)**.
- **Taxa de atendimento / escolarização** (requer denominador populacional do IBGE).

### 3.4 IDEB / SAEB

Bienal, combina desempenho no SAEB com taxa de rendimento do Censo. Útil como fato de resultado. São Carlos: rede municipal com IDEB acima da média nacional em 2025.

---

## 4. Revisão da literatura branca

### 4.1 Data warehouse / BI sobre dados do INEP (precedente direto)

- **"A construção de um data warehouse utilizando os indicadores educacionais do INEP"** — SciELO Preprints / dissertação **UFSM** (Manancial): metodologia de importação dos indicadores do INEP para um repositório e construção de DW + BI para **gestores municipais** de Santa Maria/RS. É praticamente o mesmo projeto proposto aqui, em outra cidade.
- **"Transformando a Educação: utilizando Data Warehouse e Business Intelligence para aprimorar a tomada de decisões educacionais"** — Revista Tópicos.
- **"Uso de Business Intelligence para Visualização de [indicadores educacionais]"** — monografia UESPI.
- **"A utilização de dados públicos abertos na construção de um Data Warehouse"** — TGI, Universidade Nova de Lisboa (metodologia de DW sobre dados abertos governamentais).
- **"Uma solução de Business Intelligence para a área académica"** — U. Porto (referência de modelagem dimensional acadêmica).

**Leitura:** o tema tem precedente sólido e citável — vantagem para a fundamentação do trabalho, mas exige um **diferencial** (recorte São Carlos multi-rede, uso de microdado no grão de matrícula em vez de indicador agregado, constelação com infraestrutura + fluxo + docente, camada de *feature store* para ML).

### 4.2 Machine learning com Censo Escolar

- **Predição de evasão/abandono escolar** com microdados do Censo Escolar 2021/2023: Regressão Linear, **Random Forest**, **XGBoost** (melhor R² = 0,503 no Ensino Médio), **SVM / Gradient Boosting / AdaBoost** com F1 entre 0,6 e 0,8 (WAPLA/SBC e outros).
- **Variáveis de infraestrutura** (cantina, biblioteca, quadra) com **alta relevância preditiva** — extraídas do microdado de escola.
- Modelos voltados a apoiar coordenação/gestão em ações preventivas (monitoramento, mentoria, investimento em infraestrutura).

### 4.3 Fluxo escolar, distorção idade-série e rendimento

- **UNICEF** — "Reprovação, distorção idade-série e abandono escolar": ~3,5 milhões de estudantes de redes públicas reprovados ou em abandono em 2018 (análise sobre o Censo Escolar).
- **QEdu** — distorção idade-série como um dos principais indicadores de progressão; plataforma que já consome Censo + indicadores por escola/município (inclui São Carlos).
- Literatura sobre reprovação e desenvolvimento social (Contexto & Educação), caracterização da distorção idade-série (BRAJETS).
- **Busca ativa escolar** como política pública pós-pandemia (SciELO/FCC; caso de Santo André "Ninguém a Menos").

### 4.4 Infraestrutura escolar e desigualdade

- **Censo Escolar 2023 — Resumo Técnico** (INEP): panorama de infraestrutura, acesso a internet, EJA, educação especial, desigualdades regionais.
- Ação Educativa: Censo Escolar expõe desigualdades e desafios de EJA para políticas públicas.

---

## 5. Literatura cinzenta (portais, guias, repositórios)

- **Portal de Microdados do INEP** — pacotes anuais, dicionário, notas técnicas, scripts.
- **Censo Escolar — Resumo Técnico** (edições anuais, `download.inep.gov.br/publicacoes`).
- **Base dos Dados** — espelho tratado no BigQuery: tabelas `escola`, `turma`, `docente`, `matricula` com `id_municipio` (IBGE 7 dígitos) e `id_escola` padronizados; cobertura ~2007–2024; matrícula particionada por ano/UF; artigo "Explorando o Censo Escolar com a Base dos Dados" (dev.to).
- **QEdu** — indicadores por escola/rede/município (consulta e comparação; útil para validar o DW).
- **WikiLAI / Fiquem Sabendo** — descrição das unidades de investigação e análise.
- **Dados Abertos SP / Dados Educação SP** — microdados e recortes da rede estadual paulista.
- **Comitê de Estatísticas Sociais / IBGE** — metadados oficiais do Censo Escolar.
- **Prefeitura de São Carlos / Secretaria Municipal de Educação** — lista de EMEBs, notícias de IDEB, planejamento da rede.
- **Brazil Visible** — documentação de acesso programático aos microdados.

---

## 6. Fontes de dados candidatas para o DW

Enunciado: **≥2 fontes**, dados reais e volumosos, integração real (pode ser da mesma plataforma).

| # | Fonte | Papel no DW | Grão nativo | Chave de integração |
|---|---|---|---|---|
| 1 | **Microdados Censo Escolar** (INEP) — ESCOLAS, TURMAS, MATRICULA, DOCENTES | Fatos principais (matrícula, turma, infraestrutura, docente) | matrícula / turma-ano / escola-ano | `CO_ENTIDADE`, `CO_MUNICIPIO`, `NU_ANO_CENSO` |
| 2 | **Indicadores Educacionais do INEP** (TDI, taxas de rendimento, AFD, ICG, média alunos/turma) | Fato de fluxo/rendimento; atributos de dimensão Escola | escola/município × ano | `CO_ENTIDADE` / código IBGE, ano |
| 3 | **IDEB / SAEB** (INEP) | Fato de resultado (bienal) | escola/rede × ano | `CO_ENTIDADE`, ano |
| 4 | **IBGE** — malha municipal, população por idade/sexo, PIB, estimativas | Dimensão Município; denominador para taxa de atendimento | município × ano | código IBGE 7 dígitos |
| 5 | **Dados Abertos Educação SP** (opcional) | Cruzamento com gestão da rede estadual | escola × ano | código INEP |

**Volume:** matrícula Brasil ~47–48 milhões de linhas/ano; 2015–2025 ≈ centenas de milhões — atende "volumoso". Recorte São Carlos: ~40–50 mil matrículas/ano para o desenvolvimento.

### 6.1 Necessidade de integração (exemplos concretos)

- **Cor/raça:** microdado usa código (`0` Não declarada, `1` Branca, `2` Preta, `3` Parda, `4` Amarela, `5` Indígena) → padronizar rótulos na dimensão.
- **Dependência administrativa:** `1` Federal, `2` Estadual, `3` Municipal, `4` Privada → texto canônico.
- **Etapa de ensino:** dezenas de códigos (`TP_ETAPA_ENSINO`) → hierarquia agrupada (Creche, Pré-escola, Fundamental Anos Iniciais, Anos Finais, Médio, EJA, Profissional, Especial).
- **Escola:** `CO_ENTIDADE` (código INEP) vs. código interno da rede municipal de São Carlos → tabela de-para.
- **Município:** `CO_MUNICIPIO` do INEP × código IBGE de 7 dígitos × código de 6 dígitos usado em algumas bases → canônico = IBGE 7 dígitos.
- **Tempo:** data de referência do Censo (última quarta-feira de maio) vs. ano de rendimento (fim do ano letivo, publicado no Censo seguinte) vs. ano-calendário do IBGE → dimensão Tempo com atributo de "tipo de ano".
- **Rendimento:** taxa de aprovação/reprovação/abandono **não** está no microdado de matrícula; vem dos Indicadores (fonte 2) referentes ao ano letivo anterior → *join* com defasagem de 1 ano.
- **Deficiência:** microdado tem várias colunas booleanas (`IN_DEF_*`) → derivar atributo único "possui deficiência/TGD/AH" + tipo.

---

## 7. Aderência ao enunciado — esboço preliminar

> A modelagem definitiva (desenho dos esquemas, hierarquias com operador de ordenação parcial, funções de agregação, aditividade) é o produto da Parte 1.

### 7.1 Processos de negócio (≥3)

1. **Matrículas** — nº de matrículas por perfil, etapa, escola, rede.
2. **Fluxo / rendimento escolar** — aprovação, reprovação, abandono, distorção idade-série.
3. **Infraestrutura e recursos da escola** — salas, internet, biblioteca, quadra, acessibilidade, alimentação.
4. **Corpo docente** (opcional 4º) — formação, vínculo, adequação, esforço docente.

### 7.2 Esquemas estrela (≥2) + constelação

**Estrela A — Fato Matrícula**
- Grão: **uma matrícula** (aluno × turma × escola × ano-censo).
- Dimensões: Tempo (ano), Escola, Município/Localização, Dependência Administrativa, Etapa de Ensino, Perfil do Aluno (sexo, cor/raça, faixa etária, deficiência), Situação (transporte escolar público S/N, tipo de atendimento).
- Fatos: `contador_matricula` = 1 (aditivo → contagem por SOMA); `idade_na_matricula` (não aditivo → média). Variante: **fato sem fato** (só a ocorrência).
- `ID_MATRICULA`: dimensão degenerada. *Flags* booleanas de recurso/transporte: **junk dimension**.

**Estrela B — Fato Fluxo/Rendimento Escolar**
- Grão: **escola × etapa × ano letivo**.
- Dimensões: Tempo (ano letivo), Escola, Município, Dependência Administrativa, Etapa de Ensino.
- Fatos: `num_matriculas` (aditivo), `num_aprovados`, `num_reprovados`, `num_abandono` (aditivos); `taxa_aprovacao`, `taxa_reprovacao`, `taxa_abandono`, `distorcao_idade_serie` (não aditivos → média ponderada pelo nº de matrículas; **fatos derivados**).

**Estrela C — Fato Infraestrutura Escolar (snapshot anual)**
- Grão: **escola × ano-censo**.
- Dimensões: Tempo, Escola, Município, Dependência Administrativa, Localização (urbana/rural).
- Fatos: `num_salas_utilizadas` (semiaditivo — não somar no tempo; SOMA entre escolas, média/último no tempo), `num_computadores_alunos`, `num_funcionarios`; contagem de itens de infraestrutura presentes (0–N).

**Estrela D (opcional) — Fato Função Docente**
- Grão: **função docente × ano** (docente × escola × etapa).

**Constelação:** A, B, C e D compartilham as **dimensões conformadas** Tempo, Escola, Município, Dependência Administrativa e Etapa de Ensino → **drill-across** (ex.: nº de matrículas × taxa de abandono × "tem internet banda larga" por escola-ano).

### 7.3 Hierarquias (parcial)

- **Tempo:** ano-censo ≺ (não há sub-nível no Censo anual; pode-se cruzar com bimestre do rendimento se disponível). Atributos: tipo de ano (censo/rendimento), governo/gestão.
- **Escola:** escola ≺ dependência administrativa; escola ≺ localização (urbana/rural); escola ≺ localidade diferenciada (assentamento, indígena, quilombola).
- **Município/Localização:** bairro/distrito ≺ município ≺ Região de Governo ≺ Região Administrativa ≺ UF ≺ região. (Bairro derivável do CEP/endereço da escola.)
- **Etapa de Ensino:** série/ano ≺ etapa detalhada ≺ nível agregado (Infantil, Fundamental I, Fundamental II, Médio, EJA, Profissional, Especial) ≺ Educação Básica.
- **Perfil do Aluno:** faixa etária ≺ (idade); cor/raça; sexo; condição de deficiência ≺ tipo.

### 7.4 Cinco consultas (≥) — cobertura dos operadores

1. **Roll-up / drill-down:** nº de matrículas por nível de ensino → por etapa detalhada → por escola, no município de São Carlos, 2024 (e drill-down UF → RA → município → escola).
2. **Roll-up:** distorção idade-série média por dependência administrativa e por ano (rede municipal vs. estadual vs. privada), 2015–2025.
3. **Slice-and-dice:** nº de matrículas filtrando `etapa = Fundamental Anos Finais` E `dependência = Estadual`, por cor/raça e por ano, em São Carlos.
4. **Pivot:** matriz escola × ano com nº de matrículas (linhas = EMEBs de São Carlos, colunas = anos 2015–2025).
5. **Drill-across:** por escola-ano, comparar nº de matrículas (Estrela A), taxa de abandono e distorção idade-série (Estrela B) e presença de internet banda larga / biblioteca / quadra (Estrela C) — via dimensões conformadas Escola e Tempo.

Todas usam SOMA/contagem e média ponderada — compatível com a aditividade definida em 7.2.

---

## 8. Riscos e limitações

| Tema | Risco | Mitigação |
|---|---|---|
| Sigilo / LGPD | `ID_ALUNO` e `ID_DOCENTE` são anonimizados e podem não ser estáveis entre anos → acompanhamento longitudinal individual limitado | Modelar no grão de matrícula/agregado; não prometer *tracking* de aluno |
| Rendimento não está no microdado de matrícula | Taxas vêm dos Indicadores/Censo do ano seguinte | Fonte 2 (Indicadores) com *join* defasado; documentar |
| Mudanças metodológicas | Ajustes em 2007, 2015, EJA, educação especial, forma de coletar rendimento | Restringir série (sugerido 2015–2025); notas técnicas por ano; atributo de "versão metodológica" |
| Nível "bairro" | Escola tem endereço/CEP (geocodável); **aluno não tem endereço** no microdado público | Bairro só para a dimensão Escola, com ressalva |
| Volume da matrícula | Dezenas de GB se Brasil inteiro | Recorte São Carlos (ou SP) para carga; particionar por ano/UF; usar espelho Base dos Dados no BigQuery para ETL |
| Comparabilidade entre redes | Municipal só tem infantil + fundamental; médio é estadual | Sempre *slice* por dependência administrativa; não comparar redes fora do escopo |
| Códigos que mudam | Códigos de etapa/curso revisados entre anos | Tabela de-para versionada na ETL |
| Data de referência | Censo = foto de uma quarta-feira de maio; não capta movimento do ano todo | Deixar claro que matrícula é *snapshot*, não fluxo |
| Licença CC BY-ND | Sem derivações na redistribuição do dado bruto | Redistribuir apenas resultados/agregados; citar INEP |

---

## 9. Recomendação — qual a melhor opção para São Carlos

### 9.1 Censo Escolar × Queimadas (temas candidatos)

| Critério | Censo Escolar | Queimadas (BDQueimadas) |
|---|---|---|
| Aderência à modelagem dimensional | **Alta** — entidades já separadas por grão; estrela cai pronta | Alta, mas exige decompor foco/evento/área |
| Extras do enunciado (degenerada, bugiganga, fato sem fato, constelação) | **Todos mapeiam limpo** | Todos possíveis, com mais esforço |
| Integração exigida | Real e controlável (códigos, dicionário, de-para) | Real, porém mais dura (ponto × grade × raster, fuso, satélite de referência) |
| Volume | **Excelente** (~47 M matrículas/ano) | Excelente (~250 M focos históricos) |
| Qualidade / estabilidade dos dados | **Alta** — anual, dicionário oficial, script de importação | Média — descontinuidade de satélite, omissão/comissão de detecção |
| Complexidade técnica de ETL | **Baixa/média** — CSV tabular | Média/alta — geoprocessing, *overlay*, raster MapBiomas, interpolação de clima |
| Precedente de literatura (DW/BI) | **Forte e direto** (dissertações INEP+DW) | Fraco em DW; forte em análise espaço-temporal e ML |
| Ângulo de ML | Bom (evasão/rendimento) | **Muito bom** (previsão de queimadas, muitos papers) |
| Riqueza espacial / SOLAP | Baixa (escola/município como ponto) | **Alta** (hotspots, Kernel, densidade) |
| Encaixe em política pública municipal | **Muito forte** — SME já usa Censo/IDEB; decisões municipais diretas (creche, busca ativa, infraestrutura) | Forte, mas o combate a incêndio florestal é majoritariamente **estadual** (Operação SP Sem Fogo); município tem papel de apoio |
| Risco de entrega no prazo do trabalho | **Baixo** | Médio (geoprocessing consome tempo) |
| Originalidade | Menor (muitos TCCs) — precisa de diferencial | Maior |

### 9.2 Veredito

**Para o Primeiro Trabalho Prático de SCC0245 e o contexto de São Carlos, recomenda-se o Censo Escolar.** Ele entrega uma **constelação de fatos "de livro-texto"** com integração real porém domável, dados volumosos e limpos, ETL de baixo risco (CSV tabular, sem geoprocessing), precedente acadêmico direto para a fundamentação, e — o ponto decisivo — **um stakeholder municipal concreto e cooperativo** (Secretaria Municipal de Educação de São Carlos), com decisões que o DW alimenta diretamente: planejamento de vagas (creche/pré-escola), priorização de busca ativa por distorção idade-série e abandono, e alocação de investimento em infraestrutura.

O tema de queimadas é mais original e mais forte em ML e em análise espacial, mas carrega risco de cronograma (geoprocessing, raster, fuso, satélite de referência) e sua governança de política pública é predominantemente estadual — menos "São Carlos".

**Se o grupo quiser o melhor dos dois:** manter o Censo Escolar como espinha dorsal e, como *drill-across* extra, cruzar com um fato ambiental leve e tabular (ex.: dias de aula × dias com risco de fogo alto, ou matrículas × qualidade do ar do SISAM por mês) — sem entrar em raster. Assim se aproveita parte da pesquisa de queimadas sem herdar seu custo técnico.

### 9.3 Melhor opção de ingestão dentro do Censo Escolar

- **Fonte primária:** microdados oficiais do INEP (ESCOLAS, TURMAS, MATRICULA_SUDESTE, DOCENTES_SUDESTE), com o dicionário XLSX.
- **Segunda fonte:** Indicadores Educacionais do INEP (TDI + taxas de rendimento) — habilita a Estrela B e o *drill-across*.
- **Aceleradores:** espelho da **Base dos Dados** (BigQuery) já traz `id_municipio` IBGE e `id_escola` padronizados — usar para prototipar a ETL e conferir contagens; **QEdu** para validar indicadores da rede.
- **Recorte:** **município de São Carlos, todas as dependências administrativas**, série **2015–2025** (10 anos, pós-ajustes metodológicos, tendência sem estourar volume). Manter também a carga de **SP inteiro** como camada de comparação/volume.
- **Processos centrais:** Matrículas + Fluxo/Rendimento + Infraestrutura (3 estrelas + constelação); Docente como 4ª estrela opcional.

---

## 10. Referências

### INEP — Censo Escolar e microdados
- [Microdados do Censo Escolar — INEP (Dados Abertos)](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-escolar)
- [Microdados — INEP (página geral)](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados)
- [Estatísticas do Censo Escolar — INEP / Inep Data](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/inep-data/estatisticas-censo-escolar)
- [Censo Escolar da Educação Básica 2023 — Resumo Técnico (PDF, INEP)](https://download.inep.gov.br/publicacoes/institucionais/estatisticas_e_indicadores/resumo_tecnico_censo_escolar_2023.pdf)
- [Microdados públicos do Censo Escolar da Educação Básica — dados.gov.br](https://dados.gov.br/dados/conjuntos-dados/inep-microdados-do-censo-escolar-da-educacao-basica)
- [Censo Escolar — WikiLAI / Fiquem Sabendo (unidades de investigação e análise)](https://wikilai.fiquemsabendo.com.br/wiki/Censo_Escolar)
- [Censo Escolar (Microdados) — INEP/MEC — Brazil Visible (acesso programático)](https://brazilvisible.org/docs/apis/educacao/censo-escolar/)
- [Censo Escolar – Educação Básica — Comitê de Estatísticas Sociais / IBGE (metadados)](https://ces.ibge.gov.br/base-de-dados/metadados/inep/educacao-basica.html)

### Base dos Dados / QEdu / portais estaduais
- [Censo Escolar — Base dos Dados](https://basedosdados.org/dataset/dae21af4-4b6a-42f4-b94a-4c2061ea9de5)
- [Explorando o Censo Escolar com a Base dos Dados — DEV Community](https://dev.to/basedosdados/explorando-o-censo-escolar-com-a-base-dos-dados-1a89)
- [São Carlos: IDEB por escola — QEdu](https://qedu.org.br/municipio/3548906-sao-carlos/ideb/escolas)
- [Distorção Idade-Série — QEdu Conteúdos](https://conteudos.qedu.org.br/academia/distorcao-idade-serie/)
- [Microdados do Censo Escolar — Dados Abertos SP](https://dadosabertos.des.sp.gov.br/dataset/122fb99c-9cb1-4b10-b0f2-6760f61f08da)
- [Microdados do Censo Escolar — Dados Abertos da Educação SP](https://dados.educacao.sp.gov.br/dataset/microdados-do-censo-escolar)

### Literatura branca — DW/BI com dados do INEP
- [A construção de um data warehouse utilizando os indicadores educacionais do INEP — SciELO Preprints](https://preprints.scielo.org/index.php/scielo/preprint/view/2166)
- [A construção de um data warehouse utilizando os indicadores educacionais do INEP — Repositório UFSM (Manancial)](https://repositorio.ufsm.br/handle/1/21897)
- [Transformando a Educação: utilizando Data Warehouse e Business Intelligence para aprimorar a tomada de decisões educacionais — Revista Tópicos](https://revistatopicos.com.br/artigos/transformando-a-educacao-utilizando-data-warehouse-e-business-intelligence-para-aprimorar-a-tomada-de-decisoes-educacionais)
- [Uso de Business Intelligence para Visualização de indicadores educacionais — Monografia UESPI (PDF)](https://sistemas2.uespi.br/bitstream/tede/2293/2/Monografia%20Completa.pdf)
- [A utilização de dados públicos abertos na construção de um Data Warehouse — TGI, Universidade Nova de Lisboa (PDF)](https://run.unl.pt/bitstream/10362/42451/1/TGI0158.pdf)
- [Uma solução de Business Intelligence para a área académica da U. Porto (PDF)](https://repositorio-aberto.up.pt/bitstream/10216/138519/2/520461.pdf)

### Literatura branca — ML com Censo Escolar
- [Previsão da Evasão Escolar através da Análise de Dados (microdados INEP) — WAPLA/SBC (PDF)](https://sol.sbc.org.br/index.php/wapla/article/download/26127/25950/)
- [Análise de Dados com Machine Learning: Classificação de Alunos em Risco de Evasão Escolar — Apoena (UniJorge)](https://publicacoes.unijorge.com.br/apoena/article/view/154)
- [Predição de Evasão Escolar em Colégios — Apoena (UniJorge, PDF)](https://publicacoes.unijorge.com.br/apoena/article/download/308/277/592)
- [Análise de Classificadores para Predição de Evasão em um Curso — ACOTB (UNIVALI)](https://periodicos.univali.br/index.php/acotb/article/view/21005/12100)

### Literatura branca/cinzenta — fluxo escolar e política pública
- [Reprovação, distorção idade-série e abandono escolar — UNICEF Brasil](https://www.unicef.org/brazil/relatorios/reprovacao-distorcao-idade-serie-e-abandono-escolar)
- [Abandono e evasão escolar: emergência da busca ativa como política pública pós-pandemia — SciELO/FCC](http://educa.fcc.org.br/scielo.php?script=sci_arttext&pid=S1519-39932024000100421)
- [Censo Escolar expõe desigualdades educacionais, abandono da EJA e desafios para políticas públicas — Ação Educativa](https://acaoeducativa.org.br/censo-escolar-expoe-desigualdades-educacionais-abandono-da-eja-e-desafios-para-as-politicas-publicas/)
- [Distorção idade-série: levantamentos e caracterização — BRAJETS (PDF)](https://brajets.com/brajets/article/download/1210/743/7804)
- [Reprovação escolar e desenvolvimento social — Revista Contexto & Educação (UNIJUÍ)](https://www.revistas.unijui.edu.br/index.php/contextoeducacao/article/view/17121)

### São Carlos — rede e desempenho
- [Escolas Municipais de Educação Básica (EMEBs) — Prefeitura de São Carlos](https://saocarlos.sp.gov.br/index.php/educacao/115328-endereco-e-telefone-das-emebs.html)
- [Escolas municipais de São Carlos superam média nacional do IDEB — Prefeitura de São Carlos (2026)](https://saocarlos.sp.gov.br/index.php/noticias-2026/181252-escolas-municipais-de-sao-carlos-superam-media-nacional-do-ideb.html)
- [IDEB 2025: escolas municipais de São Carlos superam média nacional — São Carlos em Rede](https://saocarlosemrede.com.br/ideb-2025-sao-carlos-escolas-municipais/)
- [Secretaria Municipal de Educação de São Carlos — site oficial](https://www.educacaosaocarlos.net.br/)
- [São Carlos — Panorama — IBGE Cidades](https://cidades.ibge.gov.br/v4/brasil/sp/sao-carlos/panorama)
