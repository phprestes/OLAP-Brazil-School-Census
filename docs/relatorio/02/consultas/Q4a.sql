-- Q4a  PIVOT, primeira visão: etapas nas linhas, redes nas colunas
--      (matrículas em São Carlos, último ano carregado).
WITH ref AS (                           -- o ano escolhido ou, sem ele, o último carregado
    SELECT COALESCE(:ano, MAX(t.ano)) AS ano
    FROM atendimentoEscolar f JOIN tempo t ON t.chaveTempo = f.chaveTempo
)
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
JOIN ref           ON ref.ano = t.ano
WHERE l.codMunicipio = :cod_municipio
GROUP BY t.ano, e.chaveEtapa, e.etapaDetalhada
ORDER BY e.chaveEtapa;
