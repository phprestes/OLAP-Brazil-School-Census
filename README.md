# Data Warehouse do Censo Escolar

Projeto da disciplina SCC0245 (Processamento Analítico de Dados, ICMC/USP): um *data warehouse* sobre a educação básica brasileira, com recorte configurável (Brasil, qualquer UF ou qualquer município) e foco inicial em São Carlos/SP.

## O que há aqui

- Modelo dimensional com **7 esquemas estrela** (matrícula, rendimento e distorção, turmas e docentes, desempenho escolar, formação docente, população residente e infraestrutura) em uma constelação de fatos.
- **Oito consultas OLAP**, cada uma ligada a uma decisão de gestão.
- Fontes públicas: microdados do Censo Escolar, Indicadores Educacionais e IDEB por escola (INEP), e população e localidades do IBGE.
- Pipeline previsto em **lakehouse medalhão** (Bronze → Silver → Gold), com Spark e Delta Lake, e camada de consulta em DuckDB.

## Documentação

O entregável é o relatório em [`docs/relatorio/`](docs/relatorio/) (`main.tex` e `referencias.bib`, para o Overleaf). A documentação em `docs/` descreve o mesmo modelo com mais detalhe; o índice está em [`docs/README.md`](docs/README.md).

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

O código será implementado na Entrega 2. Os comandos previstos estão em [`docs/arquitetura-medalhao.md`](docs/arquitetura-medalhao.md), seção 7.

## Dados

Os dados não entram no repositório: licença CC BY-ND 3.0 do INEP e volume. O pipeline os baixa das fontes oficiais, com a verificação TLS sempre ligada.
