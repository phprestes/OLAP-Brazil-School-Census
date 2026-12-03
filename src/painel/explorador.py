"""Explorador do cubo: consulta livre sobre uma estrela, com as regras de agregação do modelo.

Regras e limites em docs/05-consultas.md, "Explorador do cubo".
"""
from dataclasses import asdict, dataclass, field

from painel.cubo import ATRIBUTOS, ESTRELAS, MEDIDAS, Atributo, atributos, chave


class ForaDoCatalogo(ValueError):
    """Estado que o catálogo não aceita; nada é executado."""


class Recusada(ValueError):
    """Agregação que o modelo proíbe; a mensagem diz como resolver."""


@dataclass
class Consulta:
    estrela: int
    medida: str
    linhas: str
    colunas: str | None = None
    filtros: dict[str, list[str]] = field(default_factory=dict)

    def como_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def de_dict(cls, d: dict) -> "Consulta":
        return cls(d["estrela"], d["medida"], d["linhas"], d.get("colunas"),
                   {k: list(v) for k, v in (d.get("filtros") or {}).items()})


# como explicar cada atributo que uma medida exige fixo
_FIXAR = {
    "etapa.etapaDetalhada": ("etapas", "a etapa", "uma etapa"),
    "tempo.ano": ("anos", "o ano", "um ano"),
    "grupoAdequacao.grupo": ("grupos de adequação", "o grupo", "um grupo"),
}


def fixos(c: Consulta) -> set[str]:
    eixos = {c.linhas, *([c.colunas] if c.colunas else [])}
    return eixos | {a for a, v in c.filtros.items() if len(v) == 1}


def _atributo(estrela: int, aid) -> Atributo:
    if not isinstance(aid, str) or aid not in ATRIBUTOS or ATRIBUTOS[aid].dimensao not in ESTRELAS[estrela].dimensoes:
        raise ForaDoCatalogo(f"atributo fora da estrela {estrela}: {aid!r}")
    return ATRIBUTOS[aid]


def _validar(c: Consulta):
    if not isinstance(c.estrela, int) or c.estrela not in ESTRELAS:
        raise ForaDoCatalogo(f"estrela desconhecida: {c.estrela!r}")
    if not isinstance(c.medida, str) or c.medida not in MEDIDAS or MEDIDAS[c.medida].estrela != c.estrela:
        raise ForaDoCatalogo(f"medida fora da estrela {c.estrela}: {c.medida!r}")
    _atributo(c.estrela, c.linhas)
    if c.colunas is not None:
        _atributo(c.estrela, c.colunas)
        if c.colunas == c.linhas:
            raise ForaDoCatalogo("linhas e colunas iguais")
    if not isinstance(c.filtros, dict):
        raise ForaDoCatalogo("filtros inválidos")
    for aid, valores in c.filtros.items():
        _atributo(c.estrela, aid)
        if not isinstance(valores, list) or not valores or not all(isinstance(v, str) for v in valores):
            raise ForaDoCatalogo(f"valores inválidos no filtro {aid}")
    m = MEDIDAS[c.medida]
    for aid in m.fixar:
        if aid not in fixos(c):
            plural, artigo, um = _FIXAR[aid]
            raise Recusada(f"{m.rotulo} não se agrega entre {plural}: ponha {artigo} nas linhas ou nas "
                           f"colunas, ou filtre {um} só.")


def _de(estrela: int, dims: set[str]) -> str:
    e = ESTRELAS[estrela]
    partes = [f"FROM {e.fato} f"]
    partes += [f"JOIN {d} ON {d}.{chave(d)} = f.{chave(d)}" for d in e.dimensoes if d in dims]
    if e.peso_atendimento:
        # peso das médias das estrelas 2 e 3: a linha de atendimento da mesma escola, etapa e ano
        partes.append("JOIN atendimentoEscolar p ON p.chaveTempo = f.chaveTempo "
                      "AND p.chaveEscola = f.chaveEscola AND p.chaveEtapa = f.chaveEtapa")
    return "\n".join(partes)


def _agregacao(medida: str) -> str:
    m = MEDIDAS[medida]
    x = f"f.{m.coluna}"
    if m.peso is None:
        return f"SUM({x})"
    so = f"FILTER (WHERE {x} IS NOT NULL AND {m.peso} IS NOT NULL)"
    return f"SUM({x} * {m.peso}) {so} / NULLIF(SUM({m.peso}) {so}, 0)"


def gerar_sql(c: Consulta) -> tuple[str, dict]:
    _validar(c)
    lin = ATRIBUTOS[c.linhas]
    col = ATRIBUTOS[c.colunas] if c.colunas else None
    usados = [lin, *([col] if col else []), *(ATRIBUTOS[a] for a in c.filtros)]
    onde, params = [], {}
    for i, (aid, valores) in enumerate(c.filtros.items()):
        onde.append(f"({ATRIBUTOS[aid].expr})::text = ANY(%(f{i})s)")
        params[f"f{i}"] = list(valores)
    grupos = f"({lin.expr}" + (f", {col.expr})" if col else ")")
    sql = "\n".join([
        f"SELECT {lin.expr} AS linha, {col.expr if col else 'NULL'} AS coluna,",
        f"       GROUPING({lin.expr}) AS g_linha, {f'GROUPING({col.expr})' if col else '1'} AS g_coluna,",
        f"       {_agregacao(c.medida)} AS valor,",
        f"       {lin.ordem or 'NULL'} AS o_linha, {(col.ordem if col else None) or 'NULL'} AS o_coluna",
        _de(c.estrela, {a.dimensao for a in usados}),
        *(["WHERE " + "\n  AND ".join(onde)] if onde else []),
        f"GROUP BY CUBE {grupos}",
    ])
    return sql, params


def sql_valores(estrela: int, atributo: str) -> str:
    if estrela not in ESTRELAS:
        raise ForaDoCatalogo(f"estrela desconhecida: {estrela!r}")
    a = _atributo(estrela, atributo)
    return "\n".join([f"SELECT ({a.expr})::text AS valor", _de(estrela, {a.dimensao}),
                      f"GROUP BY {a.expr}", f"ORDER BY {a.ordem or 'MIN(' + a.expr + ')'}, 1"])
