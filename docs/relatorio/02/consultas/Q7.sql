-- Q7   DRILL-ACROSS (Estrelas 1 e 5): turmas e matrículas por sala de aula
--      utilizada e matrículas por equipamento multimídia, por rede, em
--      São Carlos, no último ano carregado. As razões são calculadas depois
--      das somas, e cada razão usa só as escolas que informaram o seu
--      denominador (salas ou equipamentos), para numerador e denominador
--      virem do mesmo conjunto de escolas.
WITH ref AS (                           -- o ano escolhido ou, sem ele, o último carregado
    SELECT COALESCE(:ano, MAX(t.ano)) AS ano
    FROM atendimentoEscolar f JOIN tempo t ON t.chaveTempo = f.chaveTempo
),
informou AS (                           -- o que cada escola informou no ano
    SELECT chaveTempo, chaveEscola,
           qtSalasUtilizadas > 0          AS salas,
           qtEquipMultimidia IS NOT NULL  AS multimidia
    FROM infraestruturaEscola
),
atend AS (                              -- Estrela 1
    SELECT f.chaveTempo, f.chaveLocalizacao, es.dependencia,
           SUM(f.qtTurmas)     FILTER (WHERE inf.salas)      AS turmas,
           SUM(f.qtMatriculas) FILTER (WHERE inf.salas)      AS matriculas,
           SUM(f.qtMatriculas) FILTER (WHERE inf.multimidia) AS matriculas_multimidia
    FROM atendimentoEscolar f
    JOIN escola es    ON es.chaveEscola = f.chaveEscola
    JOIN informou inf ON inf.chaveTempo = f.chaveTempo AND inf.chaveEscola = f.chaveEscola
    GROUP BY 1, 2, 3
),
infra AS (                              -- Estrela 5
    SELECT f.chaveTempo, f.chaveLocalizacao, es.dependencia,
           SUM(f.qtSalasUtilizadas) FILTER (WHERE f.qtSalasUtilizadas > 0) AS salas,
           SUM(f.qtEquipMultimidia) AS multimidia
    FROM infraestruturaEscola f JOIN escola es ON es.chaveEscola = f.chaveEscola
    GROUP BY 1, 2, 3
)
SELECT t.ano, a.dependencia, a.turmas, a.matriculas, i.salas, i.multimidia,
       ROUND(a.turmas::numeric     / NULLIF(i.salas, 0), 2)      AS turmas_por_sala,
       ROUND(a.matriculas::numeric / NULLIF(i.salas, 0), 1)      AS matriculas_por_sala,
       ROUND(a.matriculas_multimidia::numeric / NULLIF(i.multimidia, 0), 1) AS matriculas_por_multimidia
FROM atend a
JOIN infra i       USING (chaveTempo, chaveLocalizacao, dependencia)
JOIN tempo t       ON t.chaveTempo = a.chaveTempo
JOIN localizacao l ON l.chaveLocalizacao = a.chaveLocalizacao
JOIN ref           ON ref.ano = t.ano
WHERE l.codMunicipio = :cod_municipio
ORDER BY a.dependencia;
