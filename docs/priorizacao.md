# Priorização: o que manter se o projeto for enxugado

O modelo tem 9 estrelas e 10 consultas; o enunciado exige 2 estrelas, 3 assuntos, 2 fontes e 5 consultas (2 *roll-up/drill-down*, 1 *slice and dice*, 1 *pivot*, 1 *drill-across*). Este documento ordena estrelas e consultas para que o grupo possa cortar escopo sem perder requisitos.

## 1. Critérios

| Critério | Pergunta |
|---|---|
| Requisito | A estrela ou consulta é necessária para cobrir um operador ou um item do enunciado? |
| Decisão | Responde a uma decisão de gestão clara, ligada a uma meta pública (PNE)? |
| Dependência | Outras estrelas ou consultas dependem dela (pesos, *drill-across*)? |
| Custo e risco | A fonte já foi baixada e conferida? O layout é estável? Há lacunas de anos? |
| Recurso das aulas | Demonstra um recurso de modelagem que nenhuma outra estrela demonstra? |

## 2. Ranking das estrelas

| # | Estrela | Por que fica nessa posição | Recursos das aulas que leva |
|---|---|---|---|
| 1 | `matricula` (1) | base de tudo: Q1 e Q4, e pesos de Q2, Q5, Q6 e Q10; fonte estável e já conferida | estrela, hierarquias geográfica e de etapa |
| 2 | `rendimentoDistorcao` (2) | fluxo escolar (Q2); segunda fonte (Indicadores), com integração real (dependência em texto × código) | dimensão com vários papéis (`tempo`) |
| 3 | `populacao` (7) | dá a Q6, a pergunta de maior valor de decisão (cobertura de vagas contra as metas do PNE); fonte pequena e simples | dimensão conformada reduzida (`localizacao`), segunda plataforma (IBGE) |
| 4 | `turmasDocentes` (3) | capacidade instalada (Q3, o *slice and dice* do núcleo), turmas para a Q10 e peso do AFD; mesma fonte da estrela 1, custo baixo | medida semiaditiva entre etapas e escolas |
| 5 | `desempenhoEscolar` (4) | aprendizagem por escola; indispensável para a priorização (Q5) e para a Q8; um único arquivo (edição de 2025) traz todas as edições | — |
| 6 | `infraestruturaEscola` (9) | Q10 e, com a bugiganga, a Q8; mesma fonte da estrela 1 | dimensão bugiganga e minidimensão (`infraestrutura`) |
| 7 | `formacaoDocente` (5) | enriquece a Q5; sozinha não sustenta uma consulta | — |
| 8 | `desempenhoSaeb` (8) | equidade (Q9) tem valor, mas a estrela fica isolada (grão de UF, liga-se às outras só por `tempo` e `etapa`), traz três dimensões próprias e arquivos de ~650 MB por edição | minidimensão (`perfilAluno`) |
| 9 | `ofertaEtapa` (6) | redundante com a estrela 1 (a oferta equivale a haver matrícula); a Q7 sai da estrela 1 | fato sem fatos |

Se o grupo quiser manter um fato sem fatos que não seja redundante, a substituta natural da estrela 6 é `funcionamentoEscola` (escola × ano × situação de funcionamento), que registra também escolas paralisadas, sem matrícula (ver [`modelagem.md`](modelagem.md), seção 5).

## 3. Ranking das consultas

| # | Consulta | Operador | Estrelas | Por que fica nessa posição |
|---|---|---|---|---|
| 1 | Q1 oferta por etapa e território | *roll-up/drill-down* | 1 | requisito; base do planejamento de vagas |
| 2 | Q6 cobertura de vagas | *drill-across* | 1, 7 | requisito (*drill-across*) com o maior valor de decisão; ligada à meta de creche do PNE |
| 3 | Q2 distorção e abandono | *roll-up/drill-down* | 2 (pesos da 1) | requisito (segundo *roll-up*); política de fluxo |
| 4 | Q4 quem atende cada etapa | *pivot* | 1 | único *pivot*; repartição entre redes |
| 5 | Q3 turmas e docentes | *slice and dice* | 3 | *slice and dice* do núcleo; contratação |
| 6 | Q5 priorização de escolas | *drill-across* | 1, 2, 4, 5 | maior uso prático (lista de escolas), mas depende de 4 estrelas |
| 7 | Q10 turmas e alunos por sala | *drill-across* | 1, 3, 9 | *drill-across* mais literal (dimensões físicas em comum); barato |
| 8 | Q8 infraestrutura e resultado | *slice and dice* | 2, 4 + bugiganga | mostra a bugiganga; comparação só descritiva |
| 9 | Q9 desigualdade por cor/raça e NSE | *roll-up* | 8 | valor alto, custo alto e só por UF |
| 10 | Q7 desertos de oferta | ausência | 6, 7 | no nível de município devolve poucos casos; precisa de geolocalização para ter valor |

## 4. Cenários de corte

| Cenário | Estrelas | Consultas | Fontes | O que se perde |
|---|---|---|---|---|
| **Mínimo** (cobre o enunciado) | 1, 2, 3, 7 | Q1, Q2, Q3, Q4, Q6 | Censo, Indicadores, IBGE | bugiganga, fato sem fatos, aprendizagem; dimensões `infraestrutura`, `grupoAdequacao`, `unidadeFederacao`, `rede`, `perfilAluno` saem |
| **Recomendado** | 1, 2, 3, 7, 4, 9 | mínimo + Q5 (sem a estrela 5), Q8, Q10 | + IDEB | formação docente, equidade por UF, fato sem fatos |
| **Completo** | as 9 | as 10 | as 5 | — |

O cenário recomendado mantém todos os operadores, as duas fontes exigidas com integração real, a constelação, a bugiganga, a minidimensão, a dimensão com vários papéis e a dimensão conformada reduzida, e corta o que é mais caro (SAEB) ou redundante (oferta). O fato sem fatos só volta se o grupo adotar `funcionamentoEscola`.
