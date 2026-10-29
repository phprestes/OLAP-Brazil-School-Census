# Roteiro da apresentação

Apresentação do primeiro trabalho prático de SCC0245: o *data warehouse* do Censo Escolar. O arquivo para apresentar é [`apresentacao.pdf`](apresentacao.pdf). [`apresentacao.pptx`](apresentacao.pptx) é a versão editável, com as falas nas notas do apresentador. Os dois são gerados por [`gerar_slides.js`](gerar_slides.js): nesta pasta, `npm install pptxgenjs react-icons react react-dom sharp` e depois `node gerar_slides.js`. O PDF sai pelo LibreOffice, se estiver instalado; senão, exporte o `.pptx` pelo PowerPoint.

## 1. Formato

| Item | Valor |
|---|---|
| Tempo de apresentação | 20 minutos no máximo; roteiro planejado para **18 minutos**, com 2 de folga |
| Perguntas e discussão | 20 minutos, com a banca |
| Integrantes | 4, com cerca de 4 min 30 s cada |
| Slides | 23 |

O enunciado pede: motivação para o tema e os assuntos de interesse; as fontes de dados, os esquemas estrela, a constelação de fatos e as consultas; e as decisões tomadas na especificação. Todos falam, com tempo parecido.

**Ênfase.** Problema e fontes são apresentados em alto nível, em cerca de 4 minutos. O restante (cerca de 14 minutos) é a solução: as sete estrelas, uma por slide, as tabelas de dimensão e de fato, a constelação e as consultas, com diagramas e exemplos.

A divisão de quem fala está só neste roteiro, não nos slides; pode ser trocada, desde que cada pessoa fique com uma parte inteira.

## 2. Cronograma

| # | Slide | Quem | Tempo | Acumulado |
|---|---|---|---|---|
| 1 | Capa | Larissa | 0:20 | 0:20 |
| 2 | A informação existe, mas não conversa entre si | Larissa | 1:15 | 1:35 |
| 3 | O modelo parte das decisões de gestão | Larissa | 1:05 | 2:40 |
| 4 | Quatro fontes públicas e um grão comum | Larissa | 1:00 | 3:40 |
| 5 | Propomos mais do que o mínimo, de propósito | Larissa | 0:50 | 4:30 |
| 6 | Sete processos de negócio | Laura | 0:45 | 5:15 |
| 7 | Estrela 1: matrícula | Laura | 0:55 | 6:10 |
| 8 | Estrela 2: rendimento e distorção | Laura | 0:55 | 7:05 |
| 9 | Estrela 3: turmas e docentes | Laura | 0:55 | 8:00 |
| 10 | Estrela 4: desempenho escolar | Laura | 0:55 | 8:55 |
| 11 | Estrela 5: formação docente | Luysa | 0:50 | 9:45 |
| 12 | Estrela 6: população | Luysa | 0:50 | 10:35 |
| 13 | Estrela 7: infraestrutura | Luysa | 0:50 | 11:25 |
| 14 | Tabelas de dimensão | Luysa | 1:00 | 12:25 |
| 15 | Tabelas de fatos | Luysa | 1:00 | 13:25 |
| 16 | Constelação de fatos | Pedro | 0:50 | 14:15 |
| 17 | Oito consultas, cinco operações | Pedro | 0:25 | 14:40 |
| 18 | Q1 e Q2: roll-up e drill-down | Pedro | 0:50 | 15:30 |
| 19 | Q3, Q8 e Q4: slice and dice e pivot | Pedro | 0:50 | 16:20 |
| 20 | Q5, Q6 e Q7: drill-across | Pedro | 0:50 | 17:10 |
| 21 | Q6: onde falta vaga | Pedro | 0:30 | 17:40 |
| 22 | Limites e próximos passos | Pedro | 0:15 | 17:55 |
| 23 | Perguntas | Pedro | — | 17:55 |

**Marcos de tempo:** slide 6 perto de 4:30; slide 11 perto de 9:00; slide 16 perto de 13:30. Quem não estiver falando acompanha o relógio. Se o tempo apertar: nas estrelas 3, 5 e 7, falar só o grão e a medida (cerca de 30 s cada); o slide 21 pode ser pulado, porque o resultado da Q6 já aparece no slide 20.

## 3. Falas por slide

Os tópicos são o que precisa ser dito, não um texto para ler. As mesmas falas estão nas notas do `.pptx`.

### Parte 1 — Larissa (4:30): problema, dados e escopo

**1. Capa (0:20)**
- Apresentar o grupo e o tema: um *data warehouse* do Censo Escolar, com foco em São Carlos e escopo configurável para qualquer município, estado ou o país.

**2. A informação existe, mas não conversa entre si (1:15)**
- O Censo Escolar cobre todas as escolas públicas e privadas, todo ano.
- Matrícula, fluxo, aprendizagem e população estão em bases diferentes, com formatos e anos diferentes.
- Um gestor não consegue cruzar isso escola a escola. Exemplo de pergunta real: quais escolas têm IDEB baixo, abandono alto e professores sem formação adequada? É o que o DW responde.

