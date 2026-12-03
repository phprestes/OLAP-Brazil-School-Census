-- =====================================================================
-- Passo C2: validação da carga
-- Uso: make validar   (src/censo_dw/c05_qualidade/validacao.py executa cada bloco)
-- Blocos [verificacao] devem voltar vazios: cada linha é um problema.
-- Blocos [relatorio] só informam (contagens, cobertura, São Carlos).
-- Chaves estrangeiras e domínios (taxas de 0 a 100, matrícula > 0) já são
-- garantidos pelas restrições de src/sql/01_criar_tabelas.sql.
-- =====================================================================

-- [verificacao] versao_unica_da_escola_por_ano
-- Em todas as tabelas de fatos, cada escola aponta para uma só versão por ano.
WITH fatos AS (
    SELECT chaveTempo, chaveEscola FROM atendimentoEscolar
    UNION SELECT chaveTempo, chaveEscola FROM desempenhoEscolar
    UNION SELECT chaveTempo, chaveEscola FROM formacaoDocente
    UNION SELECT chaveTempo, chaveEscola FROM infraestruturaEscola
)
SELECT t.ano, es.coEntidade, COUNT(DISTINCT f.chaveEscola) AS versoes
FROM fatos f
JOIN tempo t   ON t.chaveTempo = f.chaveTempo
JOIN escola es ON es.chaveEscola = f.chaveEscola
GROUP BY t.ano, es.coEntidade
HAVING COUNT(DISTINCT f.chaveEscola) > 1;

-- [verificacao] taxas_fora_das_etapas_com_rendimento
SELECT e.etapaDetalhada, COUNT(*) AS linhas_com_taxa
FROM atendimentoEscolar f JOIN etapa e ON e.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada NOT IN ('Anos iniciais', 'Anos finais', 'Ensino médio')
  AND COALESCE(f.taxaAprovacao, f.taxaReprovacao, f.taxaAbandono, f.taxaDistorcao) IS NOT NULL
GROUP BY e.etapaDetalhada;

-- [verificacao] rendimento_nao_soma_100
-- Aprovação + reprovação + abandono = 100%, com tolerância de arredondamento.
SELECT chaveTempo, chaveEscola, chaveEtapa,
       taxaAprovacao + taxaReprovacao + taxaAbandono AS soma
FROM atendimentoEscolar
WHERE taxaAprovacao IS NOT NULL AND taxaReprovacao IS NOT NULL AND taxaAbandono IS NOT NULL
  AND ABS(taxaAprovacao + taxaReprovacao + taxaAbandono - 100) > 1;

-- [verificacao] grupos_de_formacao_nao_somam_100
-- Os cinco grupos de adequação somam 100% (combinações com grupo nulo ficam fora).
SELECT chaveTempo, chaveEscola, chaveEtapa, SUM(pcDocencias) AS soma
FROM formacaoDocente
GROUP BY chaveTempo, chaveEscola, chaveEtapa
HAVING COUNT(*) = 5 AND ABS(SUM(pcDocencias) - 100) > 1;

-- [verificacao] matriculas_diferem_dos_totais_de_F1
-- Soma do DW por município, ano e nível contra QT_MAT_INF e QT_MAT_FUND de F1.
WITH dw AS (
    SELECT l.codMunicipio, t.ano, e.nivel, SUM(f.qtMatriculas) AS matriculas
    FROM atendimentoEscolar f
    JOIN tempo t       ON t.chaveTempo = f.chaveTempo
    JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
    JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
    WHERE e.nivel IN (SELECT DISTINCT nivel FROM conferencia.matriculas)
    GROUP BY 1, 2, 3
)
SELECT COALESCE(dw.codMunicipio, c.codMunicipio) AS codMunicipio,
       COALESCE(dw.ano, c.ano) AS ano, COALESCE(dw.nivel, c.nivel) AS nivel,
       dw.matriculas AS dw, c.matriculas AS fonte
FROM dw FULL JOIN conferencia.matriculas c USING (codMunicipio, ano, nivel)
WHERE COALESCE(dw.matriculas, 0) <> COALESCE(c.matriculas, 0);

