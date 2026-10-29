# Roteiro da apresentação

Apresentação do primeiro trabalho prático de SCC0245: o *data warehouse* do Censo Escolar. Os slides estão em [`apresentacao.pptx`](apresentacao.pptx), gerados por [`gerar_slides.js`](gerar_slides.js); as falas de cada slide também estão nas notas do apresentador. O `.pptx` pode ser editado direto no PowerPoint ou no Google Slides; para regenerá-lo a partir do script, rode nesta pasta `npm install pptxgenjs react-icons react react-dom sharp` e depois `node gerar_slides.js`.

## 1. Formato

| Item | Valor |
|---|---|
| Tempo de apresentação | 20 minutos no máximo; roteiro planejado para **18 minutos**, com 2 de folga |
| Perguntas e discussão | 20 minutos, com a banca |
| Integrantes | 4, com tempo homogêneo: cerca de 4 min 30 s cada |
| Slides | 16 |

O enunciado pede: motivação para o tema e os assuntos de interesse; as fontes de dados, os esquemas estrela, a constelação de fatos e as consultas; e as decisões tomadas na especificação. Todos os integrantes precisam falar, com tempo parecido. A divisão abaixo segue a ordem do relatório; quem fala em cada parte pode ser trocado, desde que cada pessoa fique com uma parte inteira.

## 2. Cronograma

| # | Slide | Quem | Tempo | Acumulado |
|---|---|---|---|---|
| 1 | Capa | Larissa | 0:20 | 0:20 |
| 2 | O problema | Larissa | 1:20 | 1:40 |
| 3 | Decisões que o modelo apoia | Larissa | 1:20 | 3:00 |
| 4 | A descoberta que definiu o grão | Larissa | 1:30 | 4:30 |
| 5 | Quatro fontes, duas plataformas | Laura | 1:30 | 6:00 |
| 6 | O que conferimos nos arquivos | Laura | 1:30 | 7:30 |
| 7 | Integração: conflitos e regras | Laura | 1:30 | 9:00 |
| 8 | Sete processos de negócio | Luysa | 1:00 | 10:00 |
| 9 | Um esquema estrela: matrícula | Luysa | 1:15 | 11:15 |
| 10 | Dimensões e hierarquias | Luysa | 1:00 | 12:15 |
| 11 | Fatos e aditividade | Luysa | 1:15 | 13:30 |
| 12 | Constelação de fatos | Pedro | 1:15 | 14:45 |
| 13 | Oito consultas, cinco operações | Pedro | 1:00 | 15:45 |
| 14 | Exemplos: abandono e cobertura | Pedro | 1:15 | 17:00 |
| 15 | Limites e próximos passos | Pedro | 0:45 | 17:45 |
| 16 | Perguntas | Pedro | 0:15 | 18:00 |

**Marcos de tempo:** o slide 5 deve começar perto de 4:30; o slide 8, perto de 9:00; o slide 12, perto de 13:30. Quem não estiver falando acompanha o relógio e faz um sinal discreto se a parte passar de 5 minutos. Se o tempo apertar, o slide 10 pode ser resumido em uma frase (“as hierarquias estão no relatório”) e o slide 14 pode mostrar só o gráfico da cobertura.

## 3. Falas por slide

Os tópicos são o que precisa ser dito, não um texto para ler.

### Parte 1 — Larissa (4:30): problema e motivação

**1. Capa (0:20)**
- Apresentar o grupo e o tema: um *data warehouse* do Censo Escolar, com foco em São Carlos e escopo configurável para qualquer município, estado ou para o país.

**2. O problema (1:20)**
- O Censo Escolar é o principal levantamento da educação básica, feito todo ano com todas as escolas.
- Os dados existem, mas estão espalhados: microdados do Censo, indicadores, IDEB e população ficam em arquivos e formatos diferentes.
- Um gestor municipal não consegue cruzar, por exemplo, abandono, IDEB e formação dos professores de uma escola.
- Números de São Carlos para dar escala: 52.453 matrículas na educação básica em 2024; a cobertura da creche ficou em 57,3% em 2022.

**3. Decisões que o modelo apoia (1:20)**
- O modelo partiu das decisões, não dos dados: planejar vagas, repartir responsabilidades entre redes, dimensionar professores e salas, corrigir o fluxo escolar, priorizar escolas e orientar investimento em infraestrutura.
- Cada uma dessas decisões vira uma consulta; a Q1 à Q8 aparecem no fim.

