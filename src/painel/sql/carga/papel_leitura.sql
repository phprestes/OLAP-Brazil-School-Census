-- Papel somente leitura do app. Roda depois de 01_criar_tabelas.sql, cujo DROP TABLE apaga os GRANT.
-- Uso: psql -v papel=painel_leitura -v senha=... -f papel_leitura.sql (idempotente)
SELECT format('CREATE ROLE %I LOGIN', :'papel')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'papel') \gexec
ALTER ROLE :"papel" WITH LOGIN PASSWORD :'senha';
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'papel') \gexec
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO :"papel";
GRANT SELECT ON ALL TABLES IN SCHEMA public TO :"papel";
