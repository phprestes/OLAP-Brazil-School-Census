"""Configuração do ETL: caminhos, anos, de-paras e datas de referência.

Tudo que depende das fontes e pode mudar de um ano para outro fica aqui,
para que os outros scripts não precisem ser alterados.
Itens marcados com CONFERIR devem ser verificados nos arquivos reais.
"""
import os
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Pasta de dados (brutos, staging e tratados). Padrão: dados/ na raiz do projeto.
# O teste com dados sintéticos usa outra pasta (DADOS=tests/dados), para nunca
# sobrescrever os arquivos reais. Caminho relativo é resolvido a partir da raiz.
_dados = Path(os.environ.get("DADOS", "dados"))
DADOS = (_dados if _dados.is_absolute() else RAIZ / _dados).resolve()
DADOS_REAIS = (RAIZ / "dados").resolve()
BRUTOS = DADOS / "brutos"
STAGING = DADOS / "staging"
TRATADOS = DADOS / "tratados"

# Período do data warehouse. Para desenvolver, comecem com um ano só:
#   ANOS=2024 python etl/transformar.py      ou      ANOS=2022-2024 ...
_anos = os.environ.get("ANOS", "2015-2025")
_ini, _, _fim = _anos.partition("-")
ANOS = list(range(int(_ini), int(_fim or _ini) + 1))

# Filtro opcional por UF (códigos IBGE) para desenvolver com menos dados.
# None = Brasil inteiro. Ex.: [35] = só São Paulo.
UFS = [35]

# Filtro opcional por município (códigos IBGE de 7 dígitos), aplicado na
# transformação depois do filtro de UF. Vazio = todos os municípios das UFS.
#   MUNICIPIOS=3548906 python etl/transformar.py      (só São Carlos)
MUNICIPIOS = [int(m) for m in os.environ.get("MUNICIPIOS", "").split(",") if m.strip()] or None

# ------------------------------------------------------------------ F1
# Microdados do Censo Escolar (um ZIP por ano). Padrão conferido na página de
# microdados do INEP (2015 a 2025); em 2025 o nome tem um "_" a mais no fim.
URL_F1 = "https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_{ano}.zip"
URL_F1_EXCECOES = {
    2025: "https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_2025_.zip",
}
PADRAO_CSV_F1 = "microdados_ed_basica_{ano}.csv"     # procurado dentro do ZIP
# A partir de 2025 o pacote não traz mais a tabela única de escolas: traz uma
# tabela por assunto, todas por escola (uma linha por CO_ENTIDADE), que o ETL
# junta pelo código da escola. Nome dentro do ZIP (minúsculo) -> nome da tabela.
TABELAS_F1 = {
    "escola": "tabela_escola_{ano}",        # cadastro, infraestrutura (IN_*), salas e equipamentos
    "matricula": "tabela_matricula_{ano}",  # QT_MAT_*
    "turma": "tabela_turma_{ano}",          # QT_TUR_*
    "docente": "tabela_docente_{ano}",      # QT_DOC_*
}
SEP_F1 = ";"
ENCODING_F1 = "latin-1"                              # CONFERIR no Leia-me de cada ano

# Sufixo das colunas QT_MAT_*, QT_TUR_* e QT_DOC_* -> etapa detalhada
ETAPAS_F1 = {
    "INF_CRE": "Creche",
    "INF_PRE": "Pré-escola",
    "FUND_AI": "Anos iniciais",
    "FUND_AF": "Anos finais",
    "MED": "Ensino médio",
    "EJA_FUND": "EJA fundamental",
    "EJA_MED": "EJA médio",
}

# Indicadores da dimensão bugiganga: coluna de F1 -> atributo da dimensão
INDICADORES_INFRA = {
    "IN_BIBLIOTECA": "temBiblioteca",
    "IN_LABORATORIO_CIENCIAS": "temLabCiencias",
    "IN_LABORATORIO_INFORMATICA": "temLabInformatica",
    "IN_QUADRA_ESPORTES": "temQuadra",
    "IN_INTERNET": "temInternet",
    "IN_BANDA_LARGA": "temBandaLarga",
    "IN_ALIMENTACAO": "temAlimentacao",
    "IN_AGUA_REDE_PUBLICA": "temAguaRedePublica",
    "IN_ENERGIA_REDE_PUBLICA": "temEnergiaRedePublica",
    "IN_ESGOTO_REDE_PUBLICA": "temEsgotoRedePublica",
}