**4. A descoberta que definiu o grão (1:30)**
- A ideia inicial era o grão de matrícula individual, como no exemplo de vendas das aulas: o item mais detalhado.
- Ao abrir os arquivos, vimos que o INEP publica o Censo por escola, e não por aluno, por causa da LAI e da LGPD. Um estudo para o INEP mostrou que dados individuais permitem reidentificar alunos.
- Segunda descoberta: a matrícula por série só aparece nos arquivos a partir de 2023; antes, só o total por etapa.
- Decisão: grão escola × etapa × ano em toda a série histórica, para que os anos sejam comparáveis.
- Transição: “a Laura mostra de onde vêm os dados e o que conferimos neles”.

### Parte 2 — Laura (4:30): fontes e integração

**5. Quatro fontes, duas plataformas (1:30)**
- F1, microdados do Censo Escolar: matrícula, turmas, docentes e infraestrutura por escola, de 2015 a 2025.
- F2, Indicadores Educacionais: rendimento, distorção idade-série e a adequação da formação docente (AFD).
- F3, IDEB por escola: notas, aprovação e Ideb, com o código real da escola.
- F4, IBGE: população por idade e município (SIDRA) e nomes de municípios.
- O enunciado pede duas fontes; usamos quatro, de duas plataformas, todas públicas e de cobertura nacional.

**6. O que conferimos nos arquivos (1:30)**
- Não confiamos só na documentação: abrimos os arquivos.
- O arquivo de rendimento “2021” é do ano letivo de 2021: as 96 taxas de aprovação por série batem com o IDEB 2021.
- O arquivo do IDEB 2025 traz todas as edições de 2005 a 2025, o que resolveu lacunas de 2017 e 2023.
- O código da escola casa entre fontes: 29 de 29 escolas de anos iniciais em São Carlos; a única que não casa no médio foi extinta em 2022.
- O dicionário diz que há matrícula por série desde 2007, mas os arquivos de 2015 a 2022 têm só 40 colunas, por etapa.

**7. Integração: conflitos e regras (1:30)**
- Mesmo dado, nomes diferentes: `CO_ENTIDADE` no Censo e `ID_ESCOLA` no IDEB.
- Mesmo dado, valores diferentes: dependência em código (1 a 4) no Censo e em texto nos Indicadores.
- Estrutura diferente: as fontes são “largas”, uma coluna por etapa ou por edição; despivotamos para uma linha por escola, etapa e ano.
- Significado diferente: o “ano” é ano-censo, ano letivo, edição do IDEB ou Censo Demográfico; guardamos esse tipo na dimensão tempo.
- Regra para divergências: definimos antes qual fonte prevalece (o Censo para dados da escola, o IBGE para nomes de municípios).
- Transição: “com os dados integrados, a Luysa mostra o modelo”.

### Parte 3 — Luysa (4:30): esquemas estrela

**8. Sete processos de negócio (1:00)**
- Sete processos, cada um com uma tabela de fatos: matrícula, rendimento e distorção, turmas e docentes, desempenho (IDEB), formação docente, população e infraestrutura.
- Juntos respondem: quanto se atende, quanto se deveria atender, com que capacidade, com que eficiência e com que qualidade.
- Seguimos os quatro passos: processo, grão, dimensões e fatos.

**9. Um esquema estrela: matrícula (1:15)**
- Mostrar a notação: dimensões em branco com a chave artificial; tabela de fatos em verde, com as chaves estrangeiras que formam a chave primária e a medida em azul.
- Grão: uma linha por escola, etapa e ano-censo.
- As outras seis estrelas seguem a mesma notação e estão no relatório.

**10. Dimensões e hierarquias (1:00)**
- Sete dimensões; três são compartilhadas por quase todas as estrelas: tempo, escola e etapa.
- Hierarquias: escola ≺ município ≺ UF ≺ região ≺ país; escola ≺ dependência ≺ esfera; etapa ≺ nível; ano ≺ fase; idade ≺ faixa escolar.
- Recursos do projeto: chave artificial, dimensão bugiganga (infraestrutura, com indicadores booleanos) e escola como dimensão que muda lentamente.

**11. Fatos e aditividade (1:15)**
- Nenhuma medida é aditiva em todas as dimensões: as contagens são retratos no tempo, e somar anos contaria o mesmo aluno, escola ou pessoa várias vezes.
- Semiaditivas: matrícula, turmas, docentes, população e infraestrutura somam entre escolas, mas não entre anos; docentes também não somam entre etapas.
- Não aditivas: taxas, notas, Ideb e percentual de docências usam média ponderada pela matrícula ou pelas turmas.
- Ressalva: a média dos Ideb das escolas aproxima, mas não substitui, o Ideb oficial de uma rede.
- Transição: “o Pedro mostra como as estrelas se ligam e o que dá para perguntar”.

### Parte 4 — Pedro (4:30): constelação e consultas

