-- Q4b: matrículas dos anos finais por rede e ano, em formato longo; o pivot (redes x anos) é feito no app
SELECT t.ano, es.dependencia, SUM(f.qtMatriculas) AS matriculas
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN escola es     ON es.chaveEscola = f.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada = 'Anos finais' AND l.codMunicipio = %(cod_municipio)s
GROUP BY t.ano, es.dependencia
ORDER BY es.dependencia, t.ano
