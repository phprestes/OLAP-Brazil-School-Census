"""Catálogo do cubo: a lista fechada de estrelas, atributos e medidas que o explorador aceita.

Agregação e grão em docs/02-modelagem.md; regras do explorador em docs/05-consultas.md.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Atributo:
    id: str
    rotulo: str
    dimensao: str
    expr: str
    ordem: str | None = None


@dataclass(frozen=True)
class Medida:
    id: str
    rotulo: str
    estrela: int
    coluna: str
    peso: str | None = None
    fixar: tuple[str, ...] = ()
    casas: int = 0
    soma_anos: bool = False


@dataclass(frozen=True)
class Estrela:
    id: int
    fato: str
    rotulo: str
    dimensoes: tuple[str, ...]
    peso_atendimento: bool = False


ESTRELAS = {e.id: e for e in [
    Estrela(1, "atendimentoEscolar", "Atendimento escolar",
            ("tempo", "escola", "localizacao", "etapa", "infraestrutura")),
    Estrela(2, "desempenhoEscolar", "Desempenho (IDEB)",
            ("tempo", "escola", "localizacao", "etapa", "infraestrutura"), peso_atendimento=True),
    Estrela(3, "formacaoDocente", "Formação docente",
            ("tempo", "escola", "localizacao", "etapa", "grupoAdequacao"), peso_atendimento=True),
    Estrela(4, "populacao", "População", ("tempo", "localizacao", "faixaEtaria")),
    Estrela(5, "infraestruturaEscola", "Infraestrutura da escola",
            ("tempo", "escola", "localizacao", "infraestrutura")),
]}


def _indicador(coluna: str, rotulo: str) -> Atributo:
    # NULL no indicador é "não informado" (dimensão bugiganga)
    return Atributo(f"infraestrutura.{coluna}", rotulo, "infraestrutura",
                    f"CASE infraestrutura.{coluna} WHEN TRUE THEN 'Sim' WHEN FALSE THEN 'Não' "
                    "ELSE 'Não informado' END")


ATRIBUTOS = {a.id: a for a in [
    Atributo("tempo.fase", "Fase", "tempo", "tempo.fase", "MIN(tempo.ano)"),
    Atributo("tempo.ano", "Ano", "tempo", "tempo.ano::text", "MIN(tempo.ano)"),
    Atributo("escola.esfera", "Esfera", "escola", "escola.esfera"),
    Atributo("escola.dependencia", "Rede", "escola", "escola.dependencia",
             "MIN(CASE escola.dependencia WHEN 'Estadual' THEN 1 WHEN 'Municipal' THEN 2 "
             "WHEN 'Privada' THEN 3 WHEN 'Federal' THEN 4 END)"),
    Atributo("escola.zona", "Zona", "escola", "escola.zona"),
    Atributo("localizacao.regiao", "Região", "localizacao", "localizacao.regiao"),
    Atributo("localizacao.uf", "UF", "localizacao", "localizacao.uf"),
    # com a UF, municípios homônimos de UFs diferentes não se misturam
    Atributo("localizacao.municipio", "Município", "localizacao",
             "localizacao.municipio || ' (' || localizacao.uf || ')'"),
    Atributo("etapa.nivel", "Nível", "etapa", "etapa.nivel", "MIN(etapa.chaveEtapa)"),
    Atributo("etapa.etapaDetalhada", "Etapa", "etapa", "etapa.etapaDetalhada", "MIN(etapa.chaveEtapa)"),
    _indicador("temBiblioteca", "Tem biblioteca"),
    _indicador("temLabCiencias", "Tem laboratório de ciências"),
    _indicador("temLabInformatica", "Tem laboratório de informática"),
    _indicador("temQuadra", "Tem quadra"),
    _indicador("temInternet", "Tem internet"),
    _indicador("temBandaLarga", "Tem banda larga"),
    _indicador("temAlimentacao", "Tem alimentação"),
    _indicador("temAguaRedePublica", "Tem água da rede pública"),
    _indicador("temEnergiaRedePublica", "Tem energia da rede pública"),
    _indicador("temEsgotoRedePublica", "Tem esgoto da rede pública"),
    Atributo("grupoAdequacao.grupo", "Grupo de adequação", "grupoAdequacao",
             "'Grupo ' || grupoAdequacao.grupo", "MIN(grupoAdequacao.grupo)"),
    Atributo("faixaEtaria.faixaEscolar", "Faixa escolar", "faixaEtaria", "faixaEtaria.faixaEscolar",
             "MIN(faixaEtaria.idade)"),
    Atributo("faixaEtaria.idade", "Idade", "faixaEtaria", "faixaEtaria.idade::text", "MIN(faixaEtaria.idade)"),
]}

FILHO = {
    "localizacao.regiao": "localizacao.uf",
    "localizacao.uf": "localizacao.municipio",
    "etapa.nivel": "etapa.etapaDetalhada",
    "escola.esfera": "escola.dependencia",
    "tempo.fase": "tempo.ano",
    "faixaEtaria.faixaEscolar": "faixaEtaria.idade",
}
PAI = {filho: pai for pai, filho in FILHO.items()}

_TAXAS = [("taxaAprovacao", "Taxa de aprovação (%)"), ("taxaReprovacao", "Taxa de reprovação (%)"),
          ("taxaAbandono", "Taxa de abandono (%)"), ("taxaDistorcao", "Distorção idade-série (%)")]
_NOTAS = [("ideb", "IDEB", 2), ("notaMatematica", "Nota de matemática", 2),
          ("notaPortugues", "Nota de português", 2), ("notaPadronizada", "Nota padronizada", 2),
          ("indicadorRendimento", "Indicador de rendimento", 3)]
_ESTOQUES = [("qtSalasUtilizadas", "Salas utilizadas"), ("qtEquipDvd", "Aparelhos de DVD"),
             ("qtEquipSom", "Aparelhos de som"), ("qtEquipTv", "Televisores"),
             ("qtEquipMultimidia", "Equipamentos multimídia")]

MEDIDAS = {m.id: m for m in [
    Medida("qtMatriculas", "Matrículas", 1, "qtMatriculas", soma_anos=True),
    Medida("qtTurmas", "Turmas", 1, "qtTurmas", soma_anos=True),
    Medida("qtDocentes", "Vínculos docentes", 1, "qtDocentes", fixar=("etapa.etapaDetalhada", "tempo.ano")),
    *[Medida(c, r, 1, c, peso="f.qtMatriculas", casas=1) for c, r in _TAXAS],
    *[Medida(c, r, 2, c, peso="p.qtMatriculas", casas=k) for c, r, k in _NOTAS],
    Medida("pcDocencias", "Docências no grupo (%)", 3, "pcDocencias", peso="p.qtTurmas",
           fixar=("grupoAdequacao.grupo",), casas=1),
    Medida("qtPessoas", "Pessoas", 4, "qtPessoas", fixar=("tempo.ano",)),
    *[Medida(c, r, 5, c, fixar=("tempo.ano",)) for c, r in _ESTOQUES],
]}


def atributos(estrela: int) -> list[Atributo]:
    dims = ESTRELAS[estrela].dimensoes
    return [a for a in ATRIBUTOS.values() if a.dimensao in dims]


def medidas(estrela: int) -> list[Medida]:
    return [m for m in MEDIDAS.values() if m.estrela == estrela]


def chave(dimensao: str) -> str:
    return "chave" + dimensao[0].upper() + dimensao[1:]
