# Data Warehouse do Censo Escolar

Projeto da disciplina SCC0245 (Processamento Analítico de Dados, ICMC/USP): um *data warehouse* sobre a educação básica brasileira, com recorte configurável (Brasil, qualquer UF ou qualquer município) e foco inicial em São Carlos/SP.

## O que há aqui

- Modelo dimensional com **9 esquemas estrela** (matrícula, rendimento e distorção, turmas e docentes, desempenho escolar, formação docente, oferta de etapa, população residente, desempenho por perfil e infraestrutura) e uma constelação de fatos.
- Pipeline em **lakehouse medalhão** (Bronze → Silver → Gold), com Spark e Delta Lake, e camada de consulta em DuckDB.
- Fontes públicas: microdados do Censo Escolar, Indicadores Educacionais, IDEB por escola e microdados do SAEB (INEP), e dados territoriais e demográficos do IBGE.
- Dez consultas OLAP (as cinco do enunciado e cinco ampliadas), cada uma ligada a uma decisão de gestão.

## Documentação

Comece por [`docs/README.md`](docs/README.md). Principais documentos:

| Documento | Assunto |
|---|---|
| [`docs/arquitetura-medalhao.md`](docs/arquitetura-medalhao.md) | camadas, execução, qualidade, estrutura do repositório |
| [`docs/dados-e-perguntas.md`](docs/dados-e-perguntas.md) | quais dados são usados e quais perguntas queremos responder |
| [`docs/escopo-geografico.md`](docs/escopo-geografico.md) | como mudar o escopo entre Brasil, UF e município |
| [`docs/modelagem.md`](docs/modelagem.md) | processos, grão, dimensões, fatos |
| [`docs/priorizacao.md`](docs/priorizacao.md) | o que manter se o escopo for enxugado |
| [`docs/viabilidade.md`](docs/viabilidade.md) | o que a modelagem exige e o que os dados entregam |
| [`docs/relatorio/`](docs/relatorio/) | relatório (LaTeX, para o Overleaf) |

## Estrutura

```
config/   parâmetros do pipeline (período, escopo, fontes, layouts por ano)
data/     bronze, silver, gold, serving (fora do git)
docs/     documentação e relatório
src/      código do pipeline (censo_dw)
sql/      DDL, views e consultas
tests/    testes unitários e de integração
```

## Como rodar

O código ainda será implementado na Entrega 2. Os comandos previstos estão em [`docs/arquitetura-medalhao.md`](docs/arquitetura-medalhao.md), seção 7.

## Dados

Os dados não entram no repositório: licença CC BY-ND 3.0 do INEP e volume. O pipeline os baixa das fontes oficiais, com a verificação TLS sempre ligada.
