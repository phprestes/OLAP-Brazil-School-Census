-- Q1a  ROLL-UP na hierarquia de localizacao (município -> UF -> total)
--      Matrículas por nível de ensino no último ano carregado.
--      ROLLUP gera os subtotais de cada nível da hierarquia. O topo é
--      "Total carregado": soma só as UFs carregadas (recorte.ufs em config/pipeline.yaml).
WITH ref AS (                           -- o ano escolhido ou, sem ele, o último carregado
    SELECT COALESCE(:ano, MAX(t.ano)) AS ano
    FROM atendimentoEscolar f JOIN tempo t ON t.chaveTempo = f.chaveTempo
)
SELECT t.ano, e.nivel,
       CASE WHEN GROUPING(l.uf) = 1        THEN 'Total carregado'
            WHEN GROUPING(l.municipio) = 1 THEN l.uf
            ELSE l.municipio END            AS territorio,
       SUM(f.qtMatriculas)                  AS matriculas
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
JOIN ref           ON ref.ano = t.ano
GROUP BY t.ano, e.nivel, ROLLUP (l.uf, (l.codMunicipio, l.municipio))
-- mostra o total carregado, a UF e o município
HAVING GROUPING(l.uf) = 1
    OR (l.uf = :'uf' AND (GROUPING(l.municipio) = 1 OR l.codMunicipio = :cod_municipio))
ORDER BY e.nivel, GROUPING(l.uf) DESC, GROUPING(l.municipio) DESC;
