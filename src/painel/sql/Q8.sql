-- Q8: drill-across pela dimensão bugiganga (estrelas 1 e 2), por perfil e rede, na UF, na última
-- edição do IDEB até o ano escolhido; médias ponderadas pelas matrículas
WITH ref AS MATERIALIZED (  -- calcula o ano uma vez; inline, o planner o reexecuta por linha
    SELECT MAX(t.ano) AS ano
    FROM desempenhoEscolar d JOIN tempo t ON t.chaveTempo = d.chaveTempo
    WHERE t.ano <= %(ano)s
),
perfil AS (
    SELECT chaveInfraestrutura,
           CASE temBiblioteca WHEN TRUE THEN 'com biblioteca' WHEN FALSE THEN 'sem biblioteca'
                ELSE 'biblioteca não informada' END || ' / ' ||
           CASE temBandaLarga WHEN TRUE THEN 'com banda larga' WHEN FALSE THEN 'sem banda larga'
                ELSE 'banda larga não informada' END AS perfil
    FROM infraestrutura
),
filtro AS (
    SELECT t.chaveTempo, e.chaveEtapa
    FROM tempo t CROSS JOIN etapa e
    WHERE t.ano = (SELECT ano FROM ref) AND e.etapaDetalhada = 'Anos finais'
),
fluxo AS (
    SELECT p.perfil, es.dependencia,
           SUM(f.taxaAbandono * f.qtMatriculas) FILTER (WHERE f.taxaAbandono IS NOT NULL)
             / NULLIF(SUM(f.qtMatriculas) FILTER (WHERE f.taxaAbandono IS NOT NULL), 0) AS abandono,
           COUNT(*) AS escolas_fluxo
    FROM atendimentoEscolar f
    JOIN filtro USING (chaveTempo, chaveEtapa)
    JOIN perfil p USING (chaveInfraestrutura)
    JOIN escola es ON es.chaveEscola = f.chaveEscola
    JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
    WHERE l.uf = %(uf)s
    GROUP BY 1, 2
),
desempenho AS (
    SELECT p.perfil, es.dependencia,
           SUM(d.ideb * a.qtMatriculas) / NULLIF(SUM(a.qtMatriculas), 0) AS ideb,
           COUNT(*) AS escolas_ideb
    FROM desempenhoEscolar d
    JOIN filtro USING (chaveTempo, chaveEtapa)
    JOIN perfil p USING (chaveInfraestrutura)
    JOIN escola es ON es.chaveEscola = d.chaveEscola
    JOIN localizacao l ON l.chaveLocalizacao = d.chaveLocalizacao
    JOIN atendimentoEscolar a ON a.chaveTempo = d.chaveTempo AND a.chaveEscola = d.chaveEscola
                              AND a.chaveEtapa = d.chaveEtapa
    WHERE l.uf = %(uf)s AND d.ideb IS NOT NULL
    GROUP BY 1, 2
)
SELECT (SELECT ano FROM ref) AS ano, fl.dependencia, fl.perfil, de.escolas_ideb,
       ROUND(de.ideb, 2) AS ideb_medio, ROUND(fl.abandono, 2) AS abandono
FROM fluxo fl
JOIN desempenho de USING (perfil, dependencia)
ORDER BY fl.dependencia, fl.perfil
