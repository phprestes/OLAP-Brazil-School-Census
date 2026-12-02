-- Q5: drill-across das estrelas 1, 2 e 3 no grão escola x etapa x ano, na última edição do IDEB
-- com formação docente até o ano escolhido
WITH ref AS MATERIALIZED (  -- calcula o ano uma vez; inline, o planner o reexecuta por linha
    SELECT MAX(t.ano) AS ano
    FROM desempenhoEscolar d JOIN tempo t ON t.chaveTempo = d.chaveTempo
    WHERE d.chaveTempo IN (SELECT chaveTempo FROM formacaoDocente) AND t.ano <= %(ano)s
),
fluxo AS (
    SELECT chaveTempo, chaveEscola, chaveEtapa, chaveLocalizacao,
           taxaAbandono, taxaDistorcao, qtMatriculas
    FROM atendimentoEscolar
),
desempenho AS (
    SELECT chaveTempo, chaveEscola, chaveEtapa, ideb
    FROM desempenhoEscolar
),
formacao AS (
    SELECT f.chaveTempo, f.chaveEscola, f.chaveEtapa,
           SUM(f.pcDocencias) FILTER (WHERE g.grupo > 1) AS pcForaGrupo1
    FROM formacaoDocente f JOIN grupoAdequacao g ON g.chaveGrupoAdequacao = f.chaveGrupoAdequacao
    GROUP BY f.chaveTempo, f.chaveEscola, f.chaveEtapa
)
SELECT t.ano, es.nomeEscola, es.dependencia, d.ideb,
       fl.taxaAbandono, fl.taxaDistorcao, ROUND(fo.pcForaGrupo1, 1) AS pc_fora_grupo1,
       fl.qtMatriculas
FROM desempenho d
JOIN fluxo fl    USING (chaveTempo, chaveEscola, chaveEtapa)
JOIN formacao fo USING (chaveTempo, chaveEscola, chaveEtapa)
JOIN tempo t     ON t.chaveTempo = d.chaveTempo
JOIN etapa e     ON e.chaveEtapa = d.chaveEtapa
JOIN escola es   ON es.chaveEscola = d.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = fl.chaveLocalizacao
JOIN ref         ON ref.ano = t.ano
WHERE e.etapaDetalhada = 'Anos finais' AND l.codMunicipio = %(cod_municipio)s
  AND d.ideb IS NOT NULL AND fl.taxaAbandono IS NOT NULL AND fl.taxaDistorcao IS NOT NULL
ORDER BY d.ideb, fl.taxaAbandono DESC
