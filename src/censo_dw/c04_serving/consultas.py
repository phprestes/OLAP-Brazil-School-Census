"""Consultas Q1 a Q8 de src/sql/03_consultas.sql: um CSV e um gráfico por consulta.

Cada gráfico traz no título a conclusão que os dados sustentam, como o painel e os slides.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import re
import textwrap

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

from censo_dw.config import SQL
from censo_dw.log import log
from censo_dw.utils import banco

ARQUIVO = SQL / "03_consultas.sql"
ROTULO = r"-{20,}\n-- (Q\d+[ab]?)\b"


def _periodo(df: pd.DataFrame) -> str:
    anos = sorted(df["ano"].dropna().astype(int).unique())
    return "–".join(map(str, [anos[0], anos[-1]] if len(anos) > 1 else anos))


def eixo_de_anos(ax, anos):
    anos = sorted({int(a) for a in anos})
    ax.set_xticks(anos)
    ax.set_xticklabels([str(a) for a in anos])
    ax.set_xlabel("")


DESTAQUE, CONTEXTO, TEXTO, APOIO = "#6A4CE2", "#B4B4B4", "#222222", "#6B6B6B"
REDE = {"Estadual": "#257DE0", "Municipal": "#F47230", "Privada": "#00B894", "Federal": "#F2A600"}
PLURAL = {"Estadual": "estaduais", "Municipal": "municipais", "Privada": "privadas", "Federal": "federais"}
EXTENSO = {1: "Uma", 2: "Duas", 3: "Três", 4: "Quatro", 5: "Cinco", 6: "Seis", 7: "Sete", 8: "Oito", 9: "Nove"}
# Mesmas regras do painel e dos slides (docs/05-consultas.md).
MIN_ESCOLAS = 10
TOLERANCIA = 0.05
QUASE_IGUAL = 0.1

plt.rcParams.update({
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": CONTEXTO,
    "axes.labelcolor": APOIO, "xtick.color": APOIO, "ytick.color": APOIO, "text.color": TEXTO,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
})


def num(v, casas: int = 0) -> str:
    if v is None or pd.isna(v):
        return "–"
    return f"{float(v):,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def pct(v, casas: int = 0) -> str:
    return f"{num(v, casas)}%"


CONECTIVOS = {"Da", "Das", "De", "Do", "Dos", "E"}
TITULO = {"Professor": "Prof.", "Professora": "Profa."}


def nome_escola(nome: str) -> str:
    partes = [p.lower() if p in CONECTIVOS else p for p in str(nome).title().split()]
    if partes and partes[-1] in TITULO:
        partes = [TITULO[partes[-1]]] + partes[:-1]
    elif partes and partes[0] in TITULO:
        partes[0] = TITULO[partes[0]]
    return " ".join(partes)


def _lista(itens) -> str:
    itens = list(itens)
    return ", ".join(itens[:-1]) + " e " + itens[-1] if len(itens) > 1 else "".join(itens)


def prioritarias(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["ideb"] < df["ideb"].median()) & (df["taxaabandono"] > df["taxaabandono"].median())]


def _figura(titulo: str, *args, **kw):
    fig, eixos = plt.subplots(*args, layout="constrained", **kw)
    largura = kw.get("figsize", (9, 4))[0]
    fig.suptitle(textwrap.fill(titulo, int(largura * 8.3)), x=0.01, ha="left", fontsize=12, fontweight="bold")
    return fig, eixos


def _eixo_decimal(ax, eixo="y"):
    fmt = FuncFormatter(lambda v, _: num(v, 2).rstrip("0").rstrip(",") if v % 1 else num(v))
    (ax.yaxis if eixo == "y" else ax.xaxis).set_major_formatter(fmt)


def _salvar(destino: Path):
    plt.savefig(destino, dpi=150)
    plt.close("all")


def _variacao(v0, v1) -> str:
    d = (v1 - v0) / v0 * 100 if v0 else 0
    return f"{'+' if d > 0 else '−' if d < 0 else ''}{num(abs(d))}%"


def _municipio(r: dict) -> str:
    q6 = r.get("Q6", pd.DataFrame())
    return str(q6["municipio"].iloc[0]) if "municipio" in q6 and not q6.empty else "o município"


def matriculas_por_nivel_e_territorio(df, destino, local="o município"):
    piv = df.pivot(index="territorio", columns="nivel", values="matriculas").fillna(0)
    piv = piv[piv.index != "Total carregado"] if len(piv) > 2 else piv
    piv = piv.loc[piv.sum(axis=1).sort_values().index]
    part = piv.div(piv.sum(axis=1), axis=0) * 100
    ordem = [n for n in ["Educação infantil", "Ensino fundamental", "Ensino médio", "EJA"] if n in part]
    ordem += [n for n in part if n not in ordem]
    mun, ref = part.index[0], part.index[-1]
    fund = part.get("Ensino fundamental", pd.Series(0, index=part.index))
    titulo = f"Em {_periodo(df)}, {pct(fund[mun])} das matrículas de {mun} estão no ensino fundamental"
    if ref != mun:
        titulo += f"; em {ref}, {pct(fund[ref])}"
    fig, ax = _figura(titulo, figsize=(9, 2.8))
    cinzas = iter(["#C8C8C8", "#9A9A9A", "#E0E0E0", "#7A7A7A"])
    esquerda = pd.Series(0.0, index=part.index)
    for nivel in ordem:
        cor = DESTAQUE if nivel == "Ensino fundamental" else next(cinzas)
        ax.barh(part.index, part[nivel], left=esquerda, color=cor, edgecolor="white", linewidth=2, label=nivel)
        for terr, v in part[nivel].items():
            if v >= 8:
                ax.text(esquerda[terr] + v / 2, terr, pct(v), ha="center", va="center", fontsize=9,
                        color="white" if cor in (DESTAQUE, "#7A7A7A") else TEXTO)
        esquerda += part[nivel]
    ax.set_xlim(0, 100)
    ax.xaxis.set_visible(False)
    ax.spines[["bottom", "left"]].set_visible(False)
    ax.legend(ncol=len(ordem), loc="lower left", bbox_to_anchor=(0, 1), frameon=False, fontsize=9)
    _salvar(destino)


def matriculas_por_etapa(df, destino, local="o município"):
    d = df.dropna(subset=["etapadetalhada"]).iloc[::-1]
    total = d["matriculas"].sum()
    fund = d.loc[d["nivel"] == "Ensino fundamental", "matriculas"].sum()
    fig, ax = _figura(f"Em {_periodo(d)}, {local} tem {num(total)} matrículas na educação básica; "
                      f"{pct(fund / total * 100)} estão no ensino fundamental", figsize=(9, 3.6))
    cores = [DESTAQUE if n == "Ensino fundamental" else CONTEXTO for n in d["nivel"]]
    ax.barh(d["etapadetalhada"], d["matriculas"], color=cores, height=0.65)
    for y, v in enumerate(d["matriculas"]):
        ax.text(v, y, f"  {num(v)}", va="center", fontsize=9)
    ax.xaxis.set_visible(False)
    ax.spines[["bottom", "left"]].set_visible(False)
    ax.tick_params(left=False)
    _salvar(destino)


def titulo_fluxo(df) -> str:
    serie = lambda nivel: df[(df["nivel"] == nivel) & (df["dependencia"] == "Municipal")].set_index("ano")["distorcao"]
    mun, uf = serie("Município"), serie("UF")
    anos = sorted(set(mun.dropna().index) & set(uf.dropna().index))
    if len(anos) < 2:
        return "Alunos atrasados (distorção idade-série) e abandono nos anos finais, por rede"
    sentido = "cai" if mun[anos[-1]] < mun[anos[0]] else "sobe"
    if mun[anos[-1]] <= uf[anos[-1]]:
        return (f"Na rede municipal, a parcela de alunos atrasados nos anos finais {sentido} "
                f"e fica abaixo da média do estado em {anos[-1]}")
    desde = anos[-1]
    for a in reversed(anos):
        if mun[a] <= uf[a]:
            break
        desde = a
    return (f"Na rede municipal, a parcela de alunos atrasados nos anos finais {sentido}, "
            f"mas fica acima da média do estado desde {desde}")


def abandono_por_rede(df, destino, local="o município"):
    redes = [r for r in ["Municipal", "Estadual"] if r in set(df["dependencia"])] or sorted(set(df["dependencia"]))
    fig, eixos = _figura(titulo_fluxo(df), 2, len(redes), figsize=(9, 5.2), squeeze=False, sharex=True)
    for col, rede in enumerate(redes):
        for lin, (medida, nome) in enumerate([("distorcao", "alunos atrasados"), ("abandono", "abandono")]):
            ax = eixos[lin][col]
            for nivel, cor, rot in [("UF", CONTEXTO, "estado"), ("Município", REDE.get(rede, DESTAQUE), local)]:
                g = df[(df["nivel"] == nivel) & (df["dependencia"] == rede)].sort_values("ano")
                if g[medida].dropna().empty:
                    continue
                ax.plot(g["ano"], g[medida], marker="o", color=cor, lw=2, ms=5)
                ult = g.dropna(subset=[medida]).iloc[-1]
                ax.annotate(f"{rot} {pct(ult[medida], 1)}", (ult["ano"], ult[medida]), xytext=(6, 0),
                            textcoords="offset points", va="center", fontsize=8.5, color=TEXTO if nivel != "UF" else APOIO,
                            fontweight="bold" if nivel != "UF" else "normal")
            ax.set_title(f"{nome.capitalize()}, rede {rede.lower()} (%)", fontsize=10)
            ax.set_ylim(bottom=0)
            ax.grid(axis="y", alpha=.3)
            _eixo_decimal(ax)
            eixo_de_anos(ax, df["ano"])
            ax.set_xlim(right=ax.get_xlim()[1] + 0.9)
    _salvar(destino)


def turmas_por_rede_e_etapa(df, destino, local="o município"):
    rede = "Estadual" if "Estadual" in set(df["dependencia"]) else df["dependencia"].iloc[0]
    d = df[df["dependencia"] == rede]
    etapas = list(dict.fromkeys(d["etapadetalhada"]))
    partes, turmas = [], []
    for e in etapas:
        g = d[d["etapadetalhada"] == e].sort_values("ano")
        partes.append(f"{_variacao(g['vinculos_docentes'].iloc[0], g['vinculos_docentes'].iloc[-1])} "
                      f"{'nos ' if e.startswith('Anos') else 'no '}{e.lower().replace('ensino ', '')}")
        turmas.append(_variacao(g["turmas"].iloc[0], g["turmas"].iloc[-1]))
    anos = sorted(d["ano"].unique())
    titulo = (f"Na rede {rede.lower()}, de {anos[0]} a {anos[-1]}, os vínculos de professores variaram "
              f"{_lista(partes)}; as turmas, {_lista(turmas)}")
    fig, eixos = _figura(titulo, 1, len(etapas), figsize=(9, 3.8), squeeze=False, sharey=True)
    for ax, e in zip(eixos[0], etapas):
        g = d[d["etapadetalhada"] == e].sort_values("ano")
        cores = [DESTAQUE if i in (0, len(g) - 1) else CONTEXTO for i in range(len(g))]
        ax.bar(range(len(g)), g["vinculos_docentes"], color=cores, width=0.6)
        for x, v in enumerate(g["vinculos_docentes"]):
            ax.text(x, v, num(v), ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_xticks(range(len(g)))
        ax.set_xticklabels([f"{int(a)}\n{num(t)} turmas" for a, t in zip(g["ano"], g["turmas"])], fontsize=8.5)
        ax.set_title(f"{e}: vínculos de professores", fontsize=10)
        ax.yaxis.set_visible(False)
        ax.spines["left"].set_visible(False)
    _salvar(destino)


def _participacao(df) -> pd.DataFrame:
    d = df.drop(columns="ano").set_index("etapadetalhada").apply(pd.to_numeric).fillna(0)
    d.columns = [c.capitalize() for c in d.columns]
    return d.div(d.sum(axis=1), axis=0).mul(100)


def titulo_participacao(df) -> str:
    maioria = {}
    for etapa, linha in _participacao(df).iterrows():
        if linha.max() > 50 and not etapa.startswith("EJA"):
            maioria.setdefault(linha.idxmax(), []).append(etapa.lower())
    frases = [f"a {r.lower()} em {_lista(es)}" for r, es in maioria.items()]
    return ("Rede com mais da metade das matrículas: " + "; ".join(frases)) if frases else \
        "Nenhuma rede tem mais da metade das matrículas de uma etapa"


def participacao_das_redes_por_etapa(df, destino, local="o município"):
    part = _participacao(df)
    fig, ax = _figura(titulo_participacao(df), figsize=(9, 3.8))
    part = part.iloc[::-1]
    esquerda = pd.Series(0.0, index=part.index)
    for rede in [r for r in REDE if r in part]:
        ax.barh(part.index, part[rede], left=esquerda, color=REDE[rede], edgecolor="white", linewidth=2, label=rede)
        for etapa, v in part[rede].items():
            if v >= 8:
                ax.text(esquerda[etapa] + v / 2, etapa, pct(v), ha="center", va="center", fontsize=8.5, color="white")
        esquerda += part[rede]
    ax.set_xlim(0, 100)
    ax.xaxis.set_visible(False)
    ax.spines[["bottom", "left"]].set_visible(False)
    ax.tick_params(left=False)
    ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1), frameon=False, fontsize=9)
    _salvar(destino)


def matriculas_por_rede_no_tempo(df, destino, local="o município"):
    d = df.set_index("dependencia").T.dropna(how="all")
    d.index = d.index.astype(int)
    part = d.div(d.sum(axis=1), axis=0) * 100
    maior = part.iloc[-1].idxmax()
    variacao = abs(part[maior].iloc[-1] - part[maior].iloc[0])
    titulo = (f"Nos anos finais, a rede {maior.lower()} reúne {pct(part[maior].iloc[-1])} das matrículas em "
              f"{d.index[-1]}; " + (f"a divisão entre as redes quase não muda desde {d.index[0]}" if variacao < 3
                                    else f"eram {pct(part[maior].iloc[0])} em {d.index[0]}"))
    fig, ax = _figura(titulo, figsize=(9, 3.8))
    for rede in [r for r in REDE if r in d]:
        ax.plot(d.index, d[rede], marker="o", color=REDE[rede], lw=2)
        ax.annotate(f"{rede} {num(d[rede].iloc[-1])}", (d.index[-1], d[rede].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9)
    eixo_de_anos(ax, d.index)
    ax.set_xlim(right=d.index[-1] + 0.6)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=.3)
    _eixo_decimal(ax)
    _salvar(destino)


def priorizacao_de_escolas(df, destino, local="o município"):
    prior = prioritarias(df).sort_values("ideb")
    redes = set(prior["dependencia"])
    quem = f"escolas {PLURAL[next(iter(redes))]}" if len(redes) == 1 and next(iter(redes)) in PLURAL else "escolas"
    n = EXTENSO.get(len(prior), str(len(prior)))
    titulo = (f"{n} {quem} de anos finais estão, ao mesmo tempo, na metade com IDEB mais baixo "
              f"e na metade com mais abandono" if len(prior) else
              "Nenhuma escola está, ao mesmo tempo, na metade com IDEB mais baixo e na metade com mais abandono")
    fig, (ax, lista) = _figura(titulo, 1, 2, figsize=(9.5, 4.6), gridspec_kw={"width_ratios": [1.5, 1]})
    resto = df.drop(prior.index)
    ax.scatter(resto["ideb"], resto["taxaabandono"], s=40, color=CONTEXTO, edgecolor="white", zorder=2)
    ax.scatter(prior["ideb"], prior["taxaabandono"], s=70, color=DESTAQUE, edgecolor="white", zorder=3)
    for i, (_, r) in enumerate(prior.iterrows(), 1):
        ax.annotate(str(i), (r["ideb"], r["taxaabandono"]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, fontweight="bold", color=DESTAQUE)
    med_i, med_a = df["ideb"].median(), df["taxaabandono"].median()
    ax.axvline(med_i, ls="--", color=APOIO, lw=1)
    ax.axhline(med_a, ls="--", color=APOIO, lw=1)
    ax.text(med_i, ax.get_ylim()[1], f" metade das escolas: IDEB {num(med_i, 1)}", fontsize=8, color=APOIO, va="top")
    ax.set_xlabel(f"IDEB {_periodo(df)}")
    ax.set_ylabel("Abandono (%)")
    _eixo_decimal(ax, "x")
    _eixo_decimal(ax, "y")
    ax.grid(alpha=.3)
    lista.axis("off")
    for i, (_, r) in enumerate(prior.iterrows(), 1):
        y = 1 - (i - 1) * 0.19
        lista.text(0, y, str(i), fontsize=12, fontweight="bold", color=DESTAQUE, va="top")
        lista.text(0.08, y, nome_escola(r["nomeescola"]), fontsize=9, fontweight="bold", va="top")
        lista.text(0.08, y - 0.07, f"IDEB {num(r['ideb'], 1)} · abandono {pct(r['taxaabandono'], 1)} · "
                   f"distorção {pct(r['taxadistorcao'], 1)}", fontsize=8.5, color=APOIO, va="top")
    _salvar(destino)


def _faixa(f: str) -> str:
    a, _, b = str(f).partition("-")
    return f"{a} a {b} anos" if b else f"{a} anos"


def titulo_escolarizacao(df) -> str:
    ano = _periodo(df)
    abaixo = df[df["taxa_escolarizacao_bruta"] < 100]
    if abaixo.empty:
        return f"Em {ano}, as matrículas passam de 100% da população na idade em todas as etapas"
    partes = [f"{pct(r.taxa_escolarizacao_bruta)} {'das crianças' if i == 0 else 'das'} de {_faixa(r.faixa)}"
              for i, r in enumerate(abaixo.itertuples())]
    titulo = f"Em {ano}, as matrículas equivaliam a " + " e a ".join(partes)
    if len(abaixo) < len(df):
        titulo += "; nas demais etapas, passam de 100%"
    return titulo


def escolarizacao_bruta(df, destino, local="o município"):
    d = df.iloc[::-1]
    fig, ax = _figura(titulo_escolarizacao(df), figsize=(9, 3.6))
    cores = [DESTAQUE if v < 100 else CONTEXTO for v in d["taxa_escolarizacao_bruta"]]
    ax.barh(d["etapadetalhada"], d["taxa_escolarizacao_bruta"], color=cores, height=0.65)
    ax.axvline(100, ls="--", color=APOIO, lw=1)
    ax.text(100, len(d) - 0.4, "100%: uma matrícula por pessoa na idade", fontsize=8, color=APOIO, ha="center")
    for y, r in enumerate(d.itertuples()):
        ax.text(r.taxa_escolarizacao_bruta + 1, y, f" {pct(r.taxa_escolarizacao_bruta)}  "
                f"{num(r.matriculas)} / {num(r.pessoas)}", va="center", fontsize=9,
                bbox={"fc": "white", "ec": "none", "pad": 1})
    ax.set_xlim(0, max(d["taxa_escolarizacao_bruta"].max(), 100) * 1.35)
    ax.xaxis.set_visible(False)
    ax.spines[["bottom", "left"]].set_visible(False)
    ax.tick_params(left=False)
    _salvar(destino)


def salas_e_equipamentos(df, destino, local="o município"):
    d = df.set_index("dependencia").reindex([r for r in REDE if r in set(df["dependencia"])])
    medidas = [(c, t) for c, t in [("turmas_por_sala", "Turmas por sala de aula em uso"),
                                   ("matriculas_por_sala", "Matrículas por sala de aula em uso")] if c in d]
    tps = d["turmas_por_sala"].dropna()
    topo = tps[tps >= tps.max() - TOLERANCIA]
    resto = tps.drop(topo.index)
    titulo = (f"Na{'s redes' if len(topo) > 1 else ' rede'} {' e '.join(r.lower() for r in topo.index)}, "
              f"há {num(topo.mean(), 1)} turma por sala em uso em {_periodo(df)}")
    if len(resto):
        titulo += (f"; nas demais, de {num(resto.min(), 1)} a {num(resto.max(), 1)}" if len(resto) > 1
                   else f"; na {resto.index[0].lower()}, {num(resto.iloc[0], 1)}")
    fig, eixos = _figura(titulo, 1, len(medidas), figsize=(9, 3.4), squeeze=False)
    for ax, (col, nome) in zip(eixos[0], medidas):
        s = d[col].iloc[::-1]
        ax.barh(s.index, s.fillna(0), color=[REDE[r] for r in s.index], height=0.6)
        for y, v in enumerate(s):
            ax.text(0 if pd.isna(v) else v, y, f"  {num(v, 2 if col == 'turmas_por_sala' else 1)}",
                    va="center", fontsize=9, fontweight="bold")
        ax.set_title(nome, fontsize=10)
        ax.xaxis.set_visible(False)
        ax.spines[["bottom", "left"]].set_visible(False)
        ax.tick_params(left=False)
        ax.set_xlim(0, s.max() * 1.3)
    _salvar(destino)


def perfis_validos(df) -> pd.DataFrame:
    return df[(df["escolas_ideb"] >= MIN_ESCOLAS) & ~df["perfil"].str.contains("não informada")
              & df["dependencia"].isin(["Municipal", "Estadual"])]


def _frase_infra(g: pd.DataFrame) -> str:
    if g.empty or g["ideb_medio"].max() - g["ideb_medio"].min() < QUASE_IGUAL:
        return "o IDEB quase não muda entre os perfis"
    com = g[g["perfil"].str.endswith("com banda larga")]["ideb_medio"].mean()
    sem = g[g["perfil"].str.endswith("sem banda larga")]["ideb_medio"].mean()
    if pd.isna(com) or pd.isna(sem) or abs(com - sem) < QUASE_IGUAL:
        return "o IDEB varia entre os perfis, mas não com a banda larga"
    return f"escolas sem banda larga têm IDEB {'menor' if sem < com else 'maior'}"


def titulo_infraestrutura(df) -> str:
    v = perfis_validos(df)
    return (f"Nas redes municipais do estado, {_frase_infra(v[v['dependencia'] == 'Municipal'])}; "
            f"na estadual, {_frase_infra(v[v['dependencia'] == 'Estadual'])}")


def resultados_por_infraestrutura(df, destino, local="o município"):
    v = perfis_validos(df)
    perfis = sorted(set(v["perfil"]), reverse=True)
    fig, eixos = _figura(titulo_infraestrutura(df), 1, 2, figsize=(9.5, 3.6), sharey=True)
    for ax, (col, nome, casas) in zip(eixos, [("ideb_medio", "IDEB médio", 2), ("abandono", "Abandono (%)", 1)]):
        for y, p in enumerate(perfis):
            g = v[v["perfil"] == p]
            ax.plot(g[col], [y] * len(g), color=CONTEXTO, lw=1, zorder=1)
            for _, r in g.iterrows():
                ax.scatter(r[col], y, s=70, color=REDE[r["dependencia"]], edgecolor="white", zorder=2,
                           label=r["dependencia"] if y == 0 else None)
        ax.set_yticks(range(len(perfis)))
        ax.set_yticklabels([p.replace(" / ", " · ") for p in perfis])
        ax.set_title(nome, fontsize=10)
        ax.grid(axis="x", alpha=.3)
        _eixo_decimal(ax, "x")
        ax.margins(x=0.15)
    eixos[0].legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(0, 1.08), ncol=2)
    _salvar(destino)


ESCAPE = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
          "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
SEPARADOR = r"\n-- -{20,}\n"


def _escapar(texto) -> str:
    return "".join(ESCAPE.get(c, c) for c in str(texto))


def _formatador(nome: str, serie: pd.Series):
    if nome == "ano":
        return lambda v: "–" if pd.isna(v) else str(int(v))
    if not pd.api.types.is_numeric_dtype(serie):
        return lambda v: "–" if v is None or (not isinstance(v, str) and pd.isna(v)) else _escapar(v)
    validos = serie.dropna()
    casas = max((len(f"{v:.2f}".rstrip("0").split(".")[1]) for v in validos if v % 1), default=0)
    return lambda v: num(v, casas)


def tabela_latex(df: pd.DataFrame) -> str:
    d = df.dropna(axis=1, how="all")
    alinhamento = "".join("r" if pd.api.types.is_numeric_dtype(d[c]) else "l" for c in d)
    formatos = {c: _formatador(c, d[c]) for c in d}
    linhas = [rf"\begin{{tabular}}{{{alinhamento}}}", r"\toprule",
              " & ".join(_escapar(c) for c in d) + r" \\", r"\midrule"]
    linhas += [" & ".join(formatos[c](v) for c, v in linha.items()) + r" \\" for _, linha in d.iterrows()]
    return "\n".join(linhas + [r"\bottomrule", r"\end{tabular}"]) + "\n"


def sql_por_consulta(arquivo: Path) -> dict[str, str]:
    """O texto de cada bloco Qx, com o comentário que descreve a operação."""
    partes = re.split(SEPARADOR, "\n" + Path(arquivo).read_text(encoding="utf-8"))
    blocos = {}
    for cabeca, corpo in zip(partes[1::2], partes[2::2]):
        m = re.match(r"-- (Q\d+[ab]?)\b", cabeca.strip())
        if m:
            blocos[m.group(1)] = cabeca.strip() + "\n" + corpo.strip()
    return blocos


def gerar_apendice(resultados: dict[str, pd.DataFrame], destino: Path, arquivo: Path = ARQUIVO):
    """SQL e tabela de cada consulta, incluídos pelo apêndice do relatório."""
    destino.mkdir(parents=True, exist_ok=True)
    antes = re.split(SEPARADOR, "\n" + Path(arquivo).read_text(encoding="utf-8"))[0]
    recorte = "\n".join(l for l in antes.splitlines() if l.strip() and not l.lstrip().startswith("--"))
    (destino / "recorte.sql").write_text(recorte + "\n", encoding="utf-8")
    for rot, sql in sql_por_consulta(arquivo).items():
        (destino / f"{rot}.sql").write_text(sql + "\n", encoding="utf-8")
        df = resultados.get(rot, pd.DataFrame())
        if not df.empty:
            (destino / f"{rot}.tex").write_text(tabela_latex(df), encoding="utf-8")


GRAFICOS = {
    "Q1a": matriculas_por_nivel_e_territorio, "Q1b": matriculas_por_etapa, "Q2": abandono_por_rede,
    "Q3": turmas_por_rede_e_etapa, "Q4a": participacao_das_redes_por_etapa,
    "Q4b": matriculas_por_rede_no_tempo, "Q5": priorizacao_de_escolas, "Q6": escolarizacao_bruta,
    "Q7": salas_e_equipamentos, "Q8": resultados_por_infraestrutura,
}


def gerar_graficos(resultados: dict[str, pd.DataFrame], figuras: Path):
    figuras.mkdir(parents=True, exist_ok=True)
    local = _municipio(resultados)
    for rotulo, grafico in GRAFICOS.items():
        df = resultados.get(rotulo, pd.DataFrame())
        if df.empty or df.select_dtypes("number").dropna(how="all").empty:
            log.warning("%s: sem dados para o gráfico (confira os anos carregados)", rotulo)
            continue
        if rotulo == "Q8" and perfis_validos(df).empty:
            log.warning("Q8: nenhum perfil com %d escolas ou mais", MIN_ESCOLAS)
            continue
        grafico(df, figuras / f"{rotulo}.png", local)


def executar(nome_banco: str, resultados: Path, figuras: Path,
             apendice: Path | None = None) -> dict[str, pd.DataFrame]:
    resultados.mkdir(parents=True, exist_ok=True)
    padroes = banco.cabecalho(ARQUIVO, ROTULO)
    r = {rotulo: banco.consultar(nome_banco, f"{padroes}\n{sql}")
         for (rotulo,), sql in banco.blocos(ARQUIVO, ROTULO)}
    for rotulo, df in r.items():
        df.to_csv(resultados / f"{rotulo}.csv", index=False)
        log.info("%s\n%s\n", rotulo, df.to_string(index=False))
    gerar_graficos(r, figuras)
    if apendice is not None:
        gerar_apendice(r, apendice)
    return r
