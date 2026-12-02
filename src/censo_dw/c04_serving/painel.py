"""Painel HTML das consultas: um capítulo por consulta, com a conclusão no título."""
import json
from pathlib import Path

import pandas as pd

from censo_dw.log import log

MODELO = Path(__file__).with_name("painel_modelo.html")
ORDEM = ["Q1", "Q6", "Q4", "Q2", "Q5", "Q3", "Q7", "Q8"]
CORES_REDE = {"Estadual": "rede-1", "Municipal": "rede-2", "Privada": "rede-3", "Federal": "rede-4"}
MIN_ESCOLAS_Q8 = 10
SUJEITO_ETAPA = {"Creche": "A creche atende", "Pré-escola": "A pré-escola atende",
                 "Anos iniciais": "Os anos iniciais atendem", "Anos finais": "Os anos finais atendem",
                 "Ensino médio": "O ensino médio atende"}


def numero(valor, casas: int = 0) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def porcentagem(valor, casas: int = 0) -> str:
    return f"{numero(valor, casas)}%"


def _rede(nome: str) -> dict:
    return {"nome": nome, "cor": CORES_REDE.get(nome, "contexto")}


def _tabela(df: pd.DataFrame, colunas: dict) -> dict:
    """colunas: coluna do DataFrame -> (cabeçalho, casas decimais ou None para texto)."""
    linhas = []
    for _, r in df.iterrows():
        linha = []
        for col, (_, casas) in colunas.items():
            v = r[col]
            linha.append("–" if pd.isna(v) else (str(v) if casas is None else numero(v, casas)))
        linhas.append(linha)
    return {"colunas": [c for c, _ in colunas.values()], "linhas": linhas}


def _minusculo(nome: str) -> str:
    return nome if nome.startswith("EJA") else nome[0].lower() + nome[1:]


def _lista(itens: list[str]) -> str:
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]


def _faixa(faixa: str) -> str:
    return faixa.replace("-", " a ")


def _publico(faixa: str) -> str:
    fim = int(faixa.split("-")[1])
    return "crianças" if fim <= 10 else "adolescentes" if fim <= 14 else "jovens"


def _municipio(q1a: pd.DataFrame) -> str:
    nomes = [t for t in q1a["territorio"].unique() if t != "Total carregado" and len(t) > 2]
    return nomes[0] if nomes else "o município"


def retrato(r: dict) -> dict:
    q1a, q1b = r["Q1a"], r["Q1b"]
    mun, ano = _municipio(q1a), int(q1a["ano"].max())
    local = q1a[q1a["territorio"] == mun]
    total = local["matriculas"].sum()
    maior = local.loc[local["matriculas"].idxmax()]
    etapas = q1b.dropna(subset=["etapadetalhada"])
    uf = q1a[q1a["territorio"].str.len() == 2]
    indicadores = [{"rotulo": f"Matrículas em {mun}, {ano}", "valor": numero(total)}]
    for _, n in local.iterrows():
        par = uf[uf["nivel"] == n["nivel"]]
        detalhe = (f"{porcentagem(100 * par['matriculas'].iloc[0] / uf['matriculas'].sum())} na UF"
                   if len(par) else "")
        indicadores.append({"rotulo": n["nivel"], "valor": porcentagem(100 * n["matriculas"] / total),
                            "detalhe": detalhe})
    return {
        "titulo": (f"{mun} tem {numero(total)} matrículas na educação básica em {ano}, "
                   f"{porcentagem(100 * maior['matriculas'] / total)} delas no {maior['nivel'].lower()}"),
        "decisao": "Planejar vagas e turmas por etapa: onde a demanda se concentra hoje.",
        "graficos": [
            {"tipo": "indicadores", "itens": indicadores},
            {"tipo": "barras", "titulo": "Matrículas por etapa", "categorias": list(etapas["etapadetalhada"]),
             "valores": [float(v) for v in etapas["matriculas"]],
             "destaque": list(etapas["matriculas"] == etapas["matriculas"].max()), "casas": 0},
        ],
        "tabela": _tabela(etapas, {"nivel": ("Nível", None), "etapadetalhada": ("Etapa", None),
                                   "matriculas": ("Matrículas", 0)}),
        "nota": f"Q1, drill-down e roll-up: localizacao (município → UF) e etapa (nível → etapa). {ano}.",
    }