**3. O modelo parte das decisões de gestão (1:05)**
- Seis decisões: planejar vagas, repartir responsabilidades entre redes, dimensionar professores e salas, corrigir o fluxo, priorizar escolas, investir em infraestrutura.
- Cada uma vira uma consulta (Q1 a Q8), apresentadas no fim.

**4. Quatro fontes públicas e um grão comum (1:00)**
- Censo Escolar, Indicadores Educacionais e IDEB por escola, do INEP; população do IBGE. O enunciado pede duas fontes.
- Grão: escola × etapa × ano. Os dados públicos são por escola (LAI e LGPD), e a série só existe nos arquivos a partir de 2023; a etapa existe em todo o período.
- As fontes compartilham os códigos de escola e de município, o que permite a integração.

**5. Propomos mais do que o mínimo, de propósito (0:50)**
- O enunciado pede 2 estrelas e 5 consultas; propomos 7 e 8.
- Motivo: os dados públicos têm riscos. O layout muda entre anos (arquivo único até 2024, seis tabelas em 2025), as planilhas são largas e com cabeçalhos complexos, e há colunas que aparecem e somem.
- Núcleo garantido primeiro: estrelas 1, 2, 3 e 6 com Q1, Q2, Q3, Q4 e Q6 já cobrem tudo o que o enunciado exige, inclusive todas as operações. O restante amplia a análise; se alguma fonte travar, a entrega mínima continua de pé.
- Transição: “a Laura começa a apresentar as estrelas”.

### Parte 2 — Laura (4:25): estrelas 1 a 4

**6. Sete processos de negócio (0:45)**
- Sete processos, sete tabelas de fatos; juntos respondem quanto se atende, quanto se deveria atender, com que capacidade, eficiência, qualidade e professores.
- Em verde, o núcleo. Para cada estrela: processo, grão, dimensões e fatos.

**7. Estrela 1: matrícula (0:55)**
- Notação: dimensões em branco com chave artificial; fato em verde, com as chaves estrangeiras que formam a chave primária, e a medida em azul.
- Grão: escola × etapa × ano-censo.
- `qtMatriculas` é semiaditiva: soma entre escolas e etapas, não entre anos.
- É a estrela mais usada: Q1, Q4, Q6, Q7 e peso das médias.

**8. Estrela 2: rendimento e distorção (0:55)**
- Grão: escola × etapa × ano letivo.
- Quatro taxas, não aditivas: média ponderada pelas matrículas da estrela 1.
- A dimensão `infraestrutura` (bugiganga) permite comparar o fluxo conforme as condições da escola.

**9. Estrela 3: turmas e docentes (0:55)**
- Mesmas dimensões da matrícula, outro processo: capacidade instalada.
- Turmas somam entre escolas e etapas; docentes não somam entre etapas, e a soma entre escolas conta vínculos professor-escola.

**10. Estrela 4: desempenho escolar (0:55)**
- Grão: escola × etapa × edição bienal do IDEB.
- Notas e Ideb não aditivos. O Ideb de cada escola é oficial; a média entre escolas é só aproximação do Ideb de uma rede.
- Transição: “a Luysa segue com as outras três estrelas”.

### Parte 3 — Luysa (4:30): estrelas 5 a 7, dimensões e fatos

**11. Estrela 5: formação docente (0:50)**
- O indicador conta docências: cada professor em cada disciplina e turma.
- `pcDocencias` em cinco grupos de adequação, que somam 100%; o grupo 1 é a formação adequada.
- Média ponderada pelas turmas.

**12. Estrela 6: população (0:50)**
- Única estrela sem escola: grão município × idade × 2022.
- `localizacao` repete os níveis de escola a partir do município; `faixaEtaria` traz a etapa de referência, que liga a população à matrícula.
- `qtPessoas` é semiaditiva: somar dois Censos contaria as mesmas pessoas.

**13. Estrela 7: infraestrutura (0:50)**
- Grão: escola × ano, sem etapa, porque salas e equipamentos são da escola inteira.
- Quantidades no fato; indicadores sim/não na dimensão bugiganga, compartilhada com rendimento e desempenho.

**14. Tabelas de dimensão (1:00)**
- Sete dimensões, todas com chave artificial; o código da fonte vira atributo.
- Hierarquias: escola até país e até esfera; etapa até Educação Básica; ano até fase; idade até faixa escolar.
- `infraestrutura` é bugiganga; `escola` muda lentamente (nova linha por mudança cadastral).

**15. Tabelas de fatos (1:00)**
- Nenhuma medida é aditiva em todas as dimensões.
- Contagens são semiaditivas: somam entre escolas, não entre anos.
- Taxas, notas e percentuais são não aditivos: média ponderada pelo denominador certo.
- Transição: “o Pedro mostra como as estrelas se ligam e as consultas”.

### Parte 4 — Pedro (4:30): constelação e consultas

**16. Constelação de fatos (0:50)**
- Dimensões conformadas: tempo em 7 estrelas, escola em 6, etapa em 5, infraestrutura em 3.
- A população se liga pela localização (níveis de escola a partir do município) e pela faixa etária ligada à etapa.

