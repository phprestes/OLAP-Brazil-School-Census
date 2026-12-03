# Modelagem dimensional

O modelo tem **5 estrelas** numa constelação de fatos, **7 dimensões** e **8 consultas** ([`05-consultas.md`](05-consultas.md)). É o modelo do relatório da segunda entrega (`docs/relatorio/02/main.tex`, Seção 2), que traz os desenhos na notação da disciplina. Mudanças devem ser feitas no relatório e aqui ao mesmo tempo, e refletidas em `src/sql/01_criar_tabelas.sql` e em `src/censo_dw/c03_gold/`.

**Convenção de hierarquia.** `a ≺ b` significa que `a` é mais detalhado que `b` (município ≺ UF). *Drill-down* desce a hierarquia; *roll-up* sobe.

## 1. Processos de negócio e grão

| # | Tabela de fatos | Fato (evento de negócio) | Grão (uma linha) | Dimensões | Fonte |
|---|---|---|---|---|---|
| 1 | `atendimentoEscolar` | atendimento de alunos numa etapa, por uma escola, num ano | escola × etapa × ano | tempo, escola, localizacao, etapa, infraestrutura | F1 Censo e F2 Indicadores |
| 2 | `desempenhoEscolar` | resultado de uma escola numa etapa, numa edição do IDEB | escola × etapa × edição | tempo, escola, localizacao, etapa, infraestrutura | F3 IDEB |
| 3 | `formacaoDocente` | distribuição das docências de uma escola e etapa por grupo de adequação | escola × etapa × grupo × ano | tempo, escola, localizacao, etapa, grupoAdequacao | F2 Indicadores (AFD) |
| 4 | `populacao` | residência de pessoas de uma idade num município | município × idade × ano do Censo Demográfico | tempo, localizacao, faixaEtaria | F4 IBGE |
| 5 | `infraestruturaEscola` | condições físicas de uma escola num ano | escola × ano | tempo, escola, localizacao, infraestrutura | F1 Censo |

Em cada tabela de fatos, a chave primária é a combinação das chaves estrangeiras.

**Por que escola e etapa nas estrelas 1 a 3.** O INEP publica os microdados do Censo no nível de escola (LAI e LGPD), sem aluno, turma ou docente individuais. A matrícula por série só existe nos arquivos de 2023 em diante; de 2015 a 2022 há apenas o total por etapa. A etapa é o nível mais fino publicado de forma uniforme no período. As estrelas 4 e 5 têm outro grão: a população é por município e idade, e a infraestrutura é da escola, sem etapa.

**Por que estas cinco estrelas.** A matrícula, as turmas, os docentes, o rendimento e a distorção têm as mesmas dimensões e o mesmo grão. Por isso ficam numa só tabela (`atendimentoEscolar`), e a matrícula, que é o peso das taxas, está na mesma linha delas. As outras quatro estrelas ficam separadas:
- **IDEB:** é bienal, vem de outro processo (o SAEB) e só existe para três etapas.
- **AFD:** tem grão mais fino (grupo).
- **Infraestrutura:** tem grão mais grosso (sem etapa); dividi-la por etapa exigiria um rateio arbitrário.
- **População:** não tem escola nem etapa.

A justificativa completa está nas Tabelas 1 e 2 do relatório 02.

**Período.**
- O pipeline foi projetado para 2015–2025 e testado com 2022–2025, que é a carga atual (`periodo.anos` em `config/pipeline.yaml`).
- O AFD só existe de 2016 em diante.
- O arquivo do IDEB traz edições desde 2005, mas só entram as edições dentro do período.

## 2. Dimensões