COLUNAS_ESCOLA_F1 = ["NU_ANO_CENSO", "CO_ENTIDADE", "NO_ENTIDADE", "CO_MUNICIPIO",
                     "TP_DEPENDENCIA", "TP_LOCALIZACAO"]

# Medidas da Estrela 5 (infraestruturaEscola): coluna de F1 -> medida
MEDIDAS_INFRA_F1 = {
    "QT_SALAS_UTILIZADAS": "qtSalasUtilizadas",
    "QT_EQUIP_DVD": "qtEquipDvd",
    "QT_EQUIP_SOM": "qtEquipSom",
    "QT_EQUIP_TV": "qtEquipTv",
    "QT_EQUIP_MULTIMIDIA": "qtEquipMultimidia",
}

DEPENDENCIA = {1: "Federal", 2: "Estadual", 3: "Municipal", 4: "Privada"}
ZONA = {1: "Urbana", 2: "Rural"}

# ------------------------------------------------------------------ F2
# Indicadores Educacionais por escola: um ZIP por ano com uma planilha dentro.
# Padrão usado por vários projetos públicos para 2019 a 2025; para anos mais
# antigos o nome pode ser outro: se o download falhar, baixem pela página do
# INEP e salvem a planilha como dados/brutos/F2/rendimento_{ano}.xlsx (ou .xls).
# O ano do arquivo é o ANO LETIVO.
URL_RENDIMENTO = ("https://download.inep.gov.br/informacoes_estatisticas/"
                  "indicadores_educacionais/{ano}/tx_rend_escolas_{ano}.zip")
URL_DISTORCAO = ("https://download.inep.gov.br/informacoes_estatisticas/"
                 "indicadores_educacionais/{ano}/TDI_{ano}_ESCOLAS.zip")
ARQ_RENDIMENTO = "rendimento_{ano}"   # extensão .xlsx ou .xls
ARQ_DISTORCAO = "distorcao_{ano}"

# Nomes possíveis da coluna do código da escola na linha de cabeçalho técnico.
COLUNAS_CODIGO_ESCOLA_F2 = ["CO_ENTIDADE", "PK_COD_ENTIDADE", "COD_ENTIDADE"]

# Coluna técnica -> (medida, etapa). Inclui os nomes novos e os antigos.
# CONFERIR em cada ano: os nomes técnicos antigos não seguem a ordem das séries;
# confirmem pelo rótulo legível da planilha (linhas acima do cabeçalho técnico).
COLUNAS_RENDIMENTO = {
    # nomes a partir de 2021
    "1_CAT_FUN_AI": ("taxaAprovacao", "Anos iniciais"),
    "1_CAT_FUN_AF": ("taxaAprovacao", "Anos finais"),
    "1_CAT_MED": ("taxaAprovacao", "Ensino médio"),
    "2_CAT_FUN_AI": ("taxaReprovacao", "Anos iniciais"),
    "2_CAT_FUN_AF": ("taxaReprovacao", "Anos finais"),
    "2_CAT_MED": ("taxaReprovacao", "Ensino médio"),
    "3_CAT_FUN_AI": ("taxaAbandono", "Anos iniciais"),
    "3_CAT_FUN_AF": ("taxaAbandono", "Anos finais"),
    "3_CAT_MED": ("taxaAbandono", "Ensino médio"),
    # nomes até 2020
    "tap_F14": ("taxaAprovacao", "Anos iniciais"),
    "tap_F04": ("taxaAprovacao", "Anos finais"),
    "tap_MED": ("taxaAprovacao", "Ensino médio"),
    "tre_F14": ("taxaReprovacao", "Anos iniciais"),
    "tre_F04": ("taxaReprovacao", "Anos finais"),
    "tre_MED": ("taxaReprovacao", "Ensino médio"),
    "tab_F14": ("taxaAbandono", "Anos iniciais"),
    "tab_F04": ("taxaAbandono", "Anos finais"),
    "tab_MED": ("taxaAbandono", "Ensino médio"),
}
COLUNAS_DISTORCAO = {
    "FUN_AI_CAT_0": ("taxaDistorcao", "Anos iniciais"),
    "FUN_AF_CAT_0": ("taxaDistorcao", "Anos finais"),
    "MED_CAT_0": ("taxaDistorcao", "Ensino médio"),
    "TDI_F14": ("taxaDistorcao", "Anos iniciais"),
    "TDI_F58": ("taxaDistorcao", "Anos finais"),
    "TDI_MED": ("taxaDistorcao", "Ensino médio"),
}

