"""Consultas Q1 a Q8 de src/sql/03_consultas.sql: um CSV e um gráfico por consulta."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from censo_dw.config import SQL
from censo_dw.log import log
from censo_dw.utils import banco

ARQUIVO = SQL / "03_consultas.sql"
ROTULO = r"-{20,}\n-- (Q\d+[ab]?)\b"


def _periodo(df: pd.DataFrame) -> str:
    anos = sorted(df["ano"].dropna().astype(int).unique())
    return "–".join(map(str, [anos[0], anos[-1]] if len(anos) > 1 else anos))


def rotulo(serie) -> str:
    return " – ".join(serie) if isinstance(serie, tuple) else str(serie)


def eixo_de_anos(ax, anos):
    anos = sorted({int(a) for a in anos})
    ax.set_xticks(anos)
    ax.set_xticklabels([str(a) for a in anos])
    ax.set_xlabel("")


def _legenda_fora(ax, titulo: str, series=None):
    handles, rotulos = ax.get_legend_handles_labels()
    ax.legend(handles, [rotulo(r) for r in (series if series is not None else rotulos)], title=titulo, fontsize=8,
              loc="upper left", bbox_to_anchor=(1.01, 1))


def _salvar(destino: Path):
    plt.tight_layout()
    plt.savefig(destino, dpi=150)
    plt.close("all")


def matriculas_por_nivel_e_territorio(df, destino):
    piv = df.pivot(index="territorio", columns="nivel", values="matriculas")
    ax = (piv.div(piv.sum(axis=1), axis=0) * 100).plot.barh(stacked=True, figsize=(9, 3.5))
    ax.set_title(f"Q1a: distribuição das matrículas por nível (%), {_periodo(df)}")
    ax.set_ylabel("")
    _legenda_fora(ax, "Nível")
    _salvar(destino)


def matriculas_por_etapa(df, destino):
    d = df.dropna(subset=["etapadetalhada"])
    ax = d.plot.bar(x="etapadetalhada", y="matriculas", rot=0, legend=False, figsize=(9, 4))
    ax.set_title(f"Q1b: matrículas por etapa, São Carlos, {_periodo(d)}")
    ax.set_xlabel("")
    ax.grid(axis="y", alpha=.3)
    _salvar(destino)


def abandono_por_rede(df, destino):
    _, ax = plt.subplots(figsize=(9, 4))
    for (nivel, rede), g in df.groupby(["nivel", "dependencia"]):
        ax.plot(g["ano"], g["abandono"], marker="o", label=f"{nivel} ({rede})")
    ax.set_title("Q2: taxa de abandono nos anos finais (%)")
    eixo_de_anos(ax, df["ano"])
    _legenda_fora(ax, "Nível (rede)")
    ax.grid(alpha=.3)
    _salvar(destino)


def turmas_por_rede_e_etapa(df, destino):
    d = df.pivot_table(index="ano", columns=["dependencia", "etapadetalhada"], values="turmas")
    ax = d.plot(marker="o", figsize=(9, 4))
    ax.set_title("Q3: turmas por rede e etapa, São Carlos")
    eixo_de_anos(ax, d.index)
    _legenda_fora(ax, "Rede – etapa", list(d.columns))
    ax.grid(alpha=.3)
    _salvar(destino)


def participacao_das_redes_por_etapa(df, destino):
    d = df.drop(columns="ano").set_index("etapadetalhada").fillna(0)
    ax = d.div(d.sum(axis=1), axis=0).mul(100).plot.barh(stacked=True, figsize=(9, 4))
    ax.set_title(f"Q4a: participação de cada rede por etapa (%), São Carlos, {_periodo(df)}")
    ax.set_ylabel("")
    handles, rotulos = ax.get_legend_handles_labels()
    ax.legend(handles, [r.capitalize() for r in rotulos], title="Rede", fontsize=8,
              loc="upper left", bbox_to_anchor=(1.01, 1))
    _salvar(destino)


def matriculas_por_rede_no_tempo(df, destino):
    d = df.set_index("dependencia").T.dropna(how="all")
    ax = d.plot(marker="o", figsize=(9, 4))
    ax.set_title("Q4b: matrículas nos anos finais por rede, São Carlos")
    ax.legend(title="Rede")
    ax.grid(alpha=.3)
    _salvar(destino)


def priorizacao_de_escolas(df, destino):
    fig, ax = plt.subplots(figsize=(8, 5))
    pontos = ax.scatter(df["ideb"], df["taxaabandono"], c=df["pc_fora_grupo1"], cmap="viridis_r",
                        s=40 + df["qtmatriculas"] / df["qtmatriculas"].max() * 200, edgecolor="k")
    fig.colorbar(pontos, label="% de docências fora do grupo 1")
    ax.set_xlabel("IDEB")
    ax.set_ylabel("Taxa de abandono (%)")
    ax.grid(alpha=.3)
    ax.set_title(f"Q5: escolas de anos finais, São Carlos, IDEB {_periodo(df)} (tamanho = matrículas)")
    _salvar(destino)


def escolarizacao_bruta(df, destino):
    ax = df.plot.bar(x="etapadetalhada", y="taxa_escolarizacao_bruta", rot=0, legend=False,
                     figsize=(9, 4))
    ax.axhline(100, ls="--", c="gray")
    ax.set_xlabel("")
    ax.set_title(f"Q6: taxa de escolarização bruta (%), São Carlos, {_periodo(df)}")
    _salvar(destino)


def salas_e_equipamentos(df, destino):
    d = df.set_index("dependencia")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    d["turmas_por_sala"].plot.bar(ax=a1, rot=0, title="Turmas por sala utilizada")
    d["matriculas_por_multimidia"].plot.bar(ax=a2, rot=0, color="tab:orange",
                                            title="Matrículas por equipamento multimídia")
    for a in (a1, a2):
        a.set_xlabel("")
        a.grid(axis="y", alpha=.3)
    fig.suptitle(f"Q7: São Carlos, {_periodo(df)}")
    _salvar(destino)


def resultados_por_infraestrutura(df, destino):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.5))
    df.pivot(index="perfil", columns="dependencia", values="ideb_medio").plot.barh(ax=a1)
    a1.legend(title="Rede", fontsize=8)
    df.pivot(index="perfil", columns="dependencia", values="abandono").plot.barh(ax=a2, legend=False)
    a1.set_title("IDEB médio")
    a2.set_title("Taxa de abandono (%)")
    a1.set_ylabel("")
    a2.set_ylabel("")
    a2.set_yticklabels([])
    fig.suptitle(f"Q8: anos finais, SP, IDEB {_periodo(df)}, por perfil de infraestrutura")
    _salvar(destino)


GRAFICOS = {
    "Q1a": matriculas_por_nivel_e_territorio, "Q1b": matriculas_por_etapa, "Q2": abandono_por_rede,
    "Q3": turmas_por_rede_e_etapa, "Q4a": participacao_das_redes_por_etapa,
    "Q4b": matriculas_por_rede_no_tempo, "Q5": priorizacao_de_escolas, "Q6": escolarizacao_bruta,
    "Q7": salas_e_equipamentos, "Q8": resultados_por_infraestrutura,
}


def gerar_graficos(resultados: dict[str, pd.DataFrame], figuras: Path):
    figuras.mkdir(parents=True, exist_ok=True)
    for rotulo, grafico in GRAFICOS.items():
        df = resultados.get(rotulo, pd.DataFrame())
        if df.empty or df.select_dtypes("number").dropna(how="all").empty:
            log.warning("%s: sem dados para o gráfico (confira os anos carregados)", rotulo)
            continue
        grafico(df, figuras / f"{rotulo}.png")


def executar(nome_banco: str, resultados: Path, figuras: Path) -> dict[str, pd.DataFrame]:
    resultados.mkdir(parents=True, exist_ok=True)
    padroes = banco.cabecalho(ARQUIVO, ROTULO)
    r = {rotulo: banco.consultar(nome_banco, f"{padroes}\n{sql}")
         for (rotulo,), sql in banco.blocos(ARQUIVO, ROTULO)}
    for rotulo, df in r.items():
        df.to_csv(resultados / f"{rotulo}.csv", index=False)
        log.info("%s\n%s\n", rotulo, df.to_string(index=False))
    gerar_graficos(r, figuras)
    return r
