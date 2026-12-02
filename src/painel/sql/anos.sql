SELECT DISTINCT t.ano
FROM atendimentoEscolar f JOIN tempo t ON t.chaveTempo = f.chaveTempo
ORDER BY t.ano