| Dimensão | Atributos (PK em primeiro) | Hierarquias | Fonte |
|---|---|---|---|
| `tempo` | chaveTempo, data, dia, mes, trimestre, semestre, ano, fase | data ≺ mes ≺ trimestre ≺ semestre ≺ ano ≺ fase (mês, trimestre e semestre qualificados pelo ano) | gerada |
| `escola` (SCD tipo 2) | chaveEscola, coEntidade, nomeEscola, zona, dependencia, esfera | escola ≺ dependencia ≺ esfera | F1 |
| `localizacao` | chaveLocalizacao, codMunicipio, municipio, uf, regiao, pais | municipio ≺ uf ≺ regiao ≺ pais | F4 |
| `etapa` | chaveEtapa, etapaDetalhada, nivel, faixaEtariaReferencia | etapaDetalhada ≺ nivel | de-para entre F1, F2 e F3 |
| `infraestrutura` (bugiganga) | chaveInfraestrutura, temBiblioteca, temLabCiencias, temLabInformatica, temQuadra, temInternet, temBandaLarga, temAlimentacao, temAguaRedePublica, temEnergiaRedePublica, temEsgotoRedePublica | — | F1 |
| `grupoAdequacao` | chaveGrupoAdequacao, grupo, descricao | — | Nota Técnica INEP nº 020/2014 |
| `faixaEtaria` | chaveFaixaEtaria, idade, faixaEscolar, etapaReferencia | idade ≺ faixaEscolar | F4 |

`tempo`, `escola`, `localizacao` e `etapa` são compartilhadas por mais de uma estrela; `infraestrutura` também (estrelas 1, 2 e 5). `grupoAdequacao` e `faixaEtaria` pertencem a uma estrela cada.

### 2.1 Dicionário de atributos

**tempo** (uma linha por dia do período; povoada antes das demais tabelas)

| Atributo | Significado |
|---|---|
| chaveTempo | chave artificial |
| data, dia, mes, trimestre, semestre, ano | calendário |
| fase | pré-pandemia (até 2019), pandemia (2020 e 2021), pós-pandemia (2022 em diante) |

Cada fato aponta para a data de referência do seu ano:
- **Censo do ano *t*, taxas do ano letivo *t* e edição *t* do IDEB:** última quarta-feira de maio de *t*, substituível em `datas_referencia_censo` se o Leia-me do pacote informar outra data.
- **População:** 31/07/2022, data de referência do Censo Demográfico.

**escola** (uma linha por escola e por versão cadastral)

| Atributo | Significado | Povoamento |
|---|---|---|
| chaveEscola | chave artificial; nova a cada versão | gerada |
| coEntidade | código INEP da escola (8 dígitos) | F1/F2 `CO_ENTIDADE`; F3 `ID_ESCOLA` |
| nomeEscola | nome normalizado (maiúsculas, espaços únicos) | F1 `NO_ENTIDADE` |
| zona | Urbana ou Rural | F1 `TP_LOCALIZACAO` |
| dependencia | Federal, Estadual, Municipal ou Privada | F1 `TP_DEPENDENCIA` (1–4) |
| esfera | Pública ou Privada | regra sobre `dependencia` |

A geografia não fica em `escola`: o município de cada escola em cada ano vai para `chaveLocalizacao` no fato.

**localizacao**: município, UF e região pelo código IBGE, da API de Localidades; `pais` é constante. Traz todos os municípios do país, mesmo com recorte por UF.

**etapa**

| etapaDetalhada | nivel | faixaEtariaReferencia |
|---|---|---|
| Creche | Educação infantil | 0-3 |
| Pré-escola | Educação infantil | 4-5 |
| Anos iniciais | Ensino fundamental | 6-10 |
| Anos finais | Ensino fundamental | 11-14 |
| Ensino médio | Ensino médio | 15-17 |
| EJA fundamental | EJA | — |
| EJA médio | EJA | — |

O Dicionário de Indicadores (item C.3) usa as faixas 4–6 e 7–14; o modelo separa anos iniciais e finais. Educação profissional e especial ficam fora, porque a especial em classes comuns e parte da profissional (integrada ao médio) já estão contadas nas etapas regulares.

