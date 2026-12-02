-- Q1a: roll-up em localizacao (município -> UF -> total carregado), por nível, no ano escolhido
SELECT t.ano, e.nivel,
       CASE WHEN GROUPING(l.uf) = 1        THEN 'Total carregado'
            WHEN GROUPING(l.municipio) = 1 THEN l.uf
            ELSE l.municipio END            AS territorio,
       SUM(f.qtMatriculas)                  AS matriculas
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE t.ano = %(ano)s
GROUP BY t.ano, e.nivel, ROLLUP (l.uf, (l.codMunicipio, l.municipio))
HAVING GROUPING(l.uf) = 1
    OR (l.uf = %(uf)s AND (GROUPING(l.municipio) = 1 OR l.codMunicipio = %(cod_municipio)s))
ORDER BY e.nivel, GROUPING(l.uf) DESC, GROUPING(l.municipio) DESC
