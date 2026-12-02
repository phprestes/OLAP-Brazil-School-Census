"""Arquivos FALSOS no formato das fontes, para testar o pipeline sem baixar nada.

Uso: python -m tests.sinteticos [pasta]   (padrão: tests/dados; recusa a pasta dos dados reais)
"""
import json
import random
import sys
from pathlib import Path

import pandas as pd

from censo_dw.config import carregar

ANOS = [2022, 2023, 2024]
MUNICIPIOS = [(3548906, "São Carlos", "SP", "Sudeste"), (3550308, "São Paulo", "SP", "Sudeste"),
              (3304557, "Rio de Janeiro", "RJ", "Sudeste")]
ESCOLAS = [  # (código INEP, município, dependência, zona)
    (35000001, 3548906, 3, 1), (35000002, 3548906, 2, 1), (35000003, 3548906, 4, 1),
    (35000004, 3548906, 3, 2), (35000005, 3550308, 2, 1), (35000006, 3550308, 4, 1),
    (33000001, 3304557, 3, 1),
]


def _planilha_inep(df, caminho, titulo):
    """Título e nota antes do cabeçalho técnico, rodapé no fim, como nas planilhas do INEP."""
    n = df.shape[1]
    vazio = [""] * (n - 1)
    topo = pd.DataFrame([["Ministério da Educação"] + vazio, [titulo] + vazio,
                         ["Nota: dados sintéticos"] + vazio, list(df.columns)])
    rodape = pd.DataFrame([["Fonte: teste"] + vazio])
    pd.concat([topo, pd.DataFrame(df.values), rodape], ignore_index=True).to_excel(
        caminho, header=False, index=False)