# Adequação da formação docente (AFD), mesmo padrão dos outros indicadores.
URL_AFD = ("https://download.inep.gov.br/informacoes_estatisticas/"
           "indicadores_educacionais/{ano}/AFD_{ano}_ESCOLAS.zip")
ARQ_AFD = "afd_{ano}"
# Colunas do AFD: <etapa>_CAT_<grupo>, ex.: FUN_AF_CAT_1. A educação infantil
# do AFD não separa creche e pré-escola e fica fora (ver relatório).
ETAPAS_AFD = {"FUN_AI": "Anos iniciais", "FUN_AF": "Anos finais", "MED": "Ensino médio",
              "EJA_FUN": "EJA fundamental", "EJA_MED": "EJA médio"}

# ------------------------------------------------------------------ F3
# IDEB por escola: o arquivo da edição mais recente traz todas as edições
# (colunas VL_*_{ano}). Conferido para a edição de 2025: um ZIP por etapa.
URL_IDEB = "https://download.inep.gov.br/ideb/resultados/divulgacao_{etapa}_escolas_{edicao}.zip"
EDICAO_IDEB = 2025
ETAPAS_IDEB = {"anos_iniciais": "Anos iniciais", "anos_finais": "Anos finais",
               "ensino_medio": "Ensino médio"}
COLUNAS_IDEB = {  # prefixo da coluna (antes de _{ano}) -> medida
    "VL_NOTA_MATEMATICA": "notaMatematica",
    "VL_NOTA_PORTUGUES": "notaPortugues",
    "VL_NOTA_MEDIA": "notaPadronizada",
    "VL_INDICADOR_REND": "indicadorRendimento",
    "VL_OBSERVADO": "ideb",
}

# ------------------------------------------------------------------ F4
URL_LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
# SIDRA, tabela 9514 (conferida): v/93 = população residente; c287 = idade
# (todas as categorias; o ETL fica só com as idades simples de 0 a 17);
# c286/113635 = forma de declaração da idade: Total. Sexo omitido = Total.
# Cada município devolve ~134 linhas; o extrator pede em lotes de municípios.
URL_SIDRA = ("https://apisidra.ibge.gov.br/values/t/9514/n6/{municipios}"
             "/v/93/p/2022/c287/all/c286/113635")
SIDRA_LOTE = 100   # municípios por chamada
UFS_BRASIL = [11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29,
              31, 32, 33, 35, 41, 42, 43, 50, 51, 52, 53]

DATA_CENSO_DEMOGRAFICO = date(2022, 7, 31)   # CONFERIR: data de referência do Censo 2022

# ------------------------------------------------------- dimensões fixas
ETAPAS = [  # (etapaDetalhada, nivel, faixaEtariaReferencia)
    ("Creche", "Educação infantil", "0-3"),
    ("Pré-escola", "Educação infantil", "4-5"),
    ("Anos iniciais", "Ensino fundamental", "6-10"),
    ("Anos finais", "Ensino fundamental", "11-14"),
    ("Ensino médio", "Ensino médio", "15-17"),
    ("EJA fundamental", "EJA", None),
    ("EJA médio", "EJA", None),
]

GRUPOS_ADEQUACAO = [  # Nota Técnica INEP nº 020/2014
    (1, "Licenciatura na disciplina, ou bacharelado com complementação pedagógica"),
    (2, "Bacharelado na disciplina, sem complementação pedagógica"),
    (3, "Licenciatura em outra área"),
    (4, "Outra formação superior"),
    (5, "Sem curso superior completo"),
]

def faixa_escolar(idade: int) -> str:
    for faixa in ("0-3", "4-5", "6-10", "11-14", "15-17"):
        ini, fim = map(int, faixa.split("-"))
        if ini <= idade <= fim:
            return faixa
    raise ValueError(idade)

def fase(ano: int) -> str:
    if ano <= 2019:
        return "pré-pandemia"
    if ano <= 2021:
        return "pandemia"
    return "pós-pandemia"

# --------------------------------------------- datas de referência do Censo
# CONFERIR no Leia-me de cada pacote e preencher aqui. Enquanto um ano não
# estiver preenchido, usa-se a regra geral (última quarta-feira de maio).
DATAS_REFERENCIA_CENSO = {
    # 2024: date(2024, 5, 29),   # formato: ano -> data informada no Leia-me
}

def data_referencia_censo(ano: int) -> date:
    if ano in DATAS_REFERENCIA_CENSO:
        return DATAS_REFERENCIA_CENSO[ano]
    d = date(ano, 5, 31)
    while d.weekday() != 2:      # 2 = quarta-feira
        d -= timedelta(days=1)
    return d
