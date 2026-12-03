-- =====================================================================
-- Data warehouse do Censo Escolar: criação das tabelas
-- Estrelas: 1 atendimentoEscolar, 2 desempenhoEscolar, 3 formacaoDocente,
--           4 populacao, 5 infraestruturaEscola
-- SGBD: PostgreSQL 14 ou superior
-- Uso: make banco   (ou psql -d censo_dw -f src/sql/01_criar_tabelas.sql)
-- =====================================================================
-- As chaves artificiais vêm do passo T4 (src/censo_dw/c03_gold/dimensoes.py),
-- que precisa delas para trocar os códigos naturais nas tabelas de fatos.

DROP TABLE IF EXISTS atendimentoEscolar, desempenhoEscolar, formacaoDocente,
                     populacao, infraestruturaEscola CASCADE;
DROP TABLE IF EXISTS tempo, escola, localizacao, etapa, infraestrutura,
                     grupoAdequacao, faixaEtaria CASCADE;
DROP SCHEMA IF EXISTS conferencia CASCADE;

-- ----------------------------- dimensões ------------------------------

CREATE TABLE tempo (
    chaveTempo  INTEGER PRIMARY KEY,
    data        DATE        NOT NULL UNIQUE,
    dia         SMALLINT    NOT NULL,
    mes         SMALLINT    NOT NULL,
    trimestre   SMALLINT    NOT NULL,
    semestre    SMALLINT    NOT NULL,
    ano         SMALLINT    NOT NULL,
    fase        VARCHAR(15) NOT NULL          -- pré-pandemia, pandemia, pós-pandemia
);

CREATE TABLE escola (                         -- dimensão que muda lentamente (tipo 2)
    chaveEscola INTEGER PRIMARY KEY,
    coEntidade  INTEGER      NOT NULL,        -- código INEP (chave natural)
    nomeEscola  VARCHAR(200) NOT NULL,
    zona        VARCHAR(10),                  -- Urbana, Rural
    dependencia VARCHAR(10),                  -- Federal, Estadual, Municipal, Privada
    esfera      VARCHAR(10)                   -- Pública, Privada
);
CREATE INDEX ON escola (coEntidade);

CREATE TABLE localizacao (
    chaveLocalizacao INTEGER PRIMARY KEY,
    codMunicipio     INTEGER     NOT NULL UNIQUE,   -- código IBGE de 7 dígitos
    municipio        VARCHAR(60) NOT NULL,
    uf               CHAR(2)     NOT NULL,
    regiao           VARCHAR(15) NOT NULL,
    pais             VARCHAR(10) NOT NULL
);

CREATE TABLE etapa (
    chaveEtapa            INTEGER PRIMARY KEY,
    etapaDetalhada        VARCHAR(20) NOT NULL UNIQUE,
    nivel                 VARCHAR(20) NOT NULL,
    faixaEtariaReferencia VARCHAR(5)              -- nula na EJA
);

CREATE TABLE infraestrutura (                 -- dimensão bugiganga; NULL = não informado
    chaveInfraestrutura   INTEGER PRIMARY KEY,
    temBiblioteca         BOOLEAN,
    temLabCiencias        BOOLEAN,
    temLabInformatica     BOOLEAN,
    temQuadra             BOOLEAN,
    temInternet           BOOLEAN,
    temBandaLarga         BOOLEAN,
    temAlimentacao        BOOLEAN,
    temAguaRedePublica    BOOLEAN,
    temEnergiaRedePublica BOOLEAN,
    temEsgotoRedePublica  BOOLEAN
);

CREATE TABLE grupoAdequacao (                 -- Nota Técnica INEP nº 020/2014
    chaveGrupoAdequacao INTEGER PRIMARY KEY,
    grupo               SMALLINT     NOT NULL UNIQUE CHECK (grupo BETWEEN 1 AND 5),
    descricao           VARCHAR(120) NOT NULL
);

CREATE TABLE faixaEtaria (
    chaveFaixaEtaria INTEGER PRIMARY KEY,
    idade            SMALLINT    NOT NULL UNIQUE,
    faixaEscolar     VARCHAR(5)  NOT NULL,
    etapaReferencia  VARCHAR(20) NOT NULL
);

-- -------------------------- tabelas de fatos --------------------------

CREATE TABLE atendimentoEscolar (
    chaveTempo          INTEGER NOT NULL REFERENCES tempo,
    chaveEscola         INTEGER NOT NULL REFERENCES escola,
    chaveLocalizacao    INTEGER NOT NULL REFERENCES localizacao,
    chaveEtapa          INTEGER NOT NULL REFERENCES etapa,
    chaveInfraestrutura INTEGER NOT NULL REFERENCES infraestrutura,
    qtMatriculas        INTEGER NOT NULL CHECK (qtMatriculas > 0),   -- aditiva
    qtTurmas            INTEGER,                                     -- aditiva
    qtDocentes          INTEGER,                                     -- semiaditiva
    taxaAprovacao       NUMERIC(5,1) CHECK (taxaAprovacao  BETWEEN 0 AND 100),
    taxaReprovacao      NUMERIC(5,1) CHECK (taxaReprovacao BETWEEN 0 AND 100),
    taxaAbandono        NUMERIC(5,1) CHECK (taxaAbandono   BETWEEN 0 AND 100),
    taxaDistorcao       NUMERIC(5,1) CHECK (taxaDistorcao  BETWEEN 0 AND 100),
    PRIMARY KEY (chaveTempo, chaveEscola, chaveLocalizacao, chaveEtapa, chaveInfraestrutura)
);

