"""Formatação pt-BR dos números e das listas dos títulos."""


def numero(valor, casas: int = 0) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def porcentagem(valor, casas: int = 0) -> str:
    return f"{numero(valor, casas)}%"


def lista(itens: list[str]) -> str:
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]


def minusculo(nome: str) -> str:
    return nome if nome.startswith("EJA") else nome[0].lower() + nome[1:]