def f1(cfg, pasta):
    for ano in ANOS:
        linhas = []
        for cod, mun, dep, zona in ESCOLAS:
            dep_ano = 2 if (cod == 35000004 and ano == 2024) else dep     # testa a SCD tipo 2
            r = {"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod, "NO_ENTIDADE": f"Escola  {cod} ",
                 "CO_MUNICIPIO": mun, "TP_DEPENDENCIA": dep_ano, "TP_LOCALIZACAO": zona}
            for c in cfg.infraestrutura:
                r[c] = random.choice([0, 1, 1, ""])
            for c in cfg.medidas_infraestrutura:
                r[c] = random.choice([random.randint(1, 30), random.randint(0, 30), 88888])
            for s in cfg.etapas_f1:
                mat = random.randint(20, 600) if random.random() < 0.7 else 0
                r[f"QT_MAT_{s}"] = mat
                r[f"QT_TUR_{s}"] = max(1, mat // 30) if mat else 0
                r[f"QT_DOC_{s}"] = max(1, mat // 20) if mat else 0
            r["QT_MAT_INF"] = r["QT_MAT_INF_CRE"] + r["QT_MAT_INF_PRE"]
            r["QT_MAT_FUND"] = r["QT_MAT_FUND_AI"] + r["QT_MAT_FUND_AF"]
            linhas.append(r)
        pd.DataFrame(linhas).to_csv(pasta / f"escolas_{ano}.csv", sep=";",
                                    encoding="latin-1", index=False)


def f2(cfg, pasta):
    for ano in ANOS:
        rend, dist, afd = [], [], []
        for cod, *_ in ESCOLAS + [(35999999,)]:          # 1 escola sem Censo: testa o aviso
            r = {"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod}
            for etapa in ("FUN_AI", "FUN_AF", "MED"):
                ab, rep = round(random.uniform(0, 5), 1), round(random.uniform(0, 10), 1)
                r[f"1_CAT_{etapa}"] = round(100 - ab - rep, 1) if random.random() < .9 else "--"
                r[f"2_CAT_{etapa}"], r[f"3_CAT_{etapa}"] = rep, ab
            rend.append(r)
            dist.append({"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod,
                         **{f"{e}_CAT_0": round(random.uniform(2, 30), 1) for e in ("FUN_AI", "FUN_AF", "MED")}})
            a = {"NU_ANO_CENSO": ano, "CO_ENTIDADE": cod, "INF_CAT_1": 50.0}
            for etapa in cfg.etapas_afd:
                pesos = [random.random() for _ in range(5)]
                pcs = [round(100 * p / sum(pesos), 1) for p in pesos]
                pcs[0] = round(100 - sum(pcs[1:]), 1)
                for g, pc in enumerate(pcs, 1):
                    a[f"{etapa}_CAT_{g}"] = pc if random.random() < .9 else "--"
            afd.append(a)
        _planilha_inep(pd.DataFrame(rend), pasta / f"rendimento_{ano}.xlsx", f"Rendimento {ano}")
        _planilha_inep(pd.DataFrame(dist), pasta / f"distorcao_{ano}.xlsx", f"Distorção {ano}")
        _planilha_inep(pd.DataFrame(afd), pasta / f"afd_{ano}.xlsx", f"AFD {ano}")


def f3(cfg, pasta):
    for etapa in cfg.f3["etapas"]:
        linhas = []
        for cod, mun, dep, _ in ESCOLAS + [(99999999, 3548906, 3, 1)]:   # 1 escola fora do Censo
            if dep == 4:
                continue                                                 # IDEB só da rede pública
            r = {"SG_UF": "SP", "CO_MUNICIPIO": mun, "ID_ESCOLA": cod, "REDE": "Municipal"}
            for ed in range(2005, 2027, 2):
                n, p, tem = round(random.uniform(4, 7), 2), round(random.uniform(.8, 1), 2), random.random() < .85
                r[f"VL_NOTA_MATEMATICA_{ed}"] = round(random.uniform(200, 300), 2) if tem else "-"
                r[f"VL_NOTA_PORTUGUES_{ed}"] = round(random.uniform(200, 300), 2) if tem else "-"
                r[f"VL_NOTA_MEDIA_{ed}"] = n if tem else "-"
                r[f"VL_INDICADOR_REND_{ed}"] = p
                r[f"VL_OBSERVADO_{ed}"] = round(n * p, 1) if tem else "-"
            linhas.append(r)
        _planilha_inep(pd.DataFrame(linhas), pasta / f"ideb_{etapa}.xlsx", f"IDEB {etapa}")


def f4(pasta):
    municipios = [{"id": cod, "nome": nome,
                   "microrregiao": {"mesorregiao": {"UF": {"sigla": uf, "regiao": {"nome": reg}}}}}
                  for cod, nome, uf, reg in MUNICIPIOS]
    municipios[2]["microrregiao"] = None                                 # caminho alternativo da UF
    municipios[2]["regiao-imediata"] = {"regiao-intermediaria": {"UF": {"sigla": "RJ", "regiao": {"nome": "Sudeste"}}}}
    (pasta / "municipios.json").write_text(json.dumps(municipios, ensure_ascii=False), encoding="utf-8")
    cab = {"NC": "Nível Territorial (Código)", "V": "Valor", "D1C": "Município (Código)",
           "D1N": "Município", "D4N": "Idade"}
    linhas = [cab]
    for cod, nome, uf, _ in MUNICIPIOS:
        if uf != "SP":
            continue
        idades = {i: random.randint(1500, 2500) for i in range(0, 20)}
        rotulos = {"Total": sum(idades.values()) + 5000, "Menos de 1 mês": 10, "2 meses": 12}
        for ini in (0, 5, 10, 15):
            rotulos[f"{ini} a {ini + 4} anos"] = sum(idades[i] for i in range(ini, ini + 5))
        for i, v in idades.items():
            rotulos["Menos de 1 ano" if i == 0 else f"{i} ano" + ("s" if i > 1 else "")] = v
        for rot, v in rotulos.items():
            linhas.append({"NC": "6", "V": str(v), "D1C": str(cod), "D1N": f"{nome} ({uf})", "D4N": rot})
    (pasta / "populacao_35.json").write_text(json.dumps(linhas, ensure_ascii=False), encoding="utf-8")


def gerar(dados: Path, semente: int = 42):
    cfg = carregar(dados=dados)
    if cfg.usa_dados_reais:
        raise SystemExit(f"Recusado: {dados} é a pasta dos dados reais.")
    random.seed(semente)
    for f in ("F1", "F2", "F3", "F4"):
        (cfg.arquivos / f).mkdir(parents=True, exist_ok=True)
    f1(cfg, cfg.arquivos / "F1"); f2(cfg, cfg.arquivos / "F2"); f3(cfg, cfg.arquivos / "F3"); f4(cfg.arquivos / "F4")
    return cfg.arquivos


if __name__ == "__main__":
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "dados"
    print("Dados sintéticos em", gerar(pasta))
