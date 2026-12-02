"""Gera arquivos FALSOS, no mesmo formato das fontes, para testar o pipeline
sem baixar nada. Os números não têm relação com a realidade.

Os arquivos vão para tests/dados/brutos (nunca para dados/brutos, onde estão os
reais): o ETL deve ser rodado com DADOS=tests/dados (ver o README).

Uso:  python tests/gerar_dados_sinteticos.py
Depois: DADOS=tests/dados ANOS=2022-2024 python etl/ingerir.py   (e transformar.py)
"""
import json
import os
import random
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
os.environ.setdefault("DADOS", str(AQUI / "dados"))
sys.path.insert(0, str(AQUI.parent / "etl"))
import config as C

if C.DADOS == C.DADOS_REAIS:
    sys.exit(f"Recusado: DADOS aponta para {C.DADOS_REAIS}, a pasta dos dados reais. "
             "Os dados sintéticos sobrescreveriam os arquivos baixados.")

random.seed(42)
ANOS = [2022, 2023, 2024]
MUNICIPIOS = [  # (código, nome, UF, região)
    (3548906, "São Carlos", "SP", "Sudeste"),
    (3550308, "São Paulo", "SP", "Sudeste"),
    (3304557, "Rio de Janeiro", "RJ", "Sudeste"),
]
ESCOLAS = [  # (código INEP, município, dependência, zona)
    (35000001, 3548906, 3, 1), (35000002, 3548906, 2, 1), (35000003, 3548906, 4, 1),
    (35000004, 3548906, 3, 2), (35000005, 3550308, 2, 1), (35000006, 3550308, 4, 1),
    (33000001, 3304557, 3, 1),
]


