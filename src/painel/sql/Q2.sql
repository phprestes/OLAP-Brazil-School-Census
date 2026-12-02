-- Q2: roll-up das taxas dos anos finais (município -> UF), por rede e ano; média ponderada sem taxas nulas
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
    SELECT 'Município' AS nivel, * FROM base WHERE codMunicipio = %(cod_municipio)s
    UNION ALL SELECT 'UF', * FROM base WHERE uf = %(uf)s
)
SELECT nivel, ano, dependencia,
       ROUND(SUM(taxaAbandono * qtMatriculas) FILTER (WHERE taxaAbandono IS NOT NULL)
           / NULLIF(SUM(qtMatriculas) FILTER (WHERE taxaAbandono IS NOT NULL), 0), 2) AS abandono,
       ROUND(SUM(taxaDistorcao * qtMatriculas) FILTER (WHERE taxaDistorcao IS NOT NULL)
           / NULLIF(SUM(qtMatriculas) FILTER (WHERE taxaDistorcao IS NOT NULL), 0), 2) AS distorcao
FROM niveis
GROUP BY nivel, ano, dependencia
ORDER BY ano, dependencia, nivel
