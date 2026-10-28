# Índice da documentação

| Documento | Para quê |
|---|---|
| [`arquitetura-medalhao.md`](arquitetura-medalhao.md) | fluxo de dados Bronze → Silver → Gold → Serving, tabelas de cada camada, execução, testes de qualidade, estrutura do repositório, marcos e riscos |
| [`dados-e-perguntas.md`](dados-e-perguntas.md) | as fontes (conteúdo, formato, limites, estado de verificação) e as perguntas que o projeto responde |
| [`escopo-geografico.md`](escopo-geografico.md) | como o escopo vai de Brasil a UF e município; o que muda por fonte |
| [`modelagem.md`](modelagem.md) | processos de negócio, grão, dimensões, fatos, constelação |
| [`integracao.md`](integracao.md) | chaves, padronização de valores, layouts por ano, valores especiais |
| [`consultas.md`](consultas.md) | as 10 consultas, cada uma com a decisão que apoia |
| [`priorizacao.md`](priorizacao.md) | ranking de estrelas e consultas e cenários de corte do escopo |
| [`viabilidade.md`](viabilidade.md) | verificação do modelo contra os dados, e o que falta confirmar |
| [`glossario.md`](glossario.md) | termos (TDI, SAEB, IDEB, INSE, Sedap, medalhão…) |
| [`relatorio/`](relatorio/) | relatório em LaTeX para o Overleaf (`main.tex`, `referencias.bib`) |
| [`historico/`](historico/) | documentos superados, mantidos só como registro |
| [`apresentacao/`](apresentacao/) | material da apresentação |

## Convenções

- **Estado de verificação** nos documentos de dados: **[V]** conferido na fonte oficial ou no arquivo; **[T]** conferido só em fonte secundária ou de terceiros; **[P]** ainda não verificado.
- Datas de consulta às fontes estão no apêndice do relatório.
- Mudanças no modelo devem ser feitas em `modelagem.md` e refletidas no relatório e nas consultas.
- Hierarquias: `a ≺ b` significa que `a` é mais detalhado que `b` (escola ≺ município ≺ UF).
