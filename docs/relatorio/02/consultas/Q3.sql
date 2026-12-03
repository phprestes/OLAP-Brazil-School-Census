-- Q3   SLICE AND DICE: turmas e vínculos docentes por rede e etapa,
--      ano a ano. Slice: município = São Carlos.
--      Dice: etapas = anos finais e médio; redes = estadual e municipal.
--      qtDocentes é somada só dentro de cada etapa (semiaditiva).
SELECT t.ano, es.dependencia, e.etapaDetalhada,
       SUM(f.qtTurmas)   AS turmas,
       SUM(f.qtDocentes) AS vinculos_docentes
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN escola es     ON es.chaveEscola = f.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE l.codMunicipio = :cod_municipio
  AND e.etapaDetalhada IN ('Anos finais', 'Ensino médio')
  AND es.dependencia IN ('Estadual', 'Municipal')
GROUP BY t.ano, es.dependencia, e.etapaDetalhada
ORDER BY t.ano, e.etapaDetalhada, es.dependencia;
