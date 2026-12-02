"""Configuração do app, lida de variáveis de ambiente (o container não lê config/pipeline.yaml)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    conninfo: str
    municipio_padrao: int


def carregar() -> Config:
    return Config(conninfo=os.environ.get("PAINEL_BANCO", "dbname=censo_dw"),
                  municipio_padrao=int(os.environ.get("PAINEL_MUNICIPIO", "3548906")))
