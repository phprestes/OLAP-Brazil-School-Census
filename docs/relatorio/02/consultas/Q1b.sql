-- Q1b  DRILL-DOWN na hierarquia de etapa (nível -> etapa detalhada),
--      dentro de São Carlos (nível município de localizacao), no último ano.
WITH ref AS (                           -- o ano escolhido ou, sem ele, o último carregado
    SELECT COALESCE(:ano, MAX(t.ano)) AS ano
    FROM atendimentoEscolar f JOIN tempo t ON t.chaveTempo = f.chaveTempo
)
SELECT t.ano, e.nivel, e.etapaDetalhada,
       SUM(f.qtMatriculas) AS matriculas
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
JOIN ref           ON ref.ano = t.ano
WHERE l.codMunicipio = :cod_municipio
GROUP BY t.ano, ROLLUP (e.nivel, e.etapaDetalhada)
-- etapas na ordem escolar (chaveEtapa); subtotal ao fim de cada nível, total por último
ORDER BY GROUPING(e.nivel), MIN(MIN(e.chaveEtapa)) OVER (PARTITION BY e.nivel),
         GROUPING(e.etapaDetalhada), MIN(e.chaveEtapa);
