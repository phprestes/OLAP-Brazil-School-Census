-- =====================================================================
-- Passo C1: carga dos CSVs da camada gold (data/03_gold/csv, passo T5)
-- Uso: make carregar   (ou, de dentro da pasta de dados:
--      psql -d censo_dw -v ON_ERROR_STOP=1 -f ../src/sql/02_carregar.sql)
-- Os caminhos são relativos à pasta de dados; recarrega tudo numa transação.
-- =====================================================================
BEGIN;
TRUNCATE atendimentoEscolar, desempenhoEscolar, formacaoDocente, populacao,
         infraestruturaEscola, tempo, escola, localizacao, etapa, infraestrutura,
         grupoAdequacao, faixaEtaria, conferencia.matriculas, conferencia.populacao;

-- 1) dimensões
\copy tempo          FROM '03_gold/csv/tempo.csv'          WITH (FORMAT csv, HEADER true)
\copy escola         FROM '03_gold/csv/escola.csv'         WITH (FORMAT csv, HEADER true)
\copy localizacao    FROM '03_gold/csv/localizacao.csv'    WITH (FORMAT csv, HEADER true)
\copy etapa          FROM '03_gold/csv/etapa.csv'          WITH (FORMAT csv, HEADER true)
\copy infraestrutura FROM '03_gold/csv/infraestrutura.csv' WITH (FORMAT csv, HEADER true)
\copy grupoAdequacao FROM '03_gold/csv/grupoAdequacao.csv' WITH (FORMAT csv, HEADER true)
\copy faixaEtaria    FROM '03_gold/csv/faixaEtaria.csv'    WITH (FORMAT csv, HEADER true)

-- 2) tabelas de fatos (chaves estrangeiras e domínios verificados pelo banco)
\copy atendimentoEscolar   FROM '03_gold/csv/atendimentoEscolar.csv'   WITH (FORMAT csv, HEADER true)
\copy desempenhoEscolar    FROM '03_gold/csv/desempenhoEscolar.csv'    WITH (FORMAT csv, HEADER true)
\copy formacaoDocente      FROM '03_gold/csv/formacaoDocente.csv'      WITH (FORMAT csv, HEADER true)
\copy populacao            FROM '03_gold/csv/populacao.csv'            WITH (FORMAT csv, HEADER true)
\copy infraestruturaEscola FROM '03_gold/csv/infraestruturaEscola.csv' WITH (FORMAT csv, HEADER true)

-- 3) totais das fontes para a validação
\copy conferencia.matriculas FROM '03_gold/csv/conferenciaMatriculas.csv' WITH (FORMAT csv, HEADER true)
\copy conferencia.populacao  FROM '03_gold/csv/conferenciaPopulacao.csv'  WITH (FORMAT csv, HEADER true)
COMMIT;

ANALYZE;
