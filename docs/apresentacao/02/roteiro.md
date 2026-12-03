# Roteiro da apresentação

Apresentação do segundo trabalho prático de SCC0245, pensada para servidores da educação de São Carlos: o que o *data warehouse* do Censo Escolar responde sobre o município e o que mais ele permite analisar. O arquivo para apresentar é [`apresentacao.pdf`](apresentacao.pdf). [`apresentacao.pptx`](apresentacao.pptx) é a versão editável, com as falas nas notas do apresentador.

Os dois são gerados por [`gerar_slides.js`](gerar_slides.js), que lê os números de `resultados/*.csv`. Para gerar:

1. Rode `make consultas` (ou `make tudo`), para criar os CSVs.
2. Nesta pasta, rode `npm install pptxgenjs react-icons react react-dom sharp`.
3. Rode `node gerar_slides.js`.

O slide do painel usa [`painel.png`](painel.png), uma captura do painel com São Carlos em 2025.

Os números das consultas vêm dos CSVs, e uma nova carga os atualiza. Ficam fixos no código o volume e as conferências do pipeline (slide 17) e os nomes das escolas: revise-os a cada carga. O PDF sai pelo LibreOffice, se estiver instalado; senão, exporte o `.pptx` pelo PowerPoint.

## 1. Formato

| Item | Valor |
|---|---|
| Público | servidores e conselheiros da educação de São Carlos, sem formação em computação |
| Tempo de apresentação | 15 minutos no máximo; roteiro planejado para **13 min 45 s**, com 1 min 15 s de folga |
| Partes | 4 blocos, um por integrante |
| Slides | 21 |

**Linguagem.** O público quer saber o que as análises permitem decidir, não como foram feitas.
- Os slides falam em "alunos atrasados", "6º ao 9º ano", "metade das escolas" e "base única".
- O termo técnico aparece uma vez, entre parênteses ou numa faixa, para a banca: *data warehouse*, distorção idade-série, esquema estrela, constelação de fatos.
- O nome de cada consulta (Q1 a Q8) e a operação OLAP ficam nas notas do apresentador e no canto do slide de perguntas.

O enunciado pede:
- um slide com os integrantes e o título;
- o contexto do trabalho;
- os esquemas estrela e a constelação de fatos corrigidos;
- ao menos dois esquemas estrela implementados e povoados;
- ao menos cinco consultas (2 *roll-up* ou *drill-down*, 1 *slice and dice*, 1 *pivot*, 1 *drill-across*), cada uma com o SQL, o resultado em tabela e o resultado em gráfico;
- as correções do primeiro trabalho, ressaltadas.

Os slides mostram os gráficos e mantêm as estrelas, a constelação e as correções, em linguagem simples. O SQL e as tabelas de resultado ficam no Apêndice C do relatório (e no PDF único da entrega), porque não cabem em 15 minutos nem interessam ao público.

**Estrutura de *storytelling*:**
- **Abertura:** o problema, o que construímos, as seis perguntas de gestão e as fontes.
- **O que os dados mostram:** uma resposta por pergunta, sempre com a conclusão no título e o gráfico que a sustenta.
- **Como funciona:** os cinco assuntos (estrelas), as referências comuns (constelação), o que melhoramos e a atualização automática.
- **Possibilidades:** o painel interativo e as próximas análises.
- **Fechamento:** três decisões.

Os slides não indicam quem fala; o grupo define.

## 2. Cronograma

| # | Slide | Bloco | Tempo | Acumulado |
|---|---|---|---|---|
| 1 | Capa | 1 | 0:20 | 0:20 |
| 2 | O problema: 91%, 57% e 5 escolas | 1 | 0:50 | 1:10 |
| 3 | O que construímos: reúne, confere, responde | 1 | 0:45 | 1:55 |
| 4 | Seis perguntas de quem decide | 1 | 0:40 | 2:35 |
| 5 | Quatro fontes públicas | 1 | 0:35 | 3:10 |
| 6 | Retrato: 49.004 matrículas, 58% no fundamental (Q1) | 2 | 0:35 | 3:45 |
| 7 | Vagas: creche 57%, pré-escola 91% (Q6) | 2 | 0:55 | 4:40 |
| 8 | Quem atende cada etapa (Q4) | 2 | 0:40 | 5:20 |
| 9 | Professores da rede estadual (Q3) | 2 | 0:45 | 6:05 |
| 10 | Turmas por sala (Q7) | 3 | 0:40 | 6:45 |
| 11 | Alunos atrasados do 6º ao 9º ano (Q2) | 3 | 0:50 | 7:35 |
| 12 | Cinco escolas prioritárias (Q5) | 3 | 0:55 | 8:30 |
| 13 | Internet, biblioteca e IDEB em SP (Q8) | 3 | 0:45 | 9:15 |
| 14 | Cinco assuntos (esquemas estrela) | 4 | 0:40 | 9:55 |
| 15 | Sete referências comuns (constelação) | 4 | 0:35 | 10:30 |
| 16 | O que melhoramos desde a 1ª versão | 4 | 0:45 | 11:15 |
| 17 | Atualização automática | 4 | 0:30 | 11:45 |
| 18 | Painel interativo | 4 | 0:45 | 12:30 |
| 19 | Próximas análises | 4 | 0:45 | 13:15 |
| 20 | Três decisões | 4 | 0:30 | 13:45 |
| 21 | Perguntas | 4 | — | 13:45 |

