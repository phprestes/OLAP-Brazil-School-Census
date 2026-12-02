-- Q1b: drill-down em etapa (nível -> etapa detalhada) no município e ano escolhidos
SELECT t.ano, e.nivel, e.etapaDetalhada,
       SUM(f.qtMatriculas) AS matriculas
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE l.codMunicipio = %(cod_municipio)s AND t.ano = %(ano)s
GROUP BY t.ano, ROLLUP (e.nivel, e.etapaDetalhada)
ORDER BY GROUPING(e.nivel), MIN(MIN(e.chaveEtapa)) OVER (PARTITION BY e.nivel),
         GROUPING(e.etapaDetalhada), MIN(e.chaveEtapa)
