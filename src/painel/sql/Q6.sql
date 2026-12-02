-- Q6: drill-across das estrelas 1 e 4 (taxa de escolarização bruta); fica em 2022, ano do Censo Demográfico
WITH mat AS (
    SELECT f.chaveLocalizacao, e.chaveEtapa, e.etapaDetalhada, e.faixaEtariaReferencia AS faixa,
           SUM(f.qtMatriculas) AS matriculas
    FROM atendimentoEscolar f
    JOIN tempo t ON t.chaveTempo = f.chaveTempo
    JOIN etapa e ON e.chaveEtapa = f.chaveEtapa
    WHERE t.ano = 2022 AND e.faixaEtariaReferencia IS NOT NULL
    GROUP BY f.chaveLocalizacao, e.chaveEtapa, e.etapaDetalhada, e.faixaEtariaReferencia
),
pop AS (
    SELECT p.chaveLocalizacao, fe.faixaEscolar AS faixa,
           SUM(p.qtPessoas) AS pessoas
    FROM populacao p
    JOIN tempo t        ON t.chaveTempo = p.chaveTempo
    JOIN faixaEtaria fe ON fe.chaveFaixaEtaria = p.chaveFaixaEtaria
    WHERE t.ano = 2022
    GROUP BY p.chaveLocalizacao, fe.faixaEscolar
)
SELECT 2022 AS ano, l.municipio, l.uf, mat.etapaDetalhada, mat.faixa,
       mat.matriculas, pop.pessoas,
       ROUND(100.0 * mat.matriculas / NULLIF(pop.pessoas, 0), 1) AS taxa_escolarizacao_bruta
FROM mat
JOIN pop         ON pop.chaveLocalizacao = mat.chaveLocalizacao AND pop.faixa = mat.faixa
JOIN localizacao l ON l.chaveLocalizacao = mat.chaveLocalizacao
WHERE l.codMunicipio = %(cod_municipio)s
ORDER BY l.municipio, mat.chaveEtapa