CREATE TABLE desempenhoEscolar (              -- Estrela 2: uma linha por edição do IDEB
    chaveTempo          INTEGER NOT NULL REFERENCES tempo,
    chaveEscola         INTEGER NOT NULL REFERENCES escola,
    chaveLocalizacao    INTEGER NOT NULL REFERENCES localizacao,
    chaveEtapa          INTEGER NOT NULL REFERENCES etapa,
    chaveInfraestrutura INTEGER NOT NULL REFERENCES infraestrutura,
    notaMatematica      NUMERIC(6,2),                                  -- não aditivas
    notaPortugues       NUMERIC(6,2),
    notaPadronizada     NUMERIC(5,2) CHECK (notaPadronizada BETWEEN 0 AND 10),
    indicadorRendimento NUMERIC(5,3) CHECK (indicadorRendimento BETWEEN 0 AND 1),
    ideb                NUMERIC(4,1) CHECK (ideb BETWEEN 0 AND 10),
    PRIMARY KEY (chaveTempo, chaveEscola, chaveLocalizacao, chaveEtapa, chaveInfraestrutura)
);

CREATE TABLE formacaoDocente (                -- Estrela 3
    chaveTempo          INTEGER NOT NULL REFERENCES tempo,
    chaveEscola         INTEGER NOT NULL REFERENCES escola,
    chaveLocalizacao    INTEGER NOT NULL REFERENCES localizacao,
    chaveEtapa          INTEGER NOT NULL REFERENCES etapa,
    chaveGrupoAdequacao INTEGER NOT NULL REFERENCES grupoAdequacao,
    pcDocencias         NUMERIC(5,1) NOT NULL CHECK (pcDocencias BETWEEN 0 AND 100),  -- não aditiva
    PRIMARY KEY (chaveTempo, chaveEscola, chaveLocalizacao, chaveEtapa, chaveGrupoAdequacao)
);

CREATE TABLE infraestruturaEscola (           -- Estrela 5: grão escola x ano (sem etapa)
    chaveTempo          INTEGER NOT NULL REFERENCES tempo,
    chaveEscola         INTEGER NOT NULL REFERENCES escola,
    chaveLocalizacao    INTEGER NOT NULL REFERENCES localizacao,
    chaveInfraestrutura INTEGER NOT NULL REFERENCES infraestrutura,
    qtSalasUtilizadas   INTEGER CHECK (qtSalasUtilizadas >= 0),         -- semiaditivas
    qtEquipDvd          INTEGER CHECK (qtEquipDvd >= 0),
    qtEquipSom          INTEGER CHECK (qtEquipSom >= 0),
    qtEquipTv           INTEGER CHECK (qtEquipTv >= 0),
    qtEquipMultimidia   INTEGER CHECK (qtEquipMultimidia >= 0),
    PRIMARY KEY (chaveTempo, chaveEscola, chaveLocalizacao, chaveInfraestrutura)
);

CREATE TABLE populacao (
    chaveTempo       INTEGER NOT NULL REFERENCES tempo,
    chaveLocalizacao INTEGER NOT NULL REFERENCES localizacao,
    chaveFaixaEtaria INTEGER NOT NULL REFERENCES faixaEtaria,
    qtPessoas        INTEGER NOT NULL CHECK (qtPessoas >= 0),         -- semiaditiva
    PRIMARY KEY (chaveTempo, chaveLocalizacao, chaveFaixaEtaria)
);

-- ------------------- totais das fontes para o passo C2 -----------------
-- Fora do esquema estrela: só servem para conferir a carga (src/sql/04_validar.sql).

CREATE SCHEMA conferencia;

CREATE TABLE conferencia.matriculas (         -- QT_MAT_INF e QT_MAT_FUND de F1
    codMunicipio INTEGER     NOT NULL,
    ano          SMALLINT    NOT NULL,
    nivel        VARCHAR(20) NOT NULL,
    matriculas   BIGINT      NOT NULL,
    PRIMARY KEY (codMunicipio, ano, nivel)
);

CREATE TABLE conferencia.populacao (          -- grupos de idade publicados pelo SIDRA
    codMunicipio INTEGER    NOT NULL,
    faixa        VARCHAR(5) NOT NULL,         -- 0-4, 5-9, 10-14
    pessoas      BIGINT     NOT NULL,
    PRIMARY KEY (codMunicipio, faixa)
);
