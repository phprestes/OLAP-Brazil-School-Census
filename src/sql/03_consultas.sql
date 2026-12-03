-- =====================================================================
-- Consultas analíticas Q1 a Q8 (docs/05-consultas.md)
-- Uso: make consultas   (src/censo_dw/c04_serving/consultas.py executa cada bloco Qx e gera
--      os gráficos), ou psql -d censo_dw -f src/sql/03_consultas.sql
-- O recorte são variáveis do psql; o padrão é o do relatório: São Carlos (código IBGE 3548906),
-- SP e o último ano (ano NULL). Outro recorte: psql -v cod_municipio=3550308 -v ano=2023 ...
-- O painel (src/painel/) executa estes mesmos blocos, com as variáveis como parâmetros.
--
-- Q1a, Q1b, Q4a e Q7 mostram um retrato: o último ano carregado. As
-- matrículas e turmas são aditivas no tempo, mas a soma de anos conta
-- registros de vários Censos; as salas (Q7) são estoque. Q5 usa a última
-- edição do IDEB com formação docente; Q8, a última edição do IDEB. Q6 fica
-- em 2022, ano do Censo Demográfico. Q2, Q3 e Q4b percorrem todos os anos.
-- Cada consulta devolve a coluna ano, menos a Q4b, que tem um ano por coluna.
-- =====================================================================
\if :{?cod_municipio}
\else
  \set cod_municipio 3548906
\endif
\if :{?uf}
\else
  \set uf SP
\endif
\if :{?ano}
\else
  \set ano NULL
\endif

-- ---------------------------------------------------------------------
-- Q1a  ROLL-UP na hierarquia de localizacao (município -> UF -> total)
--      Matrículas por nível de ensino no último ano carregado.
--      ROLLUP gera os subtotais de cada nível da hierarquia. O topo é
--      "Total carregado": soma só as UFs carregadas (recorte.ufs em config/pipeline.yaml).
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- Q1b  DRILL-DOWN na hierarquia de etapa (nível -> etapa detalhada),
--      dentro de São Carlos (nível município de localizacao), no último ano.
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- Q2   ROLL-UP na hierarquia de localizacao (município -> UF): abandono e
--      distorção nos anos finais, por rede e ano. Taxas não aditivas: média
--      ponderada por qtMatriculas da mesma linha, sem as linhas com taxa nula.
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- Q3   SLICE AND DICE: turmas e vínculos docentes por rede e etapa,
--      ano a ano. Slice: município = São Carlos.
--      Dice: etapas = anos finais e médio; redes = estadual e municipal.
--      qtDocentes é somada só dentro de cada etapa (semiaditiva).
-- ---------------------------------------------------------------------
SELECT t.ano, es.dependencia, e.etapaDetalhada,
       SUM(f.qtTurmas)   AS turmas,
       SUM(f.qtDocentes) AS vinculos_docentes
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN escola es     ON es.chaveEscola = f.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE l.codMunicipio = :cod_municipio
  AND e.etapaDetalhada IN ('Anos finais', 'Ensino médio')
  AND es.dependencia IN ('Estadual', 'Municipal')
GROUP BY t.ano, es.dependencia, e.etapaDetalhada
ORDER BY t.ano, e.etapaDetalhada, es.dependencia;

-- ---------------------------------------------------------------------
-- Q4a  PIVOT, primeira visão: etapas nas linhas, redes nas colunas
--      (matrículas em São Carlos, último ano carregado).
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- Q4b  PIVOT, visão girada: redes nas linhas, anos nas colunas
--      (matrículas dos anos finais em São Carlos). Mesmos dados e
--      mesmo nível de agregação; só muda a orientação. O SQL precisa de
--      colunas fixas: vão de 2015 a 2025 (período do projeto), e as
--      colunas sem dados são retiradas no gráfico.
-- ---------------------------------------------------------------------
SELECT es.dependencia,
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2015) AS "2015",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2016) AS "2016",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2017) AS "2017",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2018) AS "2018",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2019) AS "2019",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2020) AS "2020",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2021) AS "2021",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2022) AS "2022",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2023) AS "2023",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2024) AS "2024",
       SUM(f.qtMatriculas) FILTER (WHERE t.ano = 2025) AS "2025"
