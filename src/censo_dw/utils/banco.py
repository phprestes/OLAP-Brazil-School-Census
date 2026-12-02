"""Acesso ao PostgreSQL pelo cliente psql (sem driver Python)."""
import io
import os
import re
import subprocess
from pathlib import Path

import pandas as pd


def blocos(arquivo: Path, padrao: str) -> list[tuple[tuple, str]]:
    """Separa um arquivo SQL em blocos pelo comentário rotulado; devolve (grupos, sql)."""
    texto = "\n" + Path(arquivo).read_text(encoding="utf-8")
    partes = re.split(r"\n-- " + padrao + r"[^\n]*", texto)
    n = re.compile(padrao).groups
    saida = []
    for i in range(1, len(partes), n + 1):
        corpo = partes[i + n]
        sql = "\n".join(l for l in corpo.splitlines() if not l.strip().startswith("--"))
        saida.append((tuple(partes[i:i + n]), sql.strip().rstrip(";").strip()))
    return saida


def cabecalho(arquivo: Path, padrao: str) -> str:
    """Os meta-comandos do psql antes do primeiro bloco (por exemplo, os \\set dos padrões)."""
    antes = re.split(r"\n-- " + padrao, "\n" + Path(arquivo).read_text(encoding="utf-8"))[0]
    return "\n".join(l.strip() for l in antes.splitlines() if l.strip().startswith("\\"))


def _base(banco: str) -> list[str]:
    return ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", banco]


def consultar(banco: str, sql: str) -> pd.DataFrame:
    # pela entrada padrão, e não por -c, para o psql interpolar as variáveis (:ano, :'uf')
    r = subprocess.run(_base(banco) + ["--csv", "-f", "-"], input=sql.rstrip().rstrip(";") + ";\n",
                       capture_output=True, text=True,
                       check=True, env={**os.environ, "PGCLIENTENCODING": "UTF8"})
    return pd.read_csv(io.StringIO(r.stdout)) if r.stdout.strip() else pd.DataFrame()


def tem_tabela(banco: str, tabela: str) -> bool:
    r = subprocess.run(_base(banco) + ["-At", "-c", f"SELECT to_regclass('{tabela}') IS NOT NULL"],
                       capture_output=True, text=True, check=True)
    return r.stdout.strip() == "t"


def executar_arquivo(banco: str, arquivo: Path, pasta: Path | None = None):
    subprocess.run(_base(banco) + ["-f", str(Path(arquivo).resolve())], check=True, cwd=pasta,
                   env={**os.environ, "PGCLIENTENCODING": "UTF8"})


def _nome_valido(banco: str) -> str:
    if not re.fullmatch(r"\w+", banco):
        raise ValueError(f"nome de banco inválido: {banco!r}")
    return banco


def existe(banco: str) -> bool:
    _nome_valido(banco)
    r = subprocess.run(["psql", "-X", "-At", "-d", "postgres", "-c",
                        f"SELECT 1 FROM pg_database WHERE datname = '{banco}'"],
                       capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "1"


def criar(banco: str):
    if not existe(banco):
        subprocess.run(["createdb", _nome_valido(banco)], check=True)
