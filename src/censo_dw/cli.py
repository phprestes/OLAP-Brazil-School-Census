"""CLI: python -m censo_dw <passo> [opções]. Passos na ordem do pipeline (scripts pipeline/01_ a 07_)."""
import argparse
import logging
import sys

from censo_dw.config import carregar
from censo_dw.log import log

PASSOS = ["extrair", "bronze", "silver", "gold", "banco", "carregar", "validar", "consultas", "tudo"]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m censo_dw", description=__doc__)
    p.add_argument("passo", choices=PASSOS)
    p.add_argument("--anos", help="ex.: 2024 ou 2022-2025 (padrão: config/pipeline.yaml)")
    p.add_argument("--dados", help="pasta de dados (padrão: dados/)")
    p.add_argument("--banco", help="nome do banco (padrão: config/pipeline.yaml)")
    p.add_argument("--fontes", default="f1,f2,f3,f4", help="extrair/bronze: lista de fontes")
    p.add_argument("--forcar", action="store_true", help="bronze: reconverte tudo")
    p.add_argument("--resultados", help="consultas: pasta dos CSVs")
    p.add_argument("--figuras", help="consultas: pasta dos PNGs")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    cfg = carregar(anos=a.anos, dados=a.dados)
    nome_banco = a.banco or cfg.banco
    fontes = [f.strip().lower() for f in a.fontes.split(",") if f.strip()]
    passos = PASSOS[:-1] if a.passo == "tudo" else [a.passo]

    spark = None
    try:
        for passo in passos:
            log.info("== %s", passo)
            if passo == "extrair":
                from censo_dw.bronze import extracao_ibge as ibge
                from censo_dw.bronze import extracao_inep as inep
                from censo_dw.comum.http import Cliente
                cliente = Cliente(cfg)
                extrair = {"f1": inep.extrair_f1, "f2": inep.extrair_f2, "f3": inep.extrair_f3,
                           "f4": ibge.extrair_f4}
                for f in fontes:
                    extrair[f](cfg, cliente)
            elif passo in ("bronze", "silver", "gold"):
                from censo_dw import gold, silver
                from censo_dw import spark as sessao
                from censo_dw.bronze import ingestao
                spark = spark or sessao.iniciar(cfg, "censo_dw")
                if passo == "bronze":
                    ingestao.executar(cfg, spark, fontes, a.forcar)
                else:
                    {"silver": silver, "gold": gold}[passo].executar(cfg, spark)
            elif passo == "banco":
                from censo_dw.comum import banco
                from censo_dw.config import RAIZ
                banco.criar(nome_banco)
                banco.executar_arquivo(nome_banco, RAIZ / "sql" / "01_criar_tabelas.sql")
            elif passo == "carregar":
                from censo_dw.serving import carga
                carga.executar(cfg, nome_banco)
            elif passo == "validar":
                from censo_dw.qualidade import validacao
                if validacao.executar(nome_banco):
                    log.error("validação encontrou problemas")
                    return 1
            elif passo == "consultas":
                from pathlib import Path

                from censo_dw.serving import consultas
                consultas.executar(nome_banco, Path(a.resultados) if a.resultados else cfg.resultados,
                                 Path(a.figuras) if a.figuras else cfg.figuras)
    finally:
        if spark is not None:
            spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