**grupoAdequacao**: grupos 1 a 5 do AFD:
1. licenciatura na disciplina, ou bacharelado com complementação pedagógica;
2. bacharelado na disciplina, sem complementação;
3. licenciatura em outra área;
4. outra formação superior;
5. sem superior completo.

**faixaEtaria**: `idade` de 0 a 17, convertida do texto do SIDRA. `faixaEscolar` agrupa as idades em 0–3, 4–5, 6–10, 11–14 e 15–17. `faixaEscolar` liga cada idade à etapa, pelo mesmo valor de `etapa.faixaEtariaReferencia`; `etapaReferencia` guarda o nome dessa etapa (`etapa.etapaDetalhada`).

**infraestrutura**: uma linha por combinação distinta dos 10 indicadores `IN_*`. Nulo significa "não informado".

## 3. Fatos e agregação

| Tabela de fatos | Medida | Classe | Agregação |
|---|---|---|---|
| atendimentoEscolar | `qtMatriculas`, `qtTurmas` | aditiva [A] | SOMA em todas as dimensões; entre anos, conta registros de vários Censos, não alunos distintos |
| | `qtDocentes` | semiaditiva [S] | SOMA entre escolas dentro de uma etapa (vínculos professor-escola); não entre etapas nem no tempo |
| | `taxaAprovacao`, `taxaReprovacao`, `taxaAbandono`, `taxaDistorcao` | não aditiva [N] | média ponderada por `qtMatriculas` da mesma linha, sem as linhas nulas |
| desempenhoEscolar | `notaMatematica`, `notaPortugues`, `notaPadronizada`, `indicadorRendimento`, `ideb` | não aditiva [N] | média ponderada por `qtMatriculas` de `atendimentoEscolar` na mesma escola, etapa e ano (aproximação; ver abaixo) |
| formacaoDocente | `pcDocencias` | não aditiva [N] | média ponderada por `qtTurmas` de `atendimentoEscolar`; dentro da escola, os grupos somam 100% |
| populacao | `qtPessoas` | semiaditiva [S] | SOMA entre idades e municípios; não no tempo (estoque) |
| infraestruturaEscola | `qtSalasUtilizadas`, `qtEquipDvd`, `qtEquipSom`, `qtEquipTv`, `qtEquipMultimidia` | semiaditiva [S] | SOMA entre escolas; não no tempo (estoque) |

Média ponderada: $\bar{x}=\sum_i x_i m_i / \sum_i m_i$.

- **IDEB:** o valor por escola é o oficial do INEP. A média entre escolas é aproximação: o INEP calcula o IDEB de rede e município a partir das notas e da aprovação da rede inteira, e a média de N × P não é o produto das médias.
- **`pcDocencias`:** percentual das docências (professor × disciplina × turma) da escola, na etapa, em cada grupo. As turmas aproximam o número de docências, que não é publicado.
- **Razões das consultas:** taxa de escolarização bruta, turmas por sala e matrículas por equipamento são calculadas depois de somar numerador e denominador.
- **Sem dados esparsos:** matrícula zero ou nula e células `--` ou `ND` não geram linha de fato.

## 4. Recursos de modelagem

| Recurso | Uso |
|---|---|
| Chave artificial | todas as dimensões; o código natural (`coEntidade`, `codMunicipio`) é atributo |
| Dimensão bugiganga | `infraestrutura`, ligada às estrelas 1, 2 e 5 |
| Dimensão que muda lentamente (técnica 2) | `escola`: nova tupla quando nome, zona ou dependência mudam; cada fato aponta para a versão vigente no seu ano |
| Constelação de fatos | as 5 estrelas, ligadas pelas dimensões compartilhadas; *drill-across* pelas chaves dessas dimensões |
| Dimensão degenerada | não usada: nenhuma fonte pública traz identificador de matrícula, turma ou docente |
| Tabela de fatos sem fatos | não usada: a oferta de uma etapa equivale a haver linha em `atendimentoEscolar` |