FROM atendimentoEscolar f
JOIN tempo t       ON t.chaveTempo = f.chaveTempo
JOIN escola es     ON es.chaveEscola = f.chaveEscola
JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
JOIN etapa e       ON e.chaveEtapa = f.chaveEtapa
WHERE e.etapaDetalhada = 'Anos finais' AND l.codMunicipio = :cod_municipio
GROUP BY es.dependencia
ORDER BY es.dependencia;

-- ---------------------------------------------------------------------
-- Q5   DRILL-ACROSS (Estrelas 1, 2 e 3): escolas de anos finais de São
--      Carlos na última edição do IDEB, com IDEB, abandono, distorção e o percentual de
--      docências fora do grupo 1 (formação inadequada). Cada estrela é
--      agregada em separado no grão comum (escola x etapa x ano) e os
--      resultados são juntados pelas chaves das dimensões compartilhadas.
-- ---------------------------------------------------------------------
WITH ref AS MATERIALIZED (              -- última edição do IDEB com formação docente no mesmo ano; calculada uma vez
    SELECT MAX(t.ano) AS ano
    FROM desempenhoEscolar d JOIN tempo t ON t.chaveTempo = d.chaveTempo
    WHERE d.chaveTempo IN (SELECT chaveTempo FROM formacaoDocente) AND t.ano <= COALESCE(:ano, t.ano)
),
fluxo AS (                              -- Estrela 1
    SELECT chaveTempo, chaveEscola, chaveEtapa, chaveLocalizacao,
           taxaAbandono, taxaDistorcao, qtMatriculas
    FROM atendimentoEscolar
),
desempenho AS (                         -- Estrela 2
    SELECT chaveTempo, chaveEscola, chaveEtapa, ideb
    FROM desempenhoEscolar
),
formacao AS (                           -- Estrela 3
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
WHERE e.etapaDetalhada = 'Anos finais' AND l.codMunicipio = :cod_municipio
  AND d.ideb IS NOT NULL AND fl.taxaAbandono IS NOT NULL AND fl.taxaDistorcao IS NOT NULL
ORDER BY d.ideb, fl.taxaAbandono DESC;      -- escolas prioritárias primeiro

-- ---------------------------------------------------------------------
-- Q6   DRILL-ACROSS: taxa de escolarização bruta por etapa e município
--      em 2022. Cada estrela é agregada em separado ao nível comum
--      (município x faixa de idade da etapa x ano) e os resultados são
--      juntados pela dimensão compartilhada localizacao.
-- ---------------------------------------------------------------------
WITH mat AS (                           -- Estrela 1
    SELECT f.chaveLocalizacao, e.chaveEtapa, e.etapaDetalhada, e.faixaEtariaReferencia AS faixa,
           SUM(f.qtMatriculas) AS matriculas
    FROM atendimentoEscolar f
    JOIN tempo t ON t.chaveTempo = f.chaveTempo
    JOIN etapa e ON e.chaveEtapa = f.chaveEtapa
    WHERE t.ano = 2022 AND e.faixaEtariaReferencia IS NOT NULL
    GROUP BY f.chaveLocalizacao, e.chaveEtapa, e.etapaDetalhada, e.faixaEtariaReferencia
),
pop AS (                                -- Estrela 4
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
WHERE l.codMunicipio = :cod_municipio   -- retire este filtro para ver todos os municípios
ORDER BY l.municipio, mat.chaveEtapa;

-- ---------------------------------------------------------------------
-- Q7   DRILL-ACROSS (Estrelas 1 e 5): turmas e matrículas por sala de aula
--      utilizada e matrículas por equipamento multimídia, por rede, em
--      São Carlos, no último ano carregado. As razões são calculadas depois
--      das somas, e cada razão usa só as escolas que informaram o seu
--      denominador (salas ou equipamentos), para numerador e denominador
--      virem do mesmo conjunto de escolas.
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- Q8   DRILL-ACROSS pela dimensão bugiganga (Estrelas 1 e 2): IDEB e taxa
--      de abandono nos anos finais por perfil de infraestrutura (biblioteca
--      x banda larga) e rede, na UF (SP), na última edição do IDEB. Cada estrela é agregada
--      em separado por perfil e rede, com média ponderada pelas matrículas;
--      os resultados são juntados pelos atributos da dimensão compartilhada
--      infraestrutura. Território, ano e etapa são só filtros (slice/dice).
-- ---------------------------------------------------------------------
WITH ref AS MATERIALIZED (              -- última edição do IDEB; calculada uma vez
    SELECT MAX(t.ano) AS ano
    FROM desempenhoEscolar d JOIN tempo t ON t.chaveTempo = d.chaveTempo
    WHERE t.ano <= COALESCE(:ano, t.ano)
),
perfil AS (
    SELECT chaveInfraestrutura,
           CASE temBiblioteca WHEN TRUE THEN 'com biblioteca' WHEN FALSE THEN 'sem biblioteca'
                ELSE 'biblioteca não informada' END || ' / ' ||
           CASE temBandaLarga WHEN TRUE THEN 'com banda larga' WHEN FALSE THEN 'sem banda larga'
                ELSE 'banda larga não informada' END AS perfil
    FROM infraestrutura
),
filtro AS (
    SELECT t.chaveTempo, e.chaveEtapa
    FROM tempo t CROSS JOIN etapa e
    WHERE t.ano = (SELECT ano FROM ref) AND e.etapaDetalhada = 'Anos finais'
),
fluxo AS (                              -- Estrela 1
    SELECT p.perfil, es.dependencia,
           SUM(f.taxaAbandono * f.qtMatriculas) FILTER (WHERE f.taxaAbandono IS NOT NULL)
             / NULLIF(SUM(f.qtMatriculas) FILTER (WHERE f.taxaAbandono IS NOT NULL), 0) AS abandono,
           COUNT(*) AS escolas_fluxo
    FROM atendimentoEscolar f
    JOIN filtro USING (chaveTempo, chaveEtapa)
    JOIN perfil p USING (chaveInfraestrutura)
    JOIN escola es ON es.chaveEscola = f.chaveEscola
    JOIN localizacao l ON l.chaveLocalizacao = f.chaveLocalizacao
    WHERE l.uf = :'uf'
    GROUP BY 1, 2
),
desempenho AS (                         -- Estrela 2 (peso: matrículas da Estrela 1)
    SELECT p.perfil, es.dependencia,
           SUM(d.ideb * a.qtMatriculas) / NULLIF(SUM(a.qtMatriculas), 0) AS ideb,
           COUNT(*) AS escolas_ideb
    FROM desempenhoEscolar d
    JOIN filtro USING (chaveTempo, chaveEtapa)
    JOIN perfil p USING (chaveInfraestrutura)
    JOIN escola es ON es.chaveEscola = d.chaveEscola
    JOIN localizacao l ON l.chaveLocalizacao = d.chaveLocalizacao
    JOIN atendimentoEscolar a ON a.chaveTempo = d.chaveTempo AND a.chaveEscola = d.chaveEscola
                              AND a.chaveEtapa = d.chaveEtapa
    WHERE l.uf = :'uf' AND d.ideb IS NOT NULL
    GROUP BY 1, 2
)
SELECT (SELECT ano FROM ref) AS ano, fl.dependencia, fl.perfil, de.escolas_ideb,
       ROUND(de.ideb, 2) AS ideb_medio, ROUND(fl.abandono, 2) AS abandono
FROM fluxo fl
JOIN desempenho de USING (perfil, dependencia)
ORDER BY fl.dependencia, fl.perfil;
