-- =====================================================================
-- Carga: lê os CSVs gerados por etl/transformar.py (pasta dados/tratados)
-- Uso, a partir da raiz do projeto:
--   psql -d censo_dw -v ON_ERROR_STOP=1 -f sql/02_carregar.sql
-- Recarrega tudo: pode ser executado quantas vezes for preciso.
-- =====================================================================
BEGIN;
TRUNCATE atendimentoEscolar, desempenhoEscolar, formacaoDocente, populacao,
         infraestruturaEscola, tempo, escola, localizacao, etapa, infraestrutura,
         grupoAdequacao, faixaEtaria;

-- 1) dimensões
\copy tempo          FROM 'dados/tratados/tempo.csv'          WITH (FORMAT csv, HEADER true)
\copy escola         FROM 'dados/tratados/escola.csv'         WITH (FORMAT csv, HEADER true)
\copy localizacao    FROM 'dados/tratados/localizacao.csv'    WITH (FORMAT csv, HEADER true)
\copy etapa          FROM 'dados/tratados/etapa.csv'          WITH (FORMAT csv, HEADER true)
\copy infraestrutura FROM 'dados/tratados/infraestrutura.csv' WITH (FORMAT csv, HEADER true)
\copy grupoAdequacao FROM 'dados/tratados/grupoAdequacao.csv' WITH (FORMAT csv, HEADER true)
\copy faixaEtaria    FROM 'dados/tratados/faixaEtaria.csv'    WITH (FORMAT csv, HEADER true)

-- 2) tabelas de fatos (as chaves estrangeiras são verificadas pelo banco)
\copy atendimentoEscolar FROM 'dados/tratados/atendimentoEscolar.csv' WITH (FORMAT csv, HEADER true)
\copy desempenhoEscolar    FROM 'dados/tratados/desempenhoEscolar.csv'    WITH (FORMAT csv, HEADER true)
\copy formacaoDocente      FROM 'dados/tratados/formacaoDocente.csv'      WITH (FORMAT csv, HEADER true)
\copy populacao            FROM 'dados/tratados/populacao.csv'            WITH (FORMAT csv, HEADER true)
\copy infraestruturaEscola FROM 'dados/tratados/infraestruturaEscola.csv' WITH (FORMAT csv, HEADER true)
COMMIT;

ANALYZE;
