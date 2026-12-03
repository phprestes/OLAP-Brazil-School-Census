-- Q8   DRILL-ACROSS pela dimensão bugiganga (Estrelas 1 e 2): IDEB e taxa
--      de abandono nos anos finais por perfil de infraestrutura (biblioteca
--      x banda larga) e rede, na UF (SP), na última edição do IDEB. Cada estrela é agregada
--      em separado por perfil e rede, com média ponderada pelas matrículas;
--      os resultados são juntados pelos atributos da dimensão compartilhada
--      infraestrutura. Território, ano e etapa são só filtros (slice/dice).
WITH ref AS MATERIALIZED (              -- última edição do IDEB; calculada uma vez
    SELECT MAX(t.ano) AS ano
    FROM desempenhoEscolar d JOIN tempo t ON t.chaveTempo = d.chaveTempo
    WHERE t.ano <= COALESCE(:ano, t.ano)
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
fluxo AS (                              -- Estrela 1
    SELECT p.perfil, es.dependencia,
           SUM(f.taxaAbandono * f.qtMatriculas) FILTER (WHERE f.taxaAbandono IS NOT NULL)
             / NULLIF(SUM(f.qtMatriculas) FILTER (WHERE f.taxaAbandono IS NOT NULL), 0) AS abandono,
           COUNT(*) AS escolas_fluxo
    FROM atendimentoEscolar f
    JOIN filtro USING (chaveTempo, chaveEtapa)
    JOIN perfil p USING (chaveInfraestrutura)
    JOIN escola es ON es.chaveEscola = f.chaveEscola
    JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
    WHERE l.uf = :'uf'
    GROUP BY 1, 2
),
desempenho AS (                         -- Estrela 2 (peso: matrículas da Estrela 1)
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
    WHERE l.uf = :'uf' AND d.ideb IS NOT NULL
    GROUP BY 1, 2
)
SELECT (SELECT ano FROM ref) AS ano, fl.dependencia, fl.perfil, de.escolas_ideb,
       ROUND(de.ideb, 2) AS ideb_medio, ROUND(fl.abandono, 2) AS abandono
FROM fluxo fl
JOIN desempenho de USING (perfil, dependencia)
ORDER BY fl.dependencia, fl.perfil;