def f1():
    pasta = C.BRUTOS / "F1"; pasta.mkdir(parents=True, exist_ok=True)
    for ano in ANOS:
        linhas = []
        for cod, mun, dep, zona in ESCOLAS:
            # a escola 35000004 muda de dependência em 2024 (testa a SCD)
            dep_ano = 2 if (cod == 35000004 and ano == 2024) else dep
            r = {"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod, "NO_ENTIDADE": f"Escola  {cod} ",
                 "CO_MUNICIPIO": mun, "TP_DEPENDENCIA": dep_ano, "TP_LOCALIZACAO": zona}
            for col in C.INDICADORES_INFRA:
                r[col] = random.choice([0, 1, 1, ""])
            for col in C.MEDIDAS_INFRA_F1:
                r[col] = random.choice([random.randint(0, 30), random.randint(0, 30), 88888])
            for s in C.ETAPAS_F1:
                atende = random.random() < 0.7
                mat = random.randint(20, 600) if atende else 0
                r[f"QT_MAT_{s}"] = mat
                r[f"QT_TUR_{s}"] = max(1, mat // 30) if mat else 0
                r[f"QT_DOC_{s}"] = max(1, mat // 20) if mat else 0
            linhas.append(r)
        pd.DataFrame(linhas).to_csv(pasta / f"escolas_{ano}.csv", sep=";",
                                    encoding="latin-1", index=False)


def f2():
    """Planilhas com linhas de título antes do cabeçalho técnico, como as do INEP."""
    pasta = C.BRUTOS / "F2"; pasta.mkdir(parents=True, exist_ok=True)
    for ano in ANOS:
        rend, dist = [], []
        for cod, *_ in ESCOLAS:
            r = {"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod}
            for etapa in ("FUN_AI", "FUN_AF", "MED"):
                ab = round(random.uniform(0, 5), 1); rep = round(random.uniform(0, 10), 1)
                r[f"1_CAT_{etapa}"] = round(100 - ab - rep, 1) if random.random() < .9 else "--"
                r[f"2_CAT_{etapa}"] = rep
                r[f"3_CAT_{etapa}"] = ab
            rend.append(r)
            dist.append({"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod,
                         **{f"{e}_CAT_0": round(random.uniform(2, 30), 1) for e in ("FUN_AI", "FUN_AF", "MED")}})
        for nome, linhas in [("rendimento", rend), ("distorcao", dist)]:
            df = pd.DataFrame(linhas)
            titulo = pd.DataFrame([["Ministério da Educação"] + [""] * (df.shape[1] - 1),
                                   [f"Indicador sintético {ano}"] + [""] * (df.shape[1] - 1),
                                   list(df.columns)])
            corpo = pd.concat([titulo, pd.DataFrame(df.values)], ignore_index=True)
            corpo.to_excel(pasta / f"{nome}_{ano}.xlsx", header=False, index=False)


def planilha_inep(df, caminho, titulo):
    """Grava como as planilhas do INEP: título e nota antes do cabeçalho, rodapé no fim."""
    n = df.shape[1]
    topo = pd.DataFrame([["Ministério da Educação"] + [""] * (n - 1),
                         [titulo] + [""] * (n - 1),
                         ["Nota: dados sintéticos"] + [""] * (n - 1),
                         list(df.columns)])
    rodape = pd.DataFrame([["Fonte: teste"] + [""] * (n - 1)])
    pd.concat([topo, pd.DataFrame(df.values), rodape], ignore_index=True).to_excel(
        caminho, header=False, index=False)


def afd():
    pasta = C.BRUTOS / "F2"; pasta.mkdir(parents=True, exist_ok=True)
    for ano in ANOS:
        linhas = []
        for cod, *_ in ESCOLAS:
            r = {"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod, "INF_CAT_1": 50.0}
            for etapa in C.ETAPAS_AFD:
                pesos = [random.random() for _ in range(5)]
                pcs = [round(100 * p / sum(pesos), 1) for p in pesos]
                pcs[0] = round(100 - sum(pcs[1:]), 1)
                for g, pc in enumerate(pcs, 1):
                    r[f"{etapa}_CAT_{g}"] = pc if random.random() < .9 else "--"
            linhas.append(r)
        planilha_inep(pd.DataFrame(linhas), pasta / f"afd_{ano}.xlsx", f"AFD sintético {ano}")


def ideb():
    pasta = C.BRUTOS / "F3"; pasta.mkdir(parents=True, exist_ok=True)
    for etapa in C.ETAPAS_IDEB:
        linhas = []
        for cod, mun, dep, _ in ESCOLAS + [(99999999, 3548906, 3, 1)]:   # 1 escola fora do Censo
            if dep == 4:
                continue                       # o IDEB por escola é só da rede pública
            r = {"SG_UF": "SP", "CO_MUNICIPIO": mun, "ID_ESCOLA": cod, "REDE": "Municipal"}
            for ed in range(2005, 2027, 2):
                n = round(random.uniform(4, 7), 2); p = round(random.uniform(.8, 1), 2)
                tem = random.random() < .85
                r[f"VL_NOTA_MATEMATICA_{ed}"] = round(random.uniform(200, 300), 2) if tem else "-"
                r[f"VL_NOTA_PORTUGUES_{ed}"] = round(random.uniform(200, 300), 2) if tem else "-"
                r[f"VL_NOTA_MEDIA_{ed}"] = n if tem else "-"
                r[f"VL_INDICADOR_REND_{ed}"] = p
                r[f"VL_OBSERVADO_{ed}"] = round(n * p, 1) if tem else "-"
            linhas.append(r)
        planilha_inep(pd.DataFrame(linhas), pasta / f"ideb_{etapa}.xlsx", f"IDEB sintético {etapa}")


def f4():
    pasta = C.BRUTOS / "F4"; pasta.mkdir(parents=True, exist_ok=True)
    municipios = [{"id": cod, "nome": nome,
                   "microrregiao": {"mesorregiao": {"UF": {"sigla": uf, "regiao": {"nome": reg}}}}}
                  for cod, nome, uf, reg in MUNICIPIOS]
    municipios[2]["microrregiao"] = None   # testa o caminho alternativo
    municipios[2]["regiao-imediata"] = {"regiao-intermediaria": {"UF": {"sigla": "RJ", "regiao": {"nome": "Sudeste"}}}}
    (pasta / "municipios.json").write_text(json.dumps(municipios, ensure_ascii=False), encoding="utf-8")

    # mesmo formato da API real (conferido para São Carlos): cabeçalho na 1ª linha,
    # idade com total, grupos, meses e idades simples; sexo e forma de declaração = Total
    cab = {"NC": "Nível Territorial (Código)", "NN": "Nível Territorial", "V": "Valor",
           "D1C": "Município (Código)", "D1N": "Município", "D4C": "Idade (Código)",
           "D4N": "Idade", "D6C": "Sexo (Código)", "D6N": "Sexo"}
    linhas = [cab]
    for cod, nome, uf, _ in MUNICIPIOS:
        if uf != "SP":
            continue
        rotulos = ["Total", "0 a 4 anos", "Menos de 1 ano", "Menos de 1 mês", "1 mês", "2 meses"]
        rotulos += [f"{i} ano" + ("s" if i > 1 else "") for i in range(1, 20)]
        for rot in rotulos:
            linhas.append({"NC": "6", "NN": "Município", "V": str(random.randint(1500, 2500)),
                           "D1C": str(cod), "D1N": f"{nome} ({uf})", "D4C": "0", "D4N": rot,
                           "D6C": "6794", "D6N": "Total"})
    (pasta / "populacao_35.json").write_text(json.dumps(linhas, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    f1(); f2(); afd(); ideb(); f4()
    print("Dados sintéticos gerados em", C.BRUTOS)
