-- Q4a: pivot com etapas nas linhas e redes nas colunas, no ano escolhido
SELECT t.ano, e.etapaDetalhada,
       SUM(f.qtMatriculas) FILTER (WHERE es.dependencia = 'Municipal') AS municipal,
       SUM(f.qtMatriculas) FILTER (WHERE es.dependencia = 'Estadual')  AS estadual,
       SUM(f.qtMatriculas) FILTER (WHERE es.dependencia = 'Federal')   AS federal,
       SUM(f.qtMatriculas) FILTER (WHERE es.dependencia = 'Privada')   AS privada
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN escola es     ON es.chaveEscola = f.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE l.codMunicipio = %(cod_municipio)s AND t.ano = %(ano)s
GROUP BY t.ano, e.chaveEtapa, e.etapaDetalhada
ORDER BY e.chaveEtapa
