"""Passos T1 a T5 em Apache Spark (PySpark): limpeza, integração,
despivotagem, dimensões e fatos (o "T" do ELT).

Lê a área de staging (dados/staging, em Parquet, gravada por ingerir.py) e grava
um CSV por tabela em dados/tratados, já com as chaves artificiais, pronto para
sql/02_carregar.sql. Como o Parquet é colunar, cada leitura traz só as colunas
usadas.

Requisitos: Java 17 ou 21 e `pip install pyspark`.
Uso:  python etl/transformar.py
Memória do driver (padrão 4g):  SPARK_DRIVER_MEMORY=8g python etl/transformar.py
"""
import re
import shutil
from datetime import date, timedelta
from functools import reduce

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

import config as C
from sessao import STAGING, iniciar_spark

spark: SparkSession = None   # criada no bloco principal


# ============================================================ utilidades
def col(nome: str):
    """Coluna por nome, protegendo nomes com ponto ou espaço."""
    return F.col(f"`{nome}`")


def salvar(df: DataFrame, nome: str, colunas: list):
    """Grava um único CSV (dados/tratados/<nome>.csv) no formato que o \\copy espera:
    cabeçalho, NULL como campo vazio e aspas escapadas por duplicação."""
    C.TRATADOS.mkdir(parents=True, exist_ok=True)
    destino = C.TRATADOS / f"{nome}.csv"
    tmp = C.TRATADOS / f"_{nome}_spark"
    (df.select(*colunas).coalesce(1).write.mode("overwrite")
       .option("header", True).option("escape", '"').option("dateFormat", "yyyy-MM-dd")
       .csv(str(tmp)))
    partes = sorted(tmp.glob("part-*.csv"))
    if partes and partes[0].stat().st_size > 0:
        shutil.move(str(partes[0]), destino)
    else:                                # DataFrame vazio: só o cabeçalho
        destino.write_text(",".join(colunas) + "\n", encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    with open(destino, encoding="utf-8") as f:
        n = sum(1 for _ in f) - 1
    print(f"  {nome}: {n:,} linhas")


def salvar_vazio(nome: str, colunas: list):
    C.TRATADOS.mkdir(parents=True, exist_ok=True)
    (C.TRATADOS / f"{nome}.csv").write_text(",".join(colunas) + "\n", encoding="utf-8")
    print(f"  {nome}: 0 linhas")


def numero(c):
    """T1: converte '--', '***', 'ND', '-', vírgula decimal e o código 88888 em número/nulo."""
    s = F.trim(c.cast("string"))
    s = F.when(s.isin("--", "***", "ND", "-", "", "nan", "None"), None) \
         .otherwise(F.regexp_replace(s, ",", "."))
    v = s.cast("double")
    return F.when(v == 88888, None).otherwise(v)


def mapear(c, mapa: dict):
    """Troca códigos por rótulos (ex.: 1 -> 'Urbana'); código desconhecido vira NULL."""
    expr = F.lit(None).cast("string")
    for k, v in mapa.items():
        expr = F.when(c == k, F.lit(v)).otherwise(expr)
    return expr


def normalizar_nome(c):
    return F.upper(F.trim(F.regexp_replace(F.coalesce(c.cast("string"), F.lit("")), r"\s+", " ")))


def chave_artificial(df: DataFrame, nome: str, ordem: list) -> DataFrame:
    """Numera as linhas 1, 2, 3... numa ordem fixa, para as chaves serem reprodutíveis."""
    return df.withColumn(nome, F.row_number().over(Window.orderBy(*ordem)))


def despivotar(df: DataFrame, ids: list, itens: list) -> DataFrame:
    """Colunas -> linhas: cada item é um dict {nome_campo: expressão}; gera uma linha
    por item e por linha de df (equivale ao melt do pandas)."""
    structs = [F.struct(*[e.alias(k) for k, e in it.items()]) for it in itens]
    return df.select(*ids, F.explode(F.array(*structs)).alias("_i")).select(*ids, "_i.*")


# ============================================================ leitura de F1
def juntar_tabelas_f1(pasta, medidas: list) -> DataFrame:
    """T2, conflito estrutural: a partir de 2025 o Censo publica uma tabela por
    assunto em vez da tabela única de escolas. A tabela de escolas (cadastro e
    infraestrutura) é ligada às de matrículas, turmas e docentes pelo código da
    escola, o que reconstrói o layout dos anos anteriores."""
    escola = spark.read.parquet(str(pasta / "escola"))
    for tabela in ("matricula", "turma", "docente"):
        if not (pasta / tabela).exists():
            print(f"  aviso: tabela {tabela} de {pasta.name} não está na staging")
            continue
        t = spark.read.parquet(str(pasta / tabela))
        cols = [c for c in medidas if c in t.columns and c not in escola.columns]
        escola = escola.join(t.select("CO_ENTIDADE", *cols), "CO_ENTIDADE", "left")
    return escola


def ler_f1() -> DataFrame:
    """Lê o CSV de escolas de cada ano só com as colunas usadas."""
    sufixos = list(C.ETAPAS_F1)
    medidas = [f"QT_{m}_{s}" for m in ("MAT", "TUR", "DOC") for s in sufixos]
    usar = C.COLUNAS_ESCOLA_F1 + list(C.INDICADORES_INFRA) + list(C.MEDIDAS_INFRA_F1) + medidas
    partes = []
    for ano in C.ANOS:
        pasta = STAGING / "F1" / f"ano={ano}"
        tabelas = STAGING / "F1_tabelas" / f"ano={ano}"
        if pasta.exists():
            df = spark.read.parquet(str(pasta))                    # tudo como texto
        elif tabelas.exists():
            df = juntar_tabelas_f1(tabelas, medidas)
        else:
            print(f"  aviso: F1 de {ano} não está na staging (rode etl/ingerir.py f1), ano ignorado")
            continue
        faltam = [c for c in usar if c not in df.columns]
        if faltam:
            print(f"  aviso {ano}: colunas ausentes (ficarão nulas): {faltam}")
        df = df.select(*[col(c) if c in df.columns else F.lit(None).cast("string").alias(c)
                         for c in usar])
        partes.append(df)
    if not partes:
        raise SystemExit("Nenhum ano de F1 na staging; rode etl/ingerir.py f1.")
    f1 = reduce(DataFrame.unionByName, partes)
    f1 = (f1.withColumn("ano", numero(col("NU_ANO_CENSO")).cast("int"))
            .withColumn("coEntidade", numero(col("CO_ENTIDADE")).cast("int"))
            .withColumn("codMunicipio", numero(col("CO_MUNICIPIO")).cast("int"))
            .drop("NU_ANO_CENSO", "CO_ENTIDADE", "CO_MUNICIPIO"))
    if C.UFS:
        f1 = f1.filter(F.floor(col("codMunicipio") / 100000).cast("int").isin(C.UFS))
    if C.MUNICIPIOS:
        f1 = f1.filter(col("codMunicipio").isin(C.MUNICIPIOS))
    return f1.persist()            # usado por várias dimensões e fatos


# ============================================================ dimensões
def dim_tempo():
    """Calendário diário: não depende das fontes. Devolve (ano -> chave da data de
    referência do Censo, como DataFrame) e a chave da data do Censo Demográfico."""
    inicio = date(min(C.ANOS + [C.DATA_CENSO_DEMOGRAFICO.year]), 1, 1)
    fim = date(max(C.ANOS), 12, 31)
    linhas, d, k = [], inicio, 1
    while d <= fim:
        linhas.append((k, d, d.day, d.month, (d.month - 1) // 3 + 1, (d.month - 1) // 6 + 1,
                       d.year, C.fase(d.year)))
        d += timedelta(days=1)
        k += 1
    t = spark.createDataFrame(linhas, "chaveTempo int, data date, dia int, mes int, "
                                      "trimestre int, semestre int, ano int, fase string")
    salvar(t, "tempo", t.columns)
    por_data = {l[1]: l[0] for l in linhas}
    tempo_ano = spark.createDataFrame([(a, por_data[C.data_referencia_censo(a)]) for a in C.ANOS],
                                      "ano int, chaveTempo int")
    return tempo_ano, por_data[C.DATA_CENSO_DEMOGRAFICO]


def dim_etapa() -> DataFrame:
    e = spark.createDataFrame([(i + 1, *et) for i, et in enumerate(C.ETAPAS)],
                              "chaveEtapa int, etapaDetalhada string, nivel string, "
                              "faixaEtariaReferencia string")
    salvar(e, "etapa", e.columns)
    return e.select(F.col("etapaDetalhada").alias("etapa"), "chaveEtapa")


def dim_faixa_etaria() -> DataFrame:
    etapa_da_faixa = {f: et for et, _, f in C.ETAPAS if f}
    linhas = [(i + 1, i, C.faixa_escolar(i), etapa_da_faixa.get(C.faixa_escolar(i)))
              for i in range(0, 18)]
    f = spark.createDataFrame(linhas, "chaveFaixaEtaria int, idade int, faixaEscolar string, "
                                      "etapaReferencia string")
    salvar(f, "faixaEtaria", f.columns)
    return f.select("idade", "chaveFaixaEtaria")


def dim_grupo_adequacao() -> DataFrame:
    g = spark.createDataFrame([(i + 1, *gr) for i, gr in enumerate(C.GRUPOS_ADEQUACAO)],
                              "chaveGrupoAdequacao int, grupo int, descricao string")
    salvar(g, "grupoAdequacao", g.columns)
    return g.select("grupo", "chaveGrupoAdequacao")


def dim_localizacao() -> DataFrame:
    """Municípios da API de Localidades. Alguns não têm microrregião; para eles,
    a UF e a região vêm da região imediata."""
    m = spark.read.parquet(str(STAGING / "F4" / "municipios"))
    uf = lambda campo: F.coalesce(F.col(f"microrregiao.mesorregiao.UF.{campo}"),
                                  F.col(f"`regiao-imediata`.`regiao-intermediaria`.UF.{campo}"))
    l = m.select(F.col("id").cast("int").alias("codMunicipio"),
                 F.col("nome").alias("municipio"),
                 uf("sigla").alias("uf"),
                 uf("regiao.nome").alias("regiao"),
                 F.lit("Brasil").alias("pais"))
    l = chave_artificial(l, "chaveLocalizacao", ["codMunicipio"]).persist()
    salvar(l, "localizacao", ["chaveLocalizacao", "codMunicipio", "municipio", "uf", "regiao", "pais"])
    return l.select("codMunicipio", "chaveLocalizacao")


def dim_infraestrutura(f1: DataFrame) -> DataFrame:
    """Bugiganga: uma linha por combinação distinta dos indicadores.
    Devolve, para cada (escola, ano), a chave da combinação daquele ano."""
    cols = list(C.INDICADORES_INFRA)
    # 1 -> S, 0 -> N, outro/nulo -> ? (não informado, vira NULL na dimensão)
    ind = f1.select("coEntidade", "ano",
                    *[F.when(numero(col(c)) == 1, "S").when(numero(col(c)) == 0, "N")
                       .otherwise("?").alias(c) for c in cols])
    ind = ind.withColumn("combo", F.concat(*[col(c) for c in cols]))
    combos = chave_artificial(ind.select("combo", *cols).distinct(), "chaveInfraestrutura", ["combo"])
    combos = combos.persist()
    saida = combos.select("chaveInfraestrutura",
                          *[F.when(col(c) == "S", "true").when(col(c) == "N", "false")
                             .alias(novo) for c, novo in C.INDICADORES_INFRA.items()])
    salvar(saida, "infraestrutura", saida.columns)
    return (ind.join(combos.select("combo", "chaveInfraestrutura"), "combo")
               .select("coEntidade", "ano", "chaveInfraestrutura").persist())


def dim_escola(f1: DataFrame) -> DataFrame:
    """Dimensão que muda lentamente (tipo 2): nova versão quando nome, zona ou
    dependência mudam. Devolve a versão vigente em cada (escola, ano)."""
    attrs = ["nomeEscola", "zona", "dependencia", "esfera"]
    e = (f1.select("coEntidade", "ano",
                   normalizar_nome(col("NO_ENTIDADE")).alias("nomeEscola"),
                   mapear(numero(col("TP_LOCALIZACAO")), C.ZONA).alias("zona"),
                   mapear(numero(col("TP_DEPENDENCIA")), C.DEPENDENCIA).alias("dependencia"))
           .withColumn("esfera", F.when(F.col("dependencia").isNull(), None)
                                  .when(F.col("dependencia") == "Privada", "Privada")
                                  .otherwise("Pública")))
    assinatura = F.concat_ws("|", *[F.coalesce(F.col(a), F.lit("")) for a in attrs])
    w = Window.partitionBy("coEntidade").orderBy("ano")
    e = e.withColumn("_assin", assinatura)
    anterior = F.lag("_assin").over(w)
    e = e.withColumn("_mudou", (anterior.isNull() | (anterior != F.col("_assin"))).cast("int"))
    # número da versão dentro de cada escola (1, 2, ...): soma acumulada das mudanças
    e = e.withColumn("_versao", F.sum("_mudou").over(w.rowsBetween(Window.unboundedPreceding, 0)))
    versoes = chave_artificial(e.filter(F.col("_mudou") == 1), "chaveEscola", ["coEntidade", "ano"])
    versoes = versoes.persist()
    salvar(versoes, "escola", ["chaveEscola", "coEntidade"] + attrs)
    return (e.join(versoes.select("coEntidade", "_versao", "chaveEscola"), ["coEntidade", "_versao"])
             .select("coEntidade", "ano", "chaveEscola").persist())


# ============================================================ leitura de planilhas (staging)
def ler_planilha(pasta, nome, colunas_codigo):
    """Lê da staging uma planilha do INEP gravada por ingerir.py. Renomeia o código
    da escola para coEntidade e descarta as linhas sem código numérico (notas de
    rodapé). Devolve None, com aviso, se a planilha não estiver na staging."""
    destino = STAGING / pasta / nome
    if not destino.exists():
        print(f"  aviso: {pasta}/{nome} não está na staging (rode etl/ingerir.py {pasta.lower()})")
        return None
    s = spark.read.parquet(str(destino))
    col_cod = next((c for c in colunas_codigo if c in s.columns), None)
    if col_cod is None:
        raise ValueError(f"{pasta}/{nome}: coluna {colunas_codigo} não encontrada")
    s = s.withColumnRenamed(col_cod, "coEntidade")
    s = s.withColumn("coEntidade", numero(F.col("coEntidade")).cast("int"))
    return s.filter(F.col("coEntidade").isNotNull())


# ============================================================ fatos
def despivotar_f1(f1: DataFrame) -> DataFrame:
    """T3: uma coluna por etapa -> uma linha por (escola, etapa, ano)."""
    itens = [{"etapa": F.lit(etapa),
              "qtMatriculas": numero(col(f"QT_MAT_{s}")),
              "qtTurmas": numero(col(f"QT_TUR_{s}")),
              "qtDocentes": numero(col(f"QT_DOC_{s}"))} for s, etapa in C.ETAPAS_F1.items()]
    d = despivotar(f1, ["coEntidade", "ano", "codMunicipio"], itens)
    return d.filter(F.col("qtMatriculas") > 0)     # matrícula zero ou nula não gera linha


TAXAS = ["taxaAprovacao", "taxaReprovacao", "taxaAbandono", "taxaDistorcao"]


def ler_f2() -> DataFrame:
    """Rendimento e distorção de todos os anos em formato longo
    (escola, etapa, ano, medida, valor) e depois uma coluna por taxa.
    A união seguida do pivot equivale à junção externa das duas planilhas."""
    longos = []
    for ano in C.ANOS:
        for padrao, mapa in [(C.ARQ_RENDIMENTO, C.COLUNAS_RENDIMENTO),
                             (C.ARQ_DISTORCAO, C.COLUNAS_DISTORCAO)]:
            nome = padrao.format(ano=ano)
            df = ler_planilha("F2", nome, C.COLUNAS_CODIGO_ESCOLA_F2)
            if df is None:
                continue
            presentes = {c: v for c, v in mapa.items() if c in df.columns}
            if not presentes:
                raise ValueError(f"{nome}: nenhuma coluna conhecida; atualize config.py")
            itens = [{"medida": F.lit(med), "etapa": F.lit(et), "valor": numero(col(c))}
                     for c, (med, et) in presentes.items()]
            longos.append(despivotar(df, ["coEntidade"], itens).withColumn("ano", F.lit(ano)))
    if not longos:
        return spark.createDataFrame([], "coEntidade int, etapa string, ano int, "
                                         + ", ".join(f"{t} double" for t in TAXAS))
    longo = reduce(DataFrame.unionByName, longos)
    return (longo.groupBy("coEntidade", "etapa", "ano")        # ano letivo t -> Censo t
                 .pivot("medida", TAXAS).agg(F.first("valor", ignorenulls=True)))


def fato_atendimento(f1, tempo_ano, etapa, loc, chaves_escola, chaves_infra):
    d = (despivotar_f1(f1)
         .join(ler_f2(), ["coEntidade", "etapa", "ano"], "left")
         .join(chaves_escola, ["coEntidade", "ano"])
         .join(chaves_infra, ["coEntidade", "ano"])
         .join(tempo_ano, "ano")
         .join(etapa, "etapa")
         .join(loc, "codMunicipio", "left")).persist()
    sem_mun = d.filter(F.col("chaveLocalizacao").isNull()).count()
    if sem_mun:
        print(f"  aviso: {sem_mun} linhas com município fora da lista do IBGE, descartadas")
    d = d.filter(F.col("chaveLocalizacao").isNotNull())
    for c in ["qtMatriculas", "qtTurmas", "qtDocentes"]:
        d = d.withColumn(c, F.col(c).cast("int"))
    salvar(d, "atendimentoEscolar",
           ["chaveTempo", "chaveEscola", "chaveLocalizacao", "chaveEtapa", "chaveInfraestrutura",
            "qtMatriculas", "qtTurmas", "qtDocentes"] + TAXAS)
    d.unpersist()


def chaves_escola_ano(f1, loc, chaves_escola, chaves_infra) -> DataFrame:
    """Para cada (escola, ano) do Censo: versão da escola, município e combinação
    de infraestrutura daquele ano. Usada pelos fatos que vêm de outras fontes."""
    return (f1.select("coEntidade", "ano", "codMunicipio").dropDuplicates(["coEntidade", "ano"])
              .join(chaves_escola, ["coEntidade", "ano"])
              .join(chaves_infra, ["coEntidade", "ano"])
              .join(loc, "codMunicipio")
              .persist())


def ligar_ao_censo(df: DataFrame, base: DataFrame, tempo_ano: DataFrame, fonte: str) -> DataFrame:
    """Liga um fato de F2/F3 às chaves do Censo do mesmo ano; avisa quantas
    linhas ficaram sem escola correspondente (fora do filtro de UF ou extintas)."""
    df = df.persist()
    total = df.count()
    # 1) escolas que não aparecem no Censo carregado em nenhum ano: em geral são de
    #    outras UFs ou municípios (filtros UFS e MUNICIPIOS em config.py); são ignoradas sem alarme
    conhecidas = df.join(base.select("coEntidade").distinct(), "coEntidade", "left_semi").persist()
    n_conhecidas = conhecidas.count()
    if total > n_conhecidas:
        print(f"  {fonte}: {total - n_conhecidas:,} linhas de escolas fora do Censo carregado "
              f"(fora do filtro de UF/município) ignoradas")
    # 2) escolas conhecidas, mas sem registro no Censo daquele ano: estas merecem atenção
    d = conhecidas.join(base, ["coEntidade", "ano"]).persist()
    n = d.count()
    if n_conhecidas and n < n_conhecidas:
        print(f"  aviso {fonte}: {n_conhecidas - n:,} de {n_conhecidas:,} linhas de escolas sem "
              f"registro no Censo do mesmo ano, descartadas")
    return d.join(tempo_ano, "ano")


def fato_infraestrutura_escola(f1, base, tempo_ano):
    """Estrela 5: uma linha por escola e ano, só para escolas com matrícula no ano."""
    d = (f1.select("coEntidade", "ano",
                   *[numero(col(c)).cast("int").alias(novo) for c, novo in C.MEDIDAS_INFRA_F1.items()])
           .dropDuplicates(["coEntidade", "ano"]))
    com_matricula = despivotar_f1(f1).select("coEntidade", "ano").distinct()
    d = d.join(com_matricula, ["coEntidade", "ano"], "left_semi")
    d = ligar_ao_censo(d, base, tempo_ano, "infraestruturaEscola")
    salvar(d, "infraestruturaEscola",
           ["chaveTempo", "chaveEscola", "chaveLocalizacao", "chaveInfraestrutura"]
           + list(C.MEDIDAS_INFRA_F1.values()))


AFD_RE = re.compile(r"^(" + "|".join(sorted(C.ETAPAS_AFD, key=len, reverse=True)) + r")_CAT_([1-5])$")


def fato_formacao_docente(base, tempo_ano, etapa, grupo):
    """Estrela 3: colunas <etapa>_CAT_<grupo> do AFD viram linhas (escola, etapa, grupo, ano)."""
    cols_saida = ["chaveTempo", "chaveEscola", "chaveLocalizacao", "chaveEtapa",
                  "chaveGrupoAdequacao", "pcDocencias"]
    partes = []
    for ano in C.ANOS:
        nome = C.ARQ_AFD.format(ano=ano)
        df = ler_planilha("F2", nome, C.COLUNAS_CODIGO_ESCOLA_F2)
        if df is None:
            continue
        cols = [c for c in df.columns if AFD_RE.match(c)]
        if not cols:
            raise ValueError(f"{nome}: nenhuma coluna <etapa>_CAT_<grupo>; confira o cabeçalho")
        itens = [{"etapa": F.lit(C.ETAPAS_AFD[AFD_RE.match(c).group(1)]),
                  "grupo": F.lit(int(AFD_RE.match(c).group(2))),
                  "pcDocencias": numero(col(c))} for c in cols]
        m = despivotar(df, ["coEntidade"], itens).withColumn("ano", F.lit(ano))
        partes.append(m.filter(F.col("pcDocencias").isNotNull()))
    if not partes:
        salvar_vazio("formacaoDocente", cols_saida)
        return
    d = ligar_ao_censo(reduce(DataFrame.unionByName, partes), base, tempo_ano, "formacaoDocente")
    d = d.join(etapa, "etapa").join(grupo, "grupo")
    salvar(d, "formacaoDocente", cols_saida)


IDEB_RE = re.compile(r"^(" + "|".join(C.COLUNAS_IDEB) + r")_(\d{4})$")


def fato_desempenho(base, tempo_ano, etapa):
    """Estrela 2: colunas VL_<medida>_<ano> do IDEB viram linhas (escola, etapa, edição)."""
    medidas = list(C.COLUNAS_IDEB.values())
    cols_saida = ["chaveTempo", "chaveEscola", "chaveLocalizacao", "chaveEtapa",
                  "chaveInfraestrutura"] + medidas
    do_periodo = lambda c: bool(IDEB_RE.match(c)) and int(IDEB_RE.match(c).group(2)) in C.ANOS
    longos = []
    for etapa_arq, nome_etapa in C.ETAPAS_IDEB.items():
        df = ler_planilha("F3", f"ideb_{etapa_arq}", ["ID_ESCOLA", "CO_ENTIDADE"])
        if df is None:
            continue
        cols = [c for c in df.columns if do_periodo(c)]
        if not cols:
            print(f"  aviso: ideb_{etapa_arq} sem colunas VL_*_<ano> para os anos {C.ANOS[0]}–{C.ANOS[-1]}")
            continue
        itens = [{"medida": F.lit(C.COLUNAS_IDEB[IDEB_RE.match(c).group(1)]),
                  "ano": F.lit(int(IDEB_RE.match(c).group(2))),
                  "valor": numero(col(c))} for c in cols]
        longos.append(despivotar(df, ["coEntidade"], itens).withColumn("etapa", F.lit(nome_etapa)))
    if not longos:
        salvar_vazio("desempenhoEscolar", cols_saida)
        return
    d = (reduce(DataFrame.unionByName, longos)
         .groupBy("coEntidade", "etapa", "ano")
         .pivot("medida", medidas).agg(F.first("valor", ignorenulls=True))
         .filter(F.coalesce(*[F.col(m) for m in medidas]).isNotNull()))   # escola sem resultado na edição
    d = ligar_ao_censo(d, base, tempo_ano, "desempenhoEscolar").join(etapa, "etapa")
    salvar(d, "desempenhoEscolar", cols_saida)


def idade_sidra(c):
    """Só idades simples: 'Menos de 1 ano' -> 0, '1 ano' -> 1, '12 anos' -> 12.
    Ignora o total, os grupos ('0 a 4 anos') e os meses ('Menos de 1 mês', '2 meses')."""
    t = F.lower(F.trim(c))
    n = F.regexp_extract(t, r"^(\d+)\s+anos?$", 1)
    return F.when(t == "menos de 1 ano", 0).when(n != "", n.cast("int"))


def fato_populacao(chave_censo_demografico, loc, faixa):
    cols_saida = ["chaveTempo", "chaveLocalizacao", "chaveFaixaEtaria", "qtPessoas"]
    pasta = STAGING / "F4" / "populacao"
    if not pasta.exists():
        print("  aviso: população não está na staging (rode etl/ingerir.py f4); populacao.csv ficará vazio")
        salvar_vazio("populacao", cols_saida)
        return
    # cada lote do SIDRA começa com uma linha de rótulos (V = "Valor")
    p = spark.read.parquet(str(pasta))
    rotulos = p.filter(F.col("V") == "Valor").first().asDict()
    col_mun = next(k for k, v in rotulos.items() if v == "Município (Código)")
    col_idade = next(k for k, v in rotulos.items() if v == "Idade")
    col_sexo = next((k for k, v in rotulos.items() if v == "Sexo"), None)
    p = p.filter(F.col("V") != "Valor")
    if C.MUNICIPIOS:
        p = p.filter(F.col(col_mun).cast("int").isin(C.MUNICIPIOS))
    if col_sexo:
        p = p.filter(F.col(col_sexo) == "Total")
    p = (p.select(F.col(col_mun).cast("int").alias("codMunicipio"),
                  idade_sidra(F.col(col_idade)).alias("idade"),
                  numero(F.col("V")).alias("qtPessoas"))
          .filter(F.col("idade").isNotNull() & (F.col("idade") <= 17))
          .groupBy("codMunicipio", "idade").agg(F.sum("qtPessoas").cast("int").alias("qtPessoas"))
          .join(loc, "codMunicipio")
          .join(faixa, "idade")
          .withColumn("chaveTempo", F.lit(chave_censo_demografico)))
    salvar(p, "populacao", cols_saida)


# ============================================================ principal
if __name__ == "__main__":
    spark = iniciar_spark("dw_censo_transformacao")
    try:
        print("Dimensões")
        tempo_ano, chave_censo_demografico = dim_tempo()
        etapa = dim_etapa()
        faixa = dim_faixa_etaria()
        grupo = dim_grupo_adequacao()
        loc = dim_localizacao()
        f1 = ler_f1()
        chaves_infra = dim_infraestrutura(f1)
        chaves_escola = dim_escola(f1)
        print("Fatos")
        fato_atendimento(f1, tempo_ano, etapa, loc, chaves_escola, chaves_infra)
        base = chaves_escola_ano(f1, loc, chaves_escola, chaves_infra)
        fato_desempenho(base, tempo_ano, etapa)
        fato_formacao_docente(base, tempo_ano, etapa, grupo)
        fato_populacao(chave_censo_demografico, loc, faixa)
        fato_infraestrutura_escola(f1, base, tempo_ano)
        print("Pronto. Próximo passo: psql -d censo_dw -f sql/02_carregar.sql")
    finally:
        spark.stop()
