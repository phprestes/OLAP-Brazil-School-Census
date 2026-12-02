"""Passo E2 (carga na staging, o "EL" do ELT): o Spark lê os arquivos brutos
baixados por extrair.py, nos formatos originais (CSV, XLSX e JSON), e grava
cada um na área de staging (dados/staging) em Parquet, sem alterar os valores.

Por que Parquet: é colunar e comprimido. O CSV de escolas de F1 tem cerca de 400
colunas e o ETL usa umas 50; em Parquet, a transformação lê só essas colunas, e
cada ano ocupa uma fração do espaço do CSV.

A ingestão é incremental: um arquivo só é convertido de novo se o bruto for
mais novo que a cópia em Parquet (ou com --forcar). Como as fontes são anuais,
a detecção de mudança é feita por arquivo, pela data de modificação.

Uso:  python etl/ingerir.py              (todas as fontes)
      python etl/ingerir.py f1 f2        (só algumas)
      python etl/ingerir.py --forcar     (refaz tudo)
"""
import re
import shutil
import sys

import pandas as pd

import config as C
from sessao import ENCODING_SPARK, STAGING, iniciar_spark

spark = None   # criada no bloco principal
FORCAR = False

# caracteres que o Parquet não aceita em nomes de coluna
INVALIDOS = re.compile(r"[ ,;{}()\n\t=]+")


# ============================================================ utilidades
def atualizado(destino, origens) -> bool:
    """True se o Parquet existe e é mais novo que todos os arquivos de origem."""
    if FORCAR:
        return False
    marca = destino / "_SUCCESS"
    return marca.exists() and all(marca.stat().st_mtime >= o.stat().st_mtime for o in origens)


def gravar(df, destino, rotulo):
    df.write.mode("overwrite").parquet(str(destino))
    local = destino.relative_to(C.RAIZ) if destino.is_relative_to(C.RAIZ) else destino
    print(f"  {rotulo}: gravado em {local}")


def nomes_validos(cabecalho) -> list:
    """Nomes de coluna aceitos pelo Parquet: troca espaços e símbolos por '_',
    dá nome às colunas vazias e desfaz repetições. Os códigos usados pelo ETL
    (CO_ENTIDADE, 1_CAT_FUN_AI, VL_OBSERVADO_2023, ...) não mudam."""
    saida, vistos = [], set()
    for i, c in enumerate(cabecalho):
        n = INVALIDOS.sub("_", str(c).strip()).strip("_") or f"coluna_{i}"
        base, k = n, 2
        while n in vistos:
            n, k = f"{base}_{k}", k + 1
        vistos.add(n)
        saida.append(n)
    return saida


def planilha_para_parquet(arq, colunas_codigo, destino):
    """Planilhas do INEP têm título e notas antes do cabeçalho. O pandas lê o
    .xlsx (o Spark não lê Excel sem pacotes extras) e acha a linha de cabeçalho;
    o Spark lê a tabela e grava em Parquet. Os valores não são alterados: as notas
    de rodapé e os códigos como '--' são tratados na transformação."""
    bruto = pd.read_excel(arq, header=None, dtype=str)
    linha = next((i for i in range(min(40, len(bruto)))
                  if set(bruto.iloc[i].fillna("").astype(str).str.strip()) & set(colunas_codigo)), None)
    if linha is None:
        raise ValueError(f"{arq.name}: cabeçalho com {colunas_codigo} não encontrado")
    df = bruto.iloc[linha + 1:].dropna(how="all")
    df.columns = nomes_validos(bruto.iloc[linha].fillna("").astype(str).str.strip())
    tmp = STAGING / "_tmp" / f"{arq.stem}.csv"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(tmp, index=False)
    s = (spark.read.option("header", True).option("multiLine", True)
         .option("escape", '"').csv(str(tmp)))
    gravar(s, destino, arq.name)
    tmp.unlink()


# ============================================================ fontes
def _ler_csv_f1(arq):
    return (spark.read.option("header", True).option("sep", C.SEP_F1)
            .option("encoding", ENCODING_SPARK).csv(str(arq)))     # tudo como texto


