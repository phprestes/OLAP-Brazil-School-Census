-- =====================================================================
-- Passo C2: validação da carga
-- Uso: psql -d censo_dw -f sql/04_validar.sql
-- Cada verificação deve retornar 0 linhas problemáticas, exceto os
-- totais, que devem ser comparados com as fontes oficiais.
-- =====================================================================

-- 1) Linhas por tabela
SELECT 'tempo' AS tabela, COUNT(*) FROM tempo
UNION ALL SELECT 'escola', COUNT(*) FROM escola
UNION ALL SELECT 'localizacao', COUNT(*) FROM localizacao
UNION ALL SELECT 'etapa', COUNT(*) FROM etapa
UNION ALL SELECT 'infraestrutura', COUNT(*) FROM infraestrutura
UNION ALL SELECT 'grupoAdequacao', COUNT(*) FROM grupoAdequacao
UNION ALL SELECT 'faixaEtaria', COUNT(*) FROM faixaEtaria
UNION ALL SELECT 'atendimentoEscolar', COUNT(*) FROM atendimentoEscolar
UNION ALL SELECT 'desempenhoEscolar', COUNT(*) FROM desempenhoEscolar
UNION ALL SELECT 'formacaoDocente', COUNT(*) FROM formacaoDocente
UNION ALL SELECT 'populacao', COUNT(*) FROM populacao
UNION ALL SELECT 'infraestruturaEscola', COUNT(*) FROM infraestruturaEscola;

-- 2) Totais para comparar com as fontes oficiais
--    Matrículas por ano em São Carlos: comparar com a Sinopse Estatística do INEP
--    (o relatório da 1ª entrega cita 28.258 matrículas no fundamental em 2024).
SELECT t.ano, e.nivel, SUM(f.qtMatriculas) AS matriculas
FROM atendimentoEscolar f
JOIN tempo t ON t.chaveTempo = f.chaveTempo
JOIN etapa e ON e.chaveEtapa = f.chaveEtapa
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
WHERE l.codMunicipio = 3548906
GROUP BY t.ano, e.nivel ORDER BY t.ano, e.nivel;

--    População de 0 a 17 anos em São Carlos: comparar com o SIDRA
SELECT fe.faixaEscolar, SUM(p.qtPessoas) AS pessoas
FROM populacao p
JOIN faixaEtaria fe ON fe.chaveFaixaEtaria = p.chaveFaixaEtaria
JOIN localizacao l  ON l.chaveLocalizacao = p.chaveLocalizacao
WHERE l.codMunicipio = 3548906
GROUP BY fe.faixaEscolar ORDER BY MIN(fe.idade);

-- 3) Uma escola deve ter uma única versão vigente por ano
SELECT t.ano, es.coEntidade, COUNT(DISTINCT f.chaveEscola) AS versoes
FROM atendimentoEscolar f
JOIN tempo t   ON t.chaveTempo = f.chaveTempo
JOIN escola es ON es.chaveEscola = f.chaveEscola
GROUP BY t.ano, es.coEntidade HAVING COUNT(DISTINCT f.chaveEscola) > 1;

-- 4) Taxas só podem existir nas etapas com rendimento
SELECT e.etapaDetalhada, COUNT(*) AS linhas_com_taxa
FROM atendimentoEscolar f JOIN etapa e ON e.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada NOT IN ('Anos iniciais', 'Anos finais', 'Ensino médio')
  AND COALESCE(f.taxaAprovacao, f.taxaReprovacao, f.taxaAbandono, f.taxaDistorcao) IS NOT NULL
GROUP BY e.etapaDetalhada;

-- 5) Aprovação + reprovação + abandono deve dar cerca de 100%
SELECT COUNT(*) AS linhas_fora_de_100
FROM atendimentoEscolar
WHERE taxaAprovacao IS NOT NULL AND taxaReprovacao IS NOT NULL AND taxaAbandono IS NOT NULL
  AND ABS(taxaAprovacao + taxaReprovacao + taxaAbandono - 100) > 1;

-- 6) Cobertura das taxas nas etapas com rendimento (por ano)
SELECT t.ano,
       ROUND(100.0 * COUNT(f.taxaAprovacao) / COUNT(*), 1) AS pct_linhas_com_aprovacao,
       ROUND(100.0 * COUNT(f.taxaDistorcao) / COUNT(*), 1) AS pct_linhas_com_distorcao
FROM atendimentoEscolar f
JOIN tempo t ON t.chaveTempo = f.chaveTempo
JOIN etapa e ON e.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada IN ('Anos iniciais', 'Anos finais', 'Ensino médio')
GROUP BY t.ano ORDER BY t.ano;

-- 7) Formação docente: os cinco grupos devem somar cerca de 100% em cada
--    escola, etapa e ano (linhas com algum grupo nulo ficam fora)
SELECT COUNT(*) AS combinacoes_fora_de_100
FROM (SELECT chaveTempo, chaveEscola, chaveEtapa, SUM(pcDocencias) AS soma, COUNT(*) AS grupos
      FROM formacaoDocente GROUP BY 1, 2, 3) s
WHERE grupos = 5 AND ABS(soma - 100) > 1;

-- 8) IDEB: escolas por edição e etapa em São Carlos (o relatório da 1ª entrega
--    cita 28 escolas de anos finais com indicadores do Censo de 2023)
SELECT t.ano, e.etapaDetalhada, COUNT(*) AS escolas, COUNT(d.ideb) AS com_ideb
FROM desempenhoEscolar d
JOIN tempo t ON t.chaveTempo = d.chaveTempo
JOIN etapa e ON e.chaveEtapa = d.chaveEtapa
JOIN localizacao l ON l.chaveLocalizacao = d.chaveLocalizacao
WHERE l.codMunicipio = 3548906
GROUP BY 1, 2 ORDER BY 1, 2;

-- 9) Infraestrutura: escolas com matrícula e com salas informadas, por ano
SELECT t.ano, COUNT(*) AS escolas, COUNT(f.qtSalasUtilizadas) AS com_salas
FROM infraestruturaEscola f JOIN tempo t ON t.chaveTempo = f.chaveTempo
GROUP BY 1 ORDER BY 1;