def vagas(r: dict) -> dict:
    q = r["Q6"]
    menor = q.loc[q["taxa_escolarizacao_bruta"].idxmin()]
    mun, ano = menor["municipio"], int(menor["ano"])
    sujeito = SUJEITO_ETAPA.get(menor["etapadetalhada"], f"{menor['etapadetalhada']} atende")
    return {
        "titulo": (f"{sujeito} {porcentagem(menor['taxa_escolarizacao_bruta'])} das "
                   f"{_publico(menor['faixa'])} de {_faixa(menor['faixa'])} anos em {mun}"),
        "subtitulo": "Abaixo de 100%, a cobertura é incompleta; acima, a etapa recebe alunos atrasados "
                     "ou de outros municípios.",
        "decisao": "Onde abrir vagas primeiro, e acompanhar as metas de atendimento do PNE.",
        "graficos": [{"tipo": "barras", "titulo": "Taxa de escolarização bruta (%)",
                      "categorias": list(q["etapadetalhada"]),
                      "valores": [float(v) for v in q["taxa_escolarizacao_bruta"]],
                      "destaque": [bool(v < 100) for v in q["taxa_escolarizacao_bruta"]],
                      "referencia": {"valor": 100, "rotulo": "100%"}, "casas": 1, "sufixo": "%"}],
        "tabela": _tabela(q, {"etapadetalhada": ("Etapa", None), "faixa": ("Idade", None),
                              "matriculas": ("Matrículas", 0), "pessoas": ("População", 0),
                              "taxa_escolarizacao_bruta": ("Taxa (%)", 1)}),
        "nota": f"Q6, drill-across: atendimentoEscolar × populacao por localizacao e ano. {ano}, "
                "ano do Censo Demográfico.",
    }


def quem_atende(r: dict) -> dict:
    q = r["Q4a"].fillna(0)
    redes = [c for c in ["municipal", "estadual", "federal", "privada"] if c in q.columns]
    dominante = {}
    for _, e in q.iterrows():
        dominante.setdefault(max(redes, key=lambda c: e[c]), []).append(_minusculo(e["etapadetalhada"]))
    partes = [f"{'A rede ' if i == 0 else 'a '}{rede}{' lidera em ' if i == 0 else ', em '}{_lista(etapas)}"
              for i, (rede, etapas) in enumerate(dominante.items())]
    graficos = [{"tipo": "empilhadas", "titulo": "Participação de cada rede nas matrículas (%)",
                 "categorias": list(q["etapadetalhada"]),
                 "series": [{**_rede(c.capitalize()),
                             "valores": [float(v) for v in 100 * q[c] / q[redes].sum(axis=1)]}
                            for c in redes]}]
    if "Q4b" in r and not r["Q4b"].empty:
        t = r["Q4b"].set_index("dependencia").dropna(axis=1, how="all")
        graficos.append({"tipo": "linhas", "titulo": "Matrículas nos anos finais por rede",
                         "paineis": [{"x": [int(a) for a in t.columns],
                                      "series": [{**_rede(rede), "valores": [float(v) for v in linha]}
                                                 for rede, linha in t.iterrows()]}]})
    return {
        "titulo": "; ".join(partes),
        "decisao": "Repartir responsabilidades entre município e estado, etapa por etapa.",
        "graficos": graficos,
        "tabela": _tabela(r["Q4a"], {"etapadetalhada": ("Etapa", None),
                                     **{c: (c.capitalize(), 0) for c in redes}}),
        "nota": f"Q4, pivot: as mesmas matrículas por etapa × rede e por rede × ano. "
                f"{int(r['Q4a']['ano'].max())}.",
    }