**12. Constelação de fatos (1:15)**
- As sete estrelas compartilham dimensões conformadas: tempo em todas, escola em seis, etapa em cinco, infraestrutura em três.
- A população está no município: a dimensão localização repete os níveis de escola a partir do município, com os mesmos valores.
- É isso que permite o *drill-across*: comparar medidas de estrelas diferentes pela dimensão em comum.

**13. Oito consultas, cinco operações (1:00)**
- Duas de roll-up e drill-down (Q1, Q2), duas de slice and dice (Q3, Q8), uma de pivot (Q4) e três de drill-across (Q5, Q6, Q7).
- O enunciado pede ao menos cinco; cada consulta corresponde a uma decisão do slide 3.

**14. Exemplos: abandono e cobertura (1:15)**
- Q2, anos finais em São Carlos, 2023: abandono de 0,87% na rede estadual, 0,21% na municipal e 0,0% na privada.
- Q6, taxa de escolarização bruta em 2022: creche 57,3%, pré-escola 90,9%, demais etapas acima de 100%.
- Acima de 100% não é sobra de vaga: entram alunos com atraso e de outros municípios. A creche é a etapa com cobertura incompleta, e é meta do Plano Nacional de Educação.

**15. Limites e próximos passos (0:45)**
- Limites: sem dado individual (não há trajetória de aluno), população em um único ano, Ideb de rede aproximado.
- Próximos passos (Entrega 2): pipeline em camadas Bronze, Silver e Gold com Spark, e consultas em DuckDB.

**16. Perguntas (0:15)**
- Agradecer e abrir para a banca.

## 4. Perguntas prováveis da banca

| Pergunta | Resposta curta | Quem responde |
|---|---|---|
| Por que o grão não é a matrícula individual? | O INEP só publica dados por escola (LAI e LGPD); o dado individual tem risco de reidentificação e fica restrito ao acesso controlado do INEP. | Larissa |
| Por que etapa e não série? | A série só existe nos arquivos de 2023 em diante; com série, os anos de 2015 a 2022 não seriam comparáveis. | Larissa |
| Por que usar o IDEB e não os microdados do SAEB? | O SAEB mascara escola e município; o IDEB por escola traz o código real e casa com o Censo. | Laura |
| Como sabem que o rendimento é do ano letivo? | As taxas de aprovação do arquivo de 2021 batem com as do IDEB 2021 em 96 de 96 casos em São Carlos; as do arquivo de 2022, em 53. | Laura |
| Por que a dimensão tempo tem `tipoAno`? | O mesmo número de ano significa coisas diferentes em cada fonte; o tipo explícito evita juntar ano-censo com ano letivo por engano. A junção entre estrelas usa o atributo ano. | Laura |
| Por que a população é semiaditiva se só há 2022? | População é retrato: somar dois Censos contaria as mesmas pessoas duas vezes. A regra vale para quando outro Censo entrar. | Luysa |
| Por que docentes não somam entre etapas nem entre escolas? | O mesmo professor atua em mais de uma etapa e em mais de uma escola; a soma entre escolas conta vínculos, não pessoas. | Luysa |
| O Ideb do município calculado no DW é o oficial? | Não. O valor por escola é oficial; a média entre escolas é aproximação, porque o INEP calcula o Ideb da rede com as notas e a aprovação da rede inteira, e a média de N × P não é o produto das médias. | Luysa |
| Por que não há fato sem fato nem dimensão degenerada? | Não há identificador de matrícula ou turma nos dados públicos; e a oferta de etapa, candidata a fato sem fato, é o mesmo que haver linha de matrícula. | Luysa |
| Como fazem drill-across entre grãos diferentes (escola e município)? | Agregam a estrela de escola até o município antes de juntar, e juntam pelo código do município, que tem os mesmos valores em escola e localização. | Pedro |
| Como a taxa passa de 100%? | É a taxa bruta: o numerador inclui alunos fora da idade e de outros municípios. A taxa líquida exigiria a idade do aluno por etapa, que o Censo público não traz. | Pedro |
| Que peso usam nas médias e qual a limitação? | Matrícula da mesma escola, etapa e ano (turmas, no caso do AFD). A taxa de rendimento é calculada sobre a situação no fim do ano, e o peso é a matrícula de maio. | Pedro |
| O que muda se o escopo for o Brasil inteiro? | Nada no modelo: todas as fontes são nacionais e o território é um parâmetro; só cresce o volume. | Pedro |

## 5. Antes da apresentação

- Ensaiar uma vez com cronômetro, cada um na sua parte.
- Conferir os números citados nos slides 2, 6 e 14 contra o relatório.
- Ter o relatório aberto para mostrar um esquema estrela completo, se a banca pedir.
- Levar o arquivo em `.pptx` e em PDF.
