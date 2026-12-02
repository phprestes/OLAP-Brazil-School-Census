-- Q3: slice (município) and dice (anos finais e médio; redes estadual e municipal), ano a ano
SELECT t.ano, es.dependencia, e.etapaDetalhada,
       SUM(f.qtTurmas)   AS turmas,
       SUM(f.qtDocentes) AS vinculos_docentes
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN escola es     ON es.chaveEscola = f.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE l.codMunicipio = %(cod_municipio)s
  AND e.etapaDetalhada IN ('Anos finais', 'Ensino médio')
  AND es.dependencia IN ('Estadual', 'Municipal')
GROUP BY t.ano, es.dependencia, e.etapaDetalhada
ORDER BY t.ano, e.etapaDetalhada, es.dependencia