**Marcos de tempo:**
- o bloco 2 começa no slide 6, perto de 3:10;
- o bloco 3, no slide 10, perto de 6:05;
- o bloco 4, no slide 14, perto de 9:15.

**Se o tempo apertar:**
- no slide 6, falar só o total;
- no slide 10, só o título;
- no slide 17, só os três números;
- no slide 19, escolher duas ideias.

O slide 16 (o que melhoramos) não pode ser pulado: o enunciado pede que as correções sejam ressaltadas.

## 3. Falas por slide

Os tópicos são o que precisa ser dito, não um texto para ler. As notas do `.pptx` trazem as mesmas falas, com os números e o nome técnico de cada consulta.

### Bloco 1: abertura (slides 1 a 5, 3:10)

**1. Capa (0:20)**
- Grupo e tema: dados públicos da educação básica, reunidos num só lugar, para quem decide em São Carlos.

**2. O problema (0:50)**
- Três números de São Carlos que nenhuma base pública mostra sozinha:
  - pré-escola em relação às crianças de 4 e 5 anos;
  - creche em relação às de 0 a 3 anos;
  - escolas do 6º ao 9º ano com nota baixa no IDEB e muito abandono.
- Hoje isso exige juntar planilhas enormes à mão (cerca de 400 colunas por ano). Nós automatizamos.

**3. O que construímos (0:45)**
- Três verbos: reúne as fontes, confere com os números oficiais, responde as perguntas.
- O nome técnico, *data warehouse*, aparece uma vez, para a banca.

**4. Seis perguntas (0:40)**
- Cada pergunta é uma decisão de gestão.
- A partir daqui, cada slide de resultado traz a conclusão no título.

**5. Fontes (0:35)**
- Censo Escolar, indicadores educacionais e IDEB, do INEP; Censo Demográfico 2022, do IBGE. Todas públicas e gratuitas.
- Carga: todo o estado de São Paulo, de 2022 a 2025; os exemplos são de São Carlos.

### Bloco 2: o que os dados mostram (slides 6 a 9, 2:55)

**6. Retrato (0:35)**
- 49.004 matrículas em 2025, 58% no ensino fundamental.

**7. Vagas (0:55)**
- Compara as matrículas com as crianças na idade de cada etapa.
- A pré-escola é obrigatória e tem 553 matrículas a menos que crianças de 4 e 5 anos.
- A creche (57%) — que atendia aos 50% do PNE 2014–2024 — fica abaixo dos 60% da Meta 1.a do PNE 2026–2036 (Lei nº 15.388/2026); a meta mede crianças atendidas na idade, que a taxa bruta só aproxima.
- Acima de 100% entram alunos atrasados e de outras cidades.

**8. Quem atende (0:40)**
- O município responde pela creche e pela pré-escola; o estado, pelo 6º ao 9º ano e pelo médio.
- A rede privada tem cerca de um quarto das matrículas.

**9. Professores (0:45)**
- Na rede estadual, os vínculos de professores caíram 24% desde 2022; as turmas caíram 1% nos anos finais e 10% no médio.
- Antes de concluir que faltam professores, conferir com a Diretoria de Ensino se o registro mudou.

### Bloco 3: o que os dados mostram (slides 10 a 13, 3:10)

**10. Salas (0:40)**
- Estadual e municipal têm cerca de 1,5 turma por sala em uso; a privada, 1,0.
- A sala serve a mais de um turno: o dado mostra ocupação, não falta de sala.

**11. Alunos atrasados (0:50)**
- Na rede municipal, a parcela de alunos atrasados do 6º ao 9º ano cai, mas fica acima do estado desde 2023.
- Uma escola, a EMEB Profa. Dalila Galli, puxa a média. Na rede estadual, São Carlos fica abaixo do estado.

