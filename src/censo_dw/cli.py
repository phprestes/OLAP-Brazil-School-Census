"""python -m censo_dw <passo>: um passo do pipeline, como em src/pipeline/."""
import argparse
import logging
import sys

from censo_dw.config import carregar
from censo_dw.log import log

PASSOS = ["extrair", "bronze", "silver", "gold", "banco", "carregar", "validar", "consultas", "painel",
          "tudo"]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m censo_dw", description=__doc__)
    p.add_argument("passo", choices=PASSOS)
    p.add_argument("--anos", help="ex.: 2024 ou 2022-2025 (padrão: config/pipeline.yaml)")
    p.add_argument("--data", help="pasta das camadas de dados (padrão: data/)")
    p.add_argument("--banco", help="nome do banco (padrão: config/pipeline.yaml)")
    p.add_argument("--fontes", default="f1,f2,f3,f4", help="extrair/bronze: lista de fontes")
    p.add_argument("--forcar", action="store_true", help="bronze: reconverte tudo")
    p.add_argument("--resultados", help="consultas: pasta dos CSVs")
    p.add_argument("--figuras", help="consultas: pasta dos PNGs")
    p.add_argument("--painel", help="painel: arquivo HTML (padrão: <resultados>/painel.html)")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    cfg = carregar(anos=a.anos, dados=a.data)
    nome_banco = a.banco or cfg.banco
    fontes = [f.strip().lower() for f in a.fontes.split(",") if f.strip()]
    passos = PASSOS[:-1] if a.passo == "tudo" else [a.passo]

    spark = None
    try:
        for passo in passos:
            log.info("== %s", passo)
            if passo == "extrair":
                from censo_dw.c01_bronze import extracao_ibge as ibge
                from censo_dw.c01_bronze import extracao_inep as inep
                from censo_dw.utils.http import Cliente
                cliente = Cliente(cfg)
                extrair = {"f1": inep.extrair_f1, "f2": inep.extrair_f2, "f3": inep.extrair_f3,
                           "f4": ibge.extrair_f4}
                for f in fontes:
                    extrair[f](cfg, cliente)
            elif passo in ("bronze", "silver", "gold"):
                from censo_dw import c02_silver, c03_gold
                from censo_dw import spark as sessao
                from censo_dw.c01_bronze import ingestao
                spark = spark or sessao.iniciar(cfg, "censo_dw")
                if passo == "bronze":
                    ingestao.executar(cfg, spark, fontes, a.forcar)
                else:
                    {"silver": c02_silver, "gold": c03_gold}[passo].executar(cfg, spark)
            elif passo == "banco":
                from censo_dw.utils import banco
                from censo_dw.config import SQL
                banco.criar(nome_banco)
                banco.executar_arquivo(nome_banco, SQL / "01_criar_tabelas.sql")
            elif passo == "carregar":
                from censo_dw.c04_serving import carga
                carga.executar(cfg, nome_banco)
            elif passo == "validar":
                from censo_dw.c05_qualidade import validacao
                if validacao.executar(nome_banco):
                    log.error("validação encontrou problemas")
                    return 1
            elif passo == "consultas":
                from pathlib import Path

                from censo_dw.c04_serving import consultas
                consultas.executar(nome_banco, Path(a.resultados) if a.resultados else cfg.resultados,
                                 Path(a.figuras) if a.figuras else cfg.figuras)
            elif passo == "painel":
                from pathlib import Path

                from censo_dw.c04_serving import painel
                pasta = Path(a.resultados) if a.resultados else cfg.resultados
                painel.executar(pasta, Path(a.painel) if a.painel else pasta / "painel.html")
    finally:
        if spark is not None:
            spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
