"""Explorador do cubo: consulta livre sobre uma estrela, com as regras de agregação do modelo.

Regras e limites em docs/05-consultas.md, "Explorador do cubo".
"""
from dataclasses import asdict, dataclass, field, replace

from painel.cubo import ATRIBUTOS, ESTRELAS, FILHO, MEDIDAS, PAI, Atributo, atributos, chave, medidas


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


def inicial(ano: int) -> Consulta:
    return Consulta(1, "qtMatriculas", "etapa.nivel", "escola.dependencia", {"tempo.ano": [str(ano)]})


def _na_estrela(estrela: int, aid: str | None) -> bool:
    return aid in ATRIBUTOS and ATRIBUTOS[aid].dimensao in ESTRELAS[estrela].dimensoes


def aplicar(c: Consulta, evento: str, valor=None) -> Consulta:
    """O estado depois de uma ação do usuário; nunca altera c."""
    filtros = {k: list(v) for k, v in c.filtros.items()}
    if evento == "estrela":
        linhas = c.linhas if _na_estrela(valor, c.linhas) else atributos(valor)[0].id
        colunas = c.colunas if _na_estrela(valor, c.colunas) and c.colunas != linhas else None
        return Consulta(valor, medidas(valor)[0].id, linhas, colunas,
                        {k: v for k, v in filtros.items() if _na_estrela(valor, k)})
    if evento == "medida":
        return replace(c, medida=valor, filtros=filtros)
    if evento == "linhas":
        return replace(c, linhas=valor, colunas=None if valor == c.colunas else c.colunas, filtros=filtros)
    if evento == "colunas":
        return c if valor == c.linhas else replace(c, colunas=valor, filtros=filtros)
    if evento == "girar":
        return c if c.colunas is None else replace(c, linhas=c.colunas, colunas=c.linhas, filtros=filtros)
    if evento == "descer":
        filho = FILHO.get(c.linhas)
        if filho is None or not _na_estrela(c.estrela, filho) or filho == c.colunas:
            return c
        return replace(c, linhas=filho, filtros={**filtros, c.linhas: [str(valor)]})
    if evento == "subir":
        pai = PAI.get(c.linhas)
        if pai is None or pai == c.colunas:
            return c
        filtros.pop(pai, None)
        return replace(c, linhas=pai, filtros=filtros)
    if evento == "filtro":
        aid, valores = valor
        if valores:
            filtros[aid] = [str(v) for v in valores]
        else:
            filtros.pop(aid, None)
        return replace(c, filtros=filtros)
    if evento == "remover":
        filtros.pop(valor, None)
        return replace(c, filtros=filtros)
    return c


def operacao(antes: Consulta, depois: Consulta) -> str:
    """O nome da operação OLAP que leva de um estado ao outro."""
    if antes.estrela != depois.estrela:
        return "troca de estrela"
    if antes.medida != depois.medida:
        return "troca de medida"
    if (antes.linhas, antes.colunas) == (depois.colunas, depois.linhas):
        return "pivot"
    if depois.linhas == FILHO.get(antes.linhas) and antes.linhas in depois.filtros:
        return "drill-down"
    if depois.linhas == PAI.get(antes.linhas):
        return "roll-up"
    if (antes.linhas, antes.colunas) != (depois.linhas, depois.colunas):
        return "troca de eixo"
    mudou = [a for a in {*antes.filtros, *depois.filtros} if antes.filtros.get(a) != depois.filtros.get(a)]
    if not mudou:
        return ""
    if all(a not in depois.filtros for a in mudou):
        return "filtro removido"
    return "dice" if any(len(depois.filtros.get(a, [])) > 1 for a in mudou) else "slice"


def descrever(c: Consulta) -> str:
    m = MEDIDAS[c.medida]
    eixos = " × ".join(ATRIBUTOS[a].rotulo for a in [c.linhas, c.colunas] if a)
    texto = f"{m.rotulo} ({'soma' if m.peso is None else 'média ponderada'}) de {ESTRELAS[c.estrela].fato} por {eixos}"
    filtros = [f"{ATRIBUTOS[a].rotulo} = {v[0]}" if len(v) == 1 else f"{ATRIBUTOS[a].rotulo} em {', '.join(v)}"
               for a, v in c.filtros.items()]
    return texto + (", onde " + "; ".join(filtros) if filtros else "")
