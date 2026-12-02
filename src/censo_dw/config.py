"""Leitura de config/pipeline.yaml, com período e pasta de dados sobrescrevíveis."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]   # src/censo_dw/config.py -> raiz
ARQUIVO_PADRAO = RAIZ / "config" / "pipeline.yaml"
SQL = RAIZ / "src" / "sql"
FAIXAS_ESCOLARES = ("0-3", "4-5", "6-10", "11-14", "15-17")


def _caminho(p) -> Path:
    p = Path(p)
    return (p if p.is_absolute() else RAIZ / p).resolve()


def _anos(valor) -> list[int]:
    if isinstance(valor, str):
        ini, _, fim = valor.partition("-")
        valor = [int(ini), int(fim or ini)]
    ini, fim = valor
    return list(range(int(ini), int(fim) + 1))


def _pares(mapa: dict) -> dict:
    return {k: tuple(v) for k, v in mapa.items()}


@dataclass
class Config:
    bruto: dict
    anos: list[int]
    dados: Path
    ufs: list[int]
    municipios: list[int]
    datas_referencia_censo: dict[int, date] = field(default_factory=dict)

    # ---------------------------------------------------------- pastas
    @property
    def arquivos(self) -> Path:
        """Bronze: arquivos baixados, como publicados (E1)."""
        return self.dados / "01_bronze" / "arquivos"

    @property
    def bronze(self) -> Path:
        """Bronze: cópia fiel em Parquet, tudo como texto (E2)."""
        return self.dados / "01_bronze" / "tabelas"

    @property
    def silver(self) -> Path:
        """Silver: tabelas limpas, integradas e despivotadas (T1–T3)."""
        return self.dados / "02_silver"

    @property
    def gold(self) -> Path:
        """Gold: dimensões e fatos com chaves artificiais (T4–T5)."""
        return self.dados / "03_gold" / "parquet"

    @property
    def gold_csv(self) -> Path:
        """Gold exportado para o \\copy do PostgreSQL (C1)."""
        return self.dados / "03_gold" / "csv"

    @property
    def usa_dados_reais(self) -> bool:
        return self.dados == _caminho(self.bruto["pastas"]["dados"])

    @property
    def resultados(self) -> Path:
        return _caminho(self.bruto["pastas"]["resultados"])

    @property
    def figuras(self) -> Path:
        return _caminho(self.bruto["pastas"]["figuras"])

    @property
    def banco(self) -> str:
        return self.bruto["banco"]["nome"]

    # ---------------------------------------------------------- fontes
    @property
    def f1(self) -> dict:
        return self.bruto["fontes"]["f1"]

    @property
    def f2(self) -> dict:
        return self.bruto["fontes"]["f2"]

    @property
    def f3(self) -> dict:
        return self.bruto["fontes"]["f3"]

    @property
    def f4(self) -> dict:
        return self.bruto["fontes"]["f4"]

    def url_f1(self, ano: int) -> str:
        return self.f1.get("url_por_ano", {}).get(ano) or self.f1["url"].format(ano=ano)

    def url_f2(self, tipo: str, ano: int) -> str | None:
        """URL do indicador no ano, ou None se o indicador ainda não existia."""
        fonte = self.f2[tipo]
        if ano < fonte.get("primeiro_ano", 0):
            return None
        modelo = fonte.get("url_por_ano", {}).get(ano) or fonte["url"]
        return modelo.format(base=self.f2["base"], ano=ano)

    @property
    def data_censo_demografico(self) -> date:
        d = self.f4["data_referencia"]
        return d if isinstance(d, date) else date.fromisoformat(str(d))

    # ---------------------------------------------------------- de-paras
    @property
    def etapas_f1(self) -> dict[str, str]:
        return self.bruto["etapas_f1"]

    @property
    def totais_nivel_f1(self) -> dict[str, str]:
        return self.bruto["totais_nivel_f1"]

    @property
    def rendimento(self) -> dict[str, tuple]:
        return _pares(self.bruto["rendimento"])

    @property
    def distorcao(self) -> dict[str, tuple]:
        return _pares(self.bruto["distorcao"])

    @property
    def etapas_afd(self) -> dict[str, str]:
        return self.bruto["etapas_afd"]

    @property
    def colunas_escola(self) -> list[str]:
        return self.bruto["escola"]["colunas"]

    @property
    def dependencia(self) -> dict[int, str]:
        return self.bruto["escola"]["dependencia"]

    @property
    def zona(self) -> dict[int, str]:
        return self.bruto["escola"]["zona"]

    @property
    def infraestrutura(self) -> dict[str, str]:
        return self.bruto["infraestrutura"]

    @property
    def medidas_infraestrutura(self) -> dict[str, str]:
        return self.bruto["medidas_infraestrutura"]

    @property
    def etapas(self) -> list[tuple]:
        return [tuple(e) for e in self.bruto["etapas"]]

    @property
    def grupos_adequacao(self) -> dict[int, str]:
        return self.bruto["grupos_adequacao"]

    @property
    def idade_maxima(self) -> int:
        return self.bruto["idade_maxima"]

    @property
    def nulos(self) -> list[str]:
        return self.bruto["nulos"]

    @property
    def codigos_nulos(self) -> list[int]:
        return self.bruto["codigos_nulos"]

    # ---------------------------------------------------------- regras
    def data_referencia_censo(self, ano: int) -> date:
        """Data informada no Leia-me ou, na falta, a última quarta-feira de maio."""
        if ano in self.datas_referencia_censo:
            return self.datas_referencia_censo[ano]
        d = date(ano, 5, 31)
        while d.weekday() != 2:
            d -= timedelta(days=1)
        return d

    def fase(self, ano: int) -> str:
        for nome, ultimo in self.bruto["fases"].items():
            if ano <= ultimo:
                return nome
        raise ValueError(ano)

    @staticmethod
    def faixa_escolar(idade: int) -> str:
        for faixa in FAIXAS_ESCOLARES:
            ini, fim = map(int, faixa.split("-"))
            if ini <= idade <= fim:
                return faixa
        raise ValueError(idade)


def carregar(arquivo=ARQUIVO_PADRAO, anos=None, dados=None, ufs=None, municipios=None) -> Config:
    bruto = yaml.safe_load(Path(arquivo).read_text(encoding="utf-8"))
    recorte = bruto["recorte"]
    datas = {int(a): (d if isinstance(d, date) else date.fromisoformat(str(d)))
             for a, d in (bruto.get("datas_referencia_censo") or {}).items()}
    return Config(
        bruto=bruto,
        anos=_anos(anos if anos is not None else bruto["periodo"]["anos"]),
        dados=_caminho(dados if dados is not None else bruto["pastas"]["dados"]),
        ufs=list(ufs if ufs is not None else recorte.get("ufs") or []),
        municipios=list(municipios if municipios is not None else recorte.get("municipios") or []),
        datas_referencia_censo=datas,
    )