def fluxo(r: dict) -> dict:
    q = r["Q2"]
    ano = int(q["ano"].max())
    ultimo = q[q["ano"] == ano].pivot(index="dependencia", columns="nivel", values="abandono").dropna()
    redes = list(q[q["nivel"] == "Município"]["dependencia"].unique())
    diferenca = (ultimo["Município"] - ultimo["UF"]).sort_values(ascending=False)
    if len(diferenca) and diferenca.iloc[0] > 0:
        rede = diferenca.index[0]
        titulo = (f"Na rede {rede.lower()}, o abandono nos anos finais do município "
                  f"({porcentagem(ultimo.loc[rede, 'Município'], 1)}) supera o da UF "
                  f"({porcentagem(ultimo.loc[rede, 'UF'], 1)}) em {ano}")
    else:
        titulo = f"Em todas as redes, o abandono nos anos finais do município fica abaixo do da UF em {ano}"
    anos = sorted(q["ano"].unique())
    paineis = []
    for rede in redes:
        d = q[q["dependencia"] == rede].pivot(index="ano", columns="nivel", values="abandono").reindex(anos)
        paineis.append({"titulo": rede, "x": [int(a) for a in anos],
                        "series": [{"nome": "Município", "cor": "destaque",
                                    "valores": [None if pd.isna(v) else float(v) for v in d.get("Município", [])]},
                                   {"nome": "UF", "cor": "contexto",
                                    "valores": [None if pd.isna(v) else float(v) for v in d.get("UF", [])]}]})
    return {
        "titulo": titulo,
        "decisao": "Em que rede concentrar a busca ativa e o reforço para conter o abandono.",
        "graficos": [{"tipo": "linhas", "titulo": "Taxa de abandono nos anos finais (%)", "paineis": paineis,
                      "casas": 1, "sufixo": "%"}],
        "tabela": _tabela(q.sort_values(["dependencia", "ano", "nivel"]),
                          {"dependencia": ("Rede", None), "ano": ("Ano", None), "nivel": ("Nível", None),
                           "abandono": ("Abandono (%)", 2), "distorcao": ("Distorção (%)", 2)}),
        "nota": "Q2, roll-up: taxas das escolas agregadas ao município e à UF, média ponderada pelas matrículas.",
    }


def prioridades(r: dict) -> dict:
    q = r["Q5"].sort_values(["ideb", "taxaabandono"], ascending=[True, False])
    med_ideb, med_abandono = q["ideb"].median(), q["taxaabandono"].median()
    prioritaria = (q["ideb"] < med_ideb) & (q["taxaabandono"] > med_abandono)
    pontos = [{"x": float(e["ideb"]), "y": float(e["taxaabandono"]), "rotulo": e["nomeescola"],
               "destaque": bool(p),
               "detalhe": [f"Rede {e['dependencia'].lower()}",
                           f"Distorção {porcentagem(e['taxadistorcao'], 1)}",
                           f"{porcentagem(e['pc_fora_grupo1'])} das docências fora do grupo 1",
                           f"{numero(e['qtmatriculas'])} matrículas"]}
              for (_, e), p in zip(q.iterrows(), prioritaria)]
    return {
        "titulo": (f"{int(prioritaria.sum())} escolas de anos finais combinam IDEB abaixo da mediana "
                   f"({numero(med_ideb, 1)}) e abandono acima da mediana ({porcentagem(med_abandono, 1)})"),
        "decisao": "Quais escolas apoiar primeiro com reforço, formação continuada e busca ativa.",
        "graficos": [{"tipo": "dispersao", "titulo": "IDEB × taxa de abandono, por escola",
                      "eixoX": "IDEB", "eixoY": "Abandono (%)", "pontos": pontos,
                      "referencias": {"x": float(med_ideb), "y": float(med_abandono)}}],
        "tabela": _tabela(q, {"nomeescola": ("Escola", None), "dependencia": ("Rede", None),
                              "ideb": ("IDEB", 1), "taxaabandono": ("Abandono (%)", 1),
                              "taxadistorcao": ("Distorção (%)", 1),
                              "pc_fora_grupo1": ("Docências fora do grupo 1 (%)", 1)}),
        "nota": f"Q5, drill-across: atendimentoEscolar × desempenhoEscolar × formacaoDocente por escola, "
                f"etapa e ano. Edição {int(q['ano'].max())} do IDEB.",
    }


