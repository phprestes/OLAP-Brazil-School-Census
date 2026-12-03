# Índice da documentação

Os documentos numerados seguem a ordem de leitura: dos dados e perguntas ao modelo, à integração, à arquitetura do pipeline e às consultas.

| Documento | Para quê |
|---|---|
| [`01-dados-e-perguntas.md`](01-dados-e-perguntas.md) | as fontes F1 a F4 (conteúdo, formato, limites) e as decisões de gestão |
| [`02-modelagem.md`](02-modelagem.md) | processos de negócio, grão, as 5 estrelas, dimensões, medidas e agregação |
| [`03-integracao.md`](03-integracao.md) | regras de T1 a T3: limpeza, conflitos de nome, valor e layout, despivotagem e tempo |
| [`04-arquitetura-medalhao.md`](04-arquitetura-medalhao.md) | lakehouse (bronze, silver, gold) e serving, passos E1 a C2, estrutura do repositório e execução |
| [`05-consultas.md`](05-consultas.md) | as 8 consultas, com a operação OLAP, as estrelas, a junção e a decisão que apoiam; o painel interativo (`src/painel/`) |
| [`06-escopo-geografico.md`](06-escopo-geografico.md) | como o recorte vai de Brasil a UF e município |
| [`07-viabilidade.md`](07-viabilidade.md) | verificação de cada estrela e consulta contra os dados, e o que falta confirmar |
| [`glossario.md`](glossario.md) | termos (TDI, AFD, IDEB, SIDRA, medalhão, drill-across…) |
| [`guia/guia.pdf`](guia/guia.pdf) | guia de leitura do trabalho inteiro, da lógica de negócio ao código, para estudar e defender o trabalho; fonte em `guia/guia.md`, compilado com `make guia` |
| [`relatorio/`](relatorio/) | relatórios entregues: `01/` (1ª entrega) e `02/` (2ª entrega, fonte da verdade do modelo atual), em LaTeX |
| [`apresentacao/`](apresentacao/) | material das apresentações, por entrega (`01/`, `02/`) |

## Convenções

- **Estado de verificação** nos documentos de dados: **[V]** conferido nos arquivos oficiais; **[P]** ainda não verificado.
- Datas de consulta às fontes estão nas referências do relatório (`relatorio/02/referencias.bib`).
- O modelo é um só. Uma mudança vai, no mesmo trabalho, para:
  - o relatório da entrega corrente (`relatorio/02/main.tex`);
  - `02-modelagem.md`;
  - `src/sql/01_criar_tabelas.sql`;
  - o código em `src/censo_dw/`;
  - e é refletida em `05-consultas.md`.
- Numeração: estrelas 1 a 5 e consultas Q1 a Q8, como no relatório 02.
- Hierarquias: `a ≺ b` significa que `a` é mais detalhado que `b` (município ≺ UF).