-- [verificacao] populacao_difere_dos_grupos_do_SIDRA
-- Idades simples do DW somadas nos grupos 0-4, 5-9 e 10-14 publicados pelo SIDRA.
WITH dw AS (
    SELECT l.codMunicipio,
           CASE WHEN fe.idade <= 4 THEN '0-4' WHEN fe.idade <= 9 THEN '5-9' ELSE '10-14' END AS faixa,
           SUM(p.qtPessoas) AS pessoas
    FROM populacao p
    JOIN faixaEtaria fe ON fe.chaveFaixaEtaria = p.chaveFaixaEtaria
    JOIN localizacao l  ON l.chaveLocalizacao = p.chaveLocalizacao
    WHERE fe.idade <= 14
    GROUP BY 1, 2
)
SELECT COALESCE(dw.codMunicipio, c.codMunicipio) AS codMunicipio,
       COALESCE(dw.faixa, c.faixa) AS faixa, dw.pessoas AS dw, c.pessoas AS fonte
FROM dw FULL JOIN conferencia.populacao c USING (codMunicipio, faixa)
WHERE COALESCE(dw.pessoas, 0) <> COALESCE(c.pessoas, 0);

-- [relatorio] linhas_por_tabela
SELECT 'tempo' AS tabela, COUNT(*) AS linhas FROM tempo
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

-- [relatorio] cobertura_das_taxas
-- Percentual das linhas das etapas com rendimento que têm cada taxa, por ano.
SELECT t.ano,
       ROUND(100.0 * COUNT(f.taxaAprovacao) / COUNT(*), 1) AS pct_com_aprovacao,
       ROUND(100.0 * COUNT(f.taxaDistorcao) / COUNT(*), 1) AS pct_com_distorcao
FROM atendimentoEscolar f
JOIN tempo t ON t.chaveTempo = f.chaveTempo
JOIN etapa e ON e.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada IN ('Anos iniciais', 'Anos finais', 'Ensino médio')
GROUP BY t.ano ORDER BY t.ano;

-- [relatorio] cobertura_do_ideb
-- Nas edições carregadas: percentual das linhas públicas de atendimento das três
-- etapas avaliadas que têm IDEB na mesma escola, etapa e edição.
SELECT t.ano, e.etapaDetalhada,
       COUNT(*) AS linhas_publicas,
       ROUND(100.0 * COUNT(d.ideb) / COUNT(*), 1) AS pct_com_ideb
FROM atendimentoEscolar f
JOIN tempo t   ON t.chaveTempo = f.chaveTempo
JOIN etapa e   ON e.chaveEtapa = f.chaveEtapa
JOIN escola es ON es.chaveEscola = f.chaveEscola
LEFT JOIN desempenhoEscolar d
       ON d.chaveTempo = f.chaveTempo AND d.chaveEscola = f.chaveEscola AND d.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada IN ('Anos iniciais', 'Anos finais', 'Ensino médio')
  AND es.esfera = 'Pública'
  AND t.ano IN (SELECT DISTINCT t2.ano FROM desempenhoEscolar d2 JOIN tempo t2 ON t2.chaveTempo = d2.chaveTempo)
GROUP BY 1, 2 ORDER BY 1, 2;

-- [relatorio] sao_carlos_matriculas_por_nivel
-- Valor levantado na 1ª entrega: 28.258 matrículas no fundamental em 2024.
SELECT t.ano, e.nivel, SUM(f.qtMatriculas) AS matriculas
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
WHERE l.codMunicipio = 3548906
GROUP BY 1, 2 ORDER BY 1, 2;

-- [relatorio] sao_carlos_populacao_por_faixa
-- Valor levantado na 1ª entrega: 10.626 pessoas de 0 a 3 anos.
SELECT fe.faixaEscolar, SUM(p.qtPessoas) AS pessoas
FROM populacao p
JOIN faixaEtaria fe ON fe.chaveFaixaEtaria = p.chaveFaixaEtaria
JOIN localizacao l  ON l.chaveLocalizacao = p.chaveLocalizacao
WHERE l.codMunicipio = 3548906
GROUP BY 1 ORDER BY MIN(fe.idade);