def turmas(r: dict) -> dict:
    q = r["Q3"]
    ano = int(q["ano"].max())
    ultimo = q[q["ano"] == ano].groupby("dependencia")["turmas"].sum().sort_values(ascending=False)
    anos = sorted(q["ano"].unique())
    paineis = []
    for etapa in q["etapadetalhada"].unique():
        d = q[q["etapadetalhada"] == etapa].pivot(index="ano", columns="dependencia", values="turmas").reindex(anos)
        paineis.append({"titulo": etapa, "x": [int(a) for a in anos],
                        "series": [{**_rede(rede), "valores": [None if pd.isna(v) else float(v) for v in d[rede]]}
                                   for rede in d.columns]})
    etapas = _lista([_minusculo(e) for e in q["etapadetalhada"].unique()])
    return {
        "titulo": (f"A rede {ultimo.index[0].lower()} mantém {numero(ultimo.iloc[0])} das "
                   f"{numero(ultimo.sum())} turmas de {etapas} em {ano}"),
        "decisao": "Quantos professores contratar e quantas turmas abrir em cada rede.",
        "graficos": [{"tipo": "linhas", "titulo": "Turmas por rede", "paineis": paineis, "casas": 0}],
        "tabela": _tabela(q.sort_values(["etapadetalhada", "dependencia", "ano"]),
                          {"etapadetalhada": ("Etapa", None), "dependencia": ("Rede", None), "ano": ("Ano", None),
                           "turmas": ("Turmas", 0), "vinculos_docentes": ("Vínculos docentes", 0)}),
        "nota": "Q3, slice and dice: um município, anos finais e médio, redes estadual e municipal.",
    }


def salas(r: dict) -> dict:
    q = r["Q7"]
    ano = int(q["ano"].max())
    maior = q.loc[q["turmas_por_sala"].idxmax()]
    equip = q.dropna(subset=["matriculas_por_multimidia"])

    def barras(df, coluna, titulo, casas):
        return {"tipo": "barras", "titulo": titulo, "categorias": list(df["dependencia"]),
                "valores": [float(v) for v in df[coluna]],
                "destaque": list(df[coluna] == df[coluna].max()), "casas": casas}
    sem_equip = sorted(set(q["dependencia"]) - set(equip["dependencia"]))
    return {
        "titulo": (f"A rede {maior['dependencia'].lower()} tem a maior ocupação das salas: "
                   f"{numero(maior['turmas_por_sala'], 2)} turmas por sala em {ano}"),
        "subtitulo": "Uma sala atende mais de um turno, por isso turmas por sala é a leitura principal.",
        "decisao": "Onde faltam salas e equipamentos multimídia, e em qual rede investir.",
        "graficos": [barras(q, "turmas_por_sala", "Turmas por sala utilizada", 2),
                     barras(equip, "matriculas_por_multimidia", "Matrículas por equipamento multimídia", 0)],
        "tabela": _tabela(q, {"dependencia": ("Rede", None), "turmas": ("Turmas", 0), "salas": ("Salas", 0),
                              "turmas_por_sala": ("Turmas por sala", 2), "multimidia": ("Equipamentos", 0),
                              "matriculas_por_multimidia": ("Matrículas por equipamento", 1)}),
        "nota": "Q7, drill-across: atendimentoEscolar × infraestruturaEscola por rede, tempo e localizacao."
                + (f" Sem equipamento multimídia informado: {', '.join(sem_equip)}." if sem_equip else ""),
    }