**17. Oito consultas, cinco operações (0:25)**
- Duas de roll-up e drill-down, duas de slice and dice, uma de pivot, três de drill-across.

**18. Q1 e Q2 (0:50)**
- Q1 navega duas hierarquias: país até escola, e nível até etapa. São Carlos, 2024: fundamental 28.258 = anos iniciais 16.066 + anos finais 12.192.
- Q2 faz roll-up do abandono até o município, a UF e o país, com média ponderada. Anos finais, 2023: estadual 0,87%, municipal 0,21%, privada 0%.

**19. Q3, Q8 e Q4 (0:50)**
- Q3: slice no município e no ano; dice em etapas e redes. Rede estadual, 2024: 260 turmas e 578 vínculos nos anos finais.
- Q8: o mesmo operador, abrindo pelas combinações da bugiganga.
- Q4: pivot da mesma informação, de etapa × rede para rede × ano, para ver a evolução de cada rede.

**20. Q5, Q6 e Q7 (0:50)**
- Drill-across compara estrelas pela dimensão em comum.
- Q5 junta rendimento, desempenho e formação por escola, etapa e ano: a lista de escolas a priorizar.
- Q6 sobe a matrícula ao município e junta com a população pela etapa e faixa etária.
- Q7 junta matrícula, turmas e infraestrutura por escola e ano.
- Cada estrela é agregada ao nível comum antes da junção.

**21. Q6: onde falta vaga (0:30)**
- 2022: creche 57,3%, pré-escola 90,9%, demais etapas acima de 100%.
- Acima de 100% não é sobra de vaga; a creche é onde falta cobertura, e é meta do PNE.

**22. Limites e próximos passos (0:15)**
- Limites: sem dado individual, população de um só ano, Ideb de rede aproximado, docentes como vínculos.
- Entrega 2: primeiro o núcleo, depois o restante.

**23. Perguntas**
- Agradecer e abrir para a banca.

## 4. Perguntas prováveis da banca

| Pergunta | Resposta curta | Quem responde |
|---|---|---|
| Por que sete estrelas, se o enunciado pede duas? | Margem contra os riscos dos dados (layouts que mudam, planilhas largas, colunas que somem). O núcleo (estrelas 1, 2, 3 e 6; Q1 a Q4 e Q6) já cumpre o enunciado e vem primeiro. | Larissa |
| Por que o grão não é a matrícula individual? | O INEP só publica dados por escola (LAI e LGPD); o dado individual tem risco de reidentificação e fica restrito ao acesso controlado do INEP. | Larissa |
| Por que etapa e não série? | A série só existe nos arquivos de 2023 em diante; com série, 2015 a 2022 não seriam comparáveis. | Larissa |
| Por que usar o IDEB e não os microdados do SAEB? | O SAEB mascara escola e município; o IDEB por escola traz o código real e casa com o Censo. | Laura |
| Por que a dimensão tempo tem `tipoAno`? | O mesmo número de ano significa coisas diferentes em cada fonte (ano-censo, ano letivo, edição do IDEB, Censo Demográfico); o tipo explícito evita misturar. A junção entre estrelas usa o atributo ano. | Laura |
| O Ideb do município calculado no DW é o oficial? | Não. O valor por escola é oficial; a média entre escolas é aproximação, porque o INEP calcula a rede com todos os alunos, e a média de N × P não é o produto das médias. | Laura |
| Por que a população é semiaditiva se só há 2022? | População é retrato: somar dois Censos contaria as mesmas pessoas. A regra vale quando outro Censo entrar. | Luysa |
| Por que docentes não somam entre etapas nem entre escolas? | O mesmo professor atua em mais de uma etapa e em mais de uma escola; a soma entre escolas conta vínculos, não pessoas. | Luysa |
| Por que não há fato sem fato nem dimensão degenerada? | Não há identificador de matrícula ou turma nos dados públicos; e a oferta de etapa, candidata a fato sem fato, é o mesmo que haver linha de matrícula. | Luysa |
| Como fazem drill-across entre grãos diferentes (escola e município)? | Agregam a estrela de escola até o município antes de juntar, pelo código do município, que tem os mesmos valores em `escola` e `localizacao`. | Pedro |
| Como a taxa passa de 100%? | É a taxa bruta: o numerador inclui alunos fora da idade e de outros municípios. A taxa líquida exigiria a idade do aluno por etapa, que o Censo público não traz. | Pedro |
| Que peso usam nas médias e qual a limitação? | Matrícula da mesma escola, etapa e ano (turmas, no AFD). A taxa de rendimento é calculada sobre o fim do ano, e o peso é a matrícula de maio. | Pedro |

## 5. Antes da apresentação

- Ensaiar uma vez com cronômetro, cada um na sua parte.
- Conferir os números dos slides 18 a 21 contra o relatório.
- Ter o relatório aberto, caso a banca peça detalhes de povoamento e integração (que ficaram fora dos slides).
- Levar o PDF e o `.pptx`.