**12. Escolas prioritárias (0:55)**
- Cinco escolas estaduais estão, ao mesmo tempo, na metade com IDEB mais baixo e na metade com mais abandono.
- A ação depende de um plano com a rede estadual.

**13. Infraestrutura (0:45)**
- No estado inteiro, porque São Carlos tem poucas escolas em cada perfil.
- Nas redes municipais, escolas sem banda larga têm IDEB menor; na estadual, o IDEB quase não muda.
- É uma associação, não prova de que a internet causa a nota.

### Bloco 4: como funciona, possibilidades e fechamento (slides 14 a 21, 4:30)

**14. Cinco assuntos (0:40)**
- Por dentro, os dados ficam em cinco assuntos; cada um registra um acontecimento e o que se mede nele.
- O maior, Atendimento, juntou três assuntos da 1ª versão. No jargão, cada assunto é um esquema estrela.

**15. Referências comuns (0:35)**
- Sete referências (quando, onde, que escola, que etapa...) ligam os assuntos; é por elas que as fontes se cruzam.
- No jargão, o conjunto é a constelação de fatos.

**16. O que melhoramos (0:45)**
- Nove pontos da avaliação da 1ª versão e o que mudou.
- Destacar a fusão em Atendimento e o calendário único.

**17. Atualização (0:30)**
- Baixar, guardar, limpar e juntar, organizar, responder.
- 981 mil registros; 6 de 6 conferências com os totais oficiais; um comando refaz tudo quando sai um novo Censo.

**18. Painel (0:45)**
- As análises não ficam presas a esta apresentação: o painel refaz tudo para qualquer cidade de SP e qualquer ano.
- Se houver tempo, abrir o painel ao vivo e trocar de cidade.

**19. Próximas análises (0:45)**
- O trabalho pesado está feito; novas perguntas viram novas análises sobre a mesma base.
- Ser honesto sobre os limites: a população por idade é de 2022, e dados próprios da prefeitura precisariam ser incluídos.

**20. Três decisões (0:30)**
- Completar a pré-escola e ampliar a creche.
- Acompanhar a EMEB Dalila Galli.
- Apoiar as cinco escolas estaduais.

**21. Perguntas**
- Agradecer e abrir para perguntas.

## 4. Perguntas prováveis da banca

| Pergunta | Resposta curta | Bloco |
|---|---|---|
| Por que cinco estrelas, e não sete como na 1ª entrega? | Matrícula, turmas e docentes, e rendimento e distorção, tinham o mesmo grão (escola × etapa × ano): viraram a estrela Atendimento. As demais têm grão ou origem diferentes. | 4 |
| Por que a taxa passa de 100%? | É a taxa bruta: o numerador inclui alunos fora da idade e de outros municípios. A líquida exigiria a idade do aluno por etapa, que o Censo público não traz. | 2 |
| A queda de vínculos é falta de professores? | Não dá para afirmar: vínculo conta o professor em cada etapa e escola, e a maior queda foi de 2022 para 2023, o que pode ser mudança de registro. | 2 |
| O que é cada consulta, em termos de OLAP? | Q1 *drill-down* e *roll-up*; Q2 *roll-up*; Q3 *slice and dice*; Q4 *pivot*; Q5, Q6, Q7 e Q8 *drill-across*. Está nas notas de cada slide. | 2 e 3 |
| Por que a Q8 usa o estado inteiro? | São Carlos tem poucas escolas em cada perfil de infraestrutura; perfis com menos de 10 escolas ficam de fora para não parecerem tendência. | 3 |
| Como fazem a média das taxas? | Média ponderada pelas matrículas da mesma escola, etapa e ano, na estrela Atendimento. | 3 |
| Onde estão o SQL e as tabelas? | No Apêndice C do relatório (SQL, tabela e gráfico de cada consulta) e no PDF da entrega; o repositório tem `src/sql/03_consultas.sql`, que o painel interativo também executa. | 4 |
| Os números batem com os oficiais? | Sim: a validação compara as matrículas com os totais do Censo e a população com os grupos de idade do IBGE (6 de 6 verificações sem erro). | 4 |

## 5. Antes da apresentação

- Ensaiar uma vez com cronômetro, cada um no seu bloco.
- Conferir que os números dos slides batem com o relatório (os dois vêm da mesma carga).
- Ter o painel aberto (`make painel`) para mostrar outro município, se a banca pedir.
- Levar o PDF e o `.pptx`.