def ingerir_f1():
    """Um diretório Parquet por ano: staging/F1/ano=<ano>. A partir de 2025, uma
    tabela por assunto: staging/F1_tabelas/ano=<ano>/<tabela> (a junção das
    tabelas pelo código da escola é feita na transformação)."""
    for ano in C.ANOS:
        arq = C.BRUTOS / "F1" / f"escolas_{ano}.csv"
        if not arq.exists():
            tabelas = {t: C.BRUTOS / "F1" / f"{t}_{ano}.csv" for t in C.TABELAS_F1}
            if not any(a.exists() for a in tabelas.values()):
                print(f"  aviso: F1 de {ano} não encontrado (rode etl/extrair.py f1)")
                continue
            for t, a in tabelas.items():
                if not a.exists():
                    print(f"  aviso: {a.name} não encontrado")
                    continue
                destino = STAGING / "F1_tabelas" / f"ano={ano}" / t
                if atualizado(destino, [a]):
                    print(f"  {a.name}: já está na staging")
                    continue
                gravar(_ler_csv_f1(a), destino, a.name)
            continue
        destino = STAGING / "F1" / f"ano={ano}"
        if atualizado(destino, [arq]):
            print(f"  {arq.name}: já está na staging")
            continue
        gravar(_ler_csv_f1(arq), destino, arq.name)


def _ingerir_planilhas(pasta, nomes, colunas_codigo):
    for nome in nomes:
        achados = sorted((C.BRUTOS / pasta).glob(nome + ".xls*"))
        if not achados:
            print(f"  aviso: {pasta}/{nome}.xlsx não encontrado")
            continue
        destino = STAGING / pasta / nome
        if atualizado(destino, achados[:1]):
            print(f"  {achados[0].name}: já está na staging")
            continue
        planilha_para_parquet(achados[0], colunas_codigo, destino)


def ingerir_f2():
    """Rendimento, distorção idade-série e adequação da formação docente (AFD)."""
    nomes = [p.format(ano=ano) for ano in C.ANOS
             for p in (C.ARQ_RENDIMENTO, C.ARQ_DISTORCAO, C.ARQ_AFD)]
    _ingerir_planilhas("F2", nomes, C.COLUNAS_CODIGO_ESCOLA_F2)


def ingerir_f3():
    """IDEB: uma planilha por etapa, com todas as edições."""
    _ingerir_planilhas("F3", [f"ideb_{e}" for e in C.ETAPAS_IDEB], ["ID_ESCOLA", "CO_ENTIDADE"])


def ingerir_f4():
    """API de Localidades (municípios) e SIDRA 9514 (população), ambos em JSON."""
    mun = C.BRUTOS / "F4" / "municipios.json"
    if mun.exists():
        destino = STAGING / "F4" / "municipios"
        if atualizado(destino, [mun]):
            print(f"  {mun.name}: já está na staging")
        else:
            gravar(spark.read.option("multiLine", True).json(str(mun)), destino, mun.name)
    else:
        print("  aviso: municipios.json não encontrado (rode etl/extrair.py f4)")

    arquivos = sorted((C.BRUTOS / "F4").glob("populacao_*.json"))
    if not arquivos:
        print("  aviso: nenhum populacao_*.json encontrado (rode etl/extrair.py f4)")
        return
    destino = STAGING / "F4" / "populacao"
    if atualizado(destino, arquivos):
        print(f"  populacao_*.json ({len(arquivos)} arquivos): já estão na staging")
        return
    df = (spark.read.option("multiLine", True).option("primitivesAsString", True)
          .json([str(a) for a in arquivos]))
    gravar(df, destino, f"populacao_*.json ({len(arquivos)} arquivos)")


# ============================================================ principal
if __name__ == "__main__":
    args = [a.lower() for a in sys.argv[1:]]
    FORCAR = "--forcar" in args
    fontes = [a for a in args if a != "--forcar"] or ["f1", "f2", "f3", "f4"]
    spark = iniciar_spark("dw_censo_ingestao")
    try:
        for f in fontes:
            print(f.upper())
            {"f1": ingerir_f1, "f2": ingerir_f2, "f3": ingerir_f3, "f4": ingerir_f4}[f]()
        shutil.rmtree(STAGING / "_tmp", ignore_errors=True)
        print("Pronto. Próximo passo: python etl/transformar.py")
    finally:
        spark.stop()
