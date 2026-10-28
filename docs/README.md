# Índice da documentação

| Documento | Para quê |
|---|---|
| [`relatorio/`](relatorio/) | relatório entregue (LaTeX, para o Overleaf: `main.tex` e `referencias.bib`) |
| [`modelagem.md`](modelagem.md) | processos de negócio, grão, dimensões, fatos e agregação |
| [`consultas.md`](consultas.md) | as 8 consultas, com a operação OLAP e a decisão que apoiam |
| [`dados-e-perguntas.md`](dados-e-perguntas.md) | as fontes F1 a F4 (conteúdo, formato, limites) e as perguntas de negócio |
| [`integracao.md`](integracao.md) | chaves, padronização de valores, layouts por ano e valores especiais |
| [`viabilidade.md`](viabilidade.md) | verificação de cada estrela e consulta contra os dados, e o que falta confirmar |
| [`escopo-geografico.md`](escopo-geografico.md) | como o escopo vai de Brasil a UF e município |
| [`arquitetura-medalhao.md`](arquitetura-medalhao.md) | camadas Bronze, Silver, Gold e Serving, execução, qualidade e estrutura do repositório |
| [`glossario.md`](glossario.md) | termos (TDI, AFD, IDEB, SIDRA, medalhão…) |
| [`apresentacao/`](apresentacao/) | material da apresentação |

## Convenções

- **Estado de verificação** nos documentos de dados: **[V]** conferido nos arquivos oficiais; **[P]** ainda não verificado.
- Datas de consulta às fontes estão nas referências do relatório (`referencias.bib`).
- O modelo é um só: mudanças devem ser feitas no relatório e em `modelagem.md` ao mesmo tempo, e refletidas em `consultas.md`.
- Numeração: estrelas 1 a 7 e consultas Q1 a Q8, como no relatório.
- Hierarquias: `a ≺ b` significa que `a` é mais detalhado que `b` (escola ≺ município ≺ UF).
