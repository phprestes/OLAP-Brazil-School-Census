-- Q2   ROLL-UP na hierarquia de localizacao (município -> UF): abandono e
--      distorção nos anos finais, por rede e ano. Taxas não aditivas: média
--      ponderada por qtMatriculas da mesma linha, sem as linhas com taxa nula.
WITH base AS (
    SELECT t.ano, es.dependencia, l.codMunicipio, l.uf,
           f.qtMatriculas, f.taxaAbandono, f.taxaDistorcao
    FROM atendimentoEscolar f
    JOIN tempo t       ON t.chaveTempo = f.chaveTempo
    JOIN escola es     ON es.chaveEscola = f.chaveEscola
    JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
    JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
    WHERE e.etapaDetalhada = 'Anos finais'
),
niveis AS (
    SELECT 'Município' AS nivel, * FROM base WHERE codMunicipio = :cod_municipio
    UNION ALL SELECT 'UF', * FROM base WHERE uf = :'uf'
)
SELECT nivel, ano, dependencia,
       ROUND(SUM(taxaAbandono * qtMatriculas) FILTER (WHERE taxaAbandono IS NOT NULL)
           / NULLIF(SUM(qtMatriculas) FILTER (WHERE taxaAbandono IS NOT NULL), 0), 2) AS abandono,
       ROUND(SUM(taxaDistorcao * qtMatriculas) FILTER (WHERE taxaDistorcao IS NOT NULL)
           / NULLIF(SUM(qtMatriculas) FILTER (WHERE taxaDistorcao IS NOT NULL), 0), 2) AS distorcao
FROM niveis
GROUP BY nivel, ano, dependencia
ORDER BY ano, dependencia, nivel;