def infraestrutura(r: dict) -> dict:
    q = r["Q8"]
    ano = int(q["ano"].max())
    grafico = q[q["escolas_ideb"] >= MIN_ESCOLAS_Q8]
    perfis = sorted(grafico["perfil"].unique())
    redes = [rede for rede in CORES_REDE if rede in set(grafico["dependencia"])]

    def painel(coluna, titulo, casas, sufixo=""):
        d = grafico.pivot(index="perfil", columns="dependencia", values=coluna).reindex(perfis)
        return {"tipo": "agrupadas", "titulo": titulo, "categorias": perfis, "casas": casas, "sufixo": sufixo,
                "series": [{**_rede(rede), "valores": [None if pd.isna(v) else float(v) for v in d[rede]]}
                           for rede in redes]}
    titulo = f"IDEB e abandono nos anos finais por perfil de infraestrutura, {ano}"
    completo, nenhum = "com biblioteca / com banda larga", "sem biblioteca / sem banda larga"
    for rede in ["Municipal", "Estadual"]:
        d = grafico[grafico["dependencia"] == rede].set_index("perfil")
        if completo in d.index and nenhum in d.index:
            titulo = (f"Na rede {rede.lower()}, escolas com biblioteca e banda larga têm abandono de "
                      f"{porcentagem(d.loc[completo, 'abandono'], 1)}, contra "
                      f"{porcentagem(d.loc[nenhum, 'abandono'], 1)} nas que não têm nenhum dos dois")
            break
    return {
        "titulo": titulo,
        "subtitulo": "Comparação descritiva: o perfil acompanha o resultado, mas não prova a causa.",
        "decisao": "Onde investir em infraestrutura primeiro.",
        "graficos": [painel("ideb_medio", "IDEB médio", 2), painel("abandono", "Taxa de abandono (%)", 2, "%")],
        "tabela": _tabela(q, {"ano": ("Ano", None), "dependencia": ("Rede", None), "perfil": ("Perfil", None),
                              "escolas_ideb": ("Escolas", 0), "ideb_medio": ("IDEB médio", 2),
                              "abandono": ("Abandono (%)", 2)}),
        "nota": f"Q8, drill-across: atendimentoEscolar × desempenhoEscolar pela dimensão infraestrutura. "
                f"Perfis com menos de {MIN_ESCOLAS_Q8} escolas só na tabela.",
    }


CAPITULOS = {"Q1": (retrato, ["Q1a", "Q1b"]), "Q6": (vagas, ["Q6"]), "Q4": (quem_atende, ["Q4a"]),
             "Q2": (fluxo, ["Q2"]), "Q5": (prioridades, ["Q5"]), "Q3": (turmas, ["Q3"]),
             "Q7": (salas, ["Q7"]), "Q8": (infraestrutura, ["Q8"])}


def capitulos(resultados: dict[str, pd.DataFrame]) -> list[dict]:
    saida = []
    for cid in ORDEM:
        montar, precisa = CAPITULOS[cid]
        if any(resultados.get(n) is None or resultados[n].empty for n in precisa):
            log.warning("%s: sem resultado, capítulo omitido", cid)
            continue
        saida.append({"id": cid, "subtitulo": "", **montar(resultados)})
    return saida


def gerar(resultados: dict[str, pd.DataFrame], destino: Path) -> Path:
    # "<", ">" e "&" escapados impedem que um rótulo feche o <script> dos dados
    dados = (json.dumps(capitulos(resultados), ensure_ascii=False)
             .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(MODELO.read_text(encoding="utf-8").replace("__DADOS__", dados), encoding="utf-8")
    log.info("painel em %s", destino)
    return destino


def executar(pasta_resultados: Path, destino: Path) -> Path:
    resultados = {p.stem: pd.read_csv(p) for p in sorted(Path(pasta_resultados).glob("Q*.csv"))}
    return gerar(resultados, destino)
