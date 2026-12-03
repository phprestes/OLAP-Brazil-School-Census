-- Q4b  PIVOT, visão girada: redes nas linhas, anos nas colunas
--      (matrículas dos anos finais em São Carlos). Mesmos dados e
--      mesmo nível de agregação; só muda a orientação. O SQL precisa de
--      colunas fixas: vão de 2015 a 2025 (período do projeto), e as
--      colunas sem dados são retiradas no gráfico.
SELECT es.dependencia,
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2015) AS "2015",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2016) AS "2016",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2017) AS "2017",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2018) AS "2018",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2019) AS "2019",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2020) AS "2020",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2021) AS "2021",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2022) AS "2022",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2023) AS "2023",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2024) AS "2024",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2025) AS "2025"
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN escola es     ON es.chaveEscola = f.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada = 'Anos finais' AND l.codMunicipio = :cod_municipio
GROUP BY es.dependencia
ORDER BY es.dependencia;
