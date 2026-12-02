"""Executa as consultas Q1 a Q8 de sql/03_consultas.sql: grava cada resultado em CSV
e um gráfico por consulta (as figuras do relatório 02)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from censo_dw.comum import banco
from censo_dw.config import RAIZ
from censo_dw.log import log

ARQUIVO = RAIZ / "sql" / "03_consultas.sql"
ROTULO = r"-{20,}\n-- (Q\d+[ab]?)\b"


def barras(df, x, y, titulo, destino, **kw):
    ax = df.plot.bar(x=x, y=y, rot=0, **kw)
    ax.set_title(titulo); ax.set_xlabel(""); ax.grid(axis="y", alpha=.3)
    plt.tight_layout(); plt.savefig(destino, dpi=150); plt.close()


def tem_dados(df: pd.DataFrame, nome: str) -> bool:
    if df.empty or df.select_dtypes("number").dropna(how="all").empty:
        log.warning("%s: sem dados para o gráfico (confira os anos carregados)", nome)
        return False
    return True


def ano(df: pd.DataFrame) -> str:
    anos = sorted(df["ano"].dropna().astype(int).unique())
    return "–".join(map(str, [anos[0], anos[-1]] if len(anos) > 1 else anos))


def executar(nome_banco: str, resultados: Path, figuras: Path) -> dict[str, pd.DataFrame]:
    resultados.mkdir(parents=True, exist_ok=True)
    figuras.mkdir(parents=True, exist_ok=True)
    r = {rotulo: banco.consultar(nome_banco, sql) for (rotulo,), sql in banco.blocos(ARQUIVO, ROTULO)}
    for k, df in r.items():
        df.to_csv(resultados / f"{k}.csv", index=False)
        log.info("%s\n%s\n", k, df.to_string(index=False))

    # Q1a: roll-up (total carregado, SP, São Carlos) por nível de ensino
    if tem_dados(r["Q1a"], "Q1a"):
        piv = r["Q1a"].pivot(index="territorio", columns="nivel", values="matriculas")
        piv = piv.div(piv.sum(axis=1), axis=0) * 100
        ax = piv.plot.barh(stacked=True)
        ax.set_title(f"Q1a: distribuição das matrículas por nível (%), {ano(r['Q1a'])}"); ax.set_ylabel("")
        plt.tight_layout(); plt.savefig(figuras / "Q1a.png", dpi=150); plt.close()

    # Q1b: drill-down em São Carlos (só as etapas detalhadas)
    if tem_dados(r["Q1b"], "Q1b"):
        d = r["Q1b"].dropna(subset=["etapadetalhada"])
        barras(d, "etapadetalhada", "matriculas", f"Q1b: matrículas por etapa, São Carlos, {ano(d)}",
               figuras / "Q1b.png", legend=False, figsize=(9, 4))

    # Q2: abandono nos anos finais por ano, uma linha por nível e rede
    if tem_dados(r["Q2"], "Q2"):
        d = r["Q2"]
        fig, ax = plt.subplots(figsize=(9, 4))
        for (nivel, dep), g in d.groupby(["nivel", "dependencia"]):
            ax.plot(g["ano"], g["abandono"], marker="o", label=f"{nivel} ({dep})")
        ax.set_title("Q2: taxa de abandono nos anos finais (%)"); ax.legend(fontsize=7, ncol=2)
        ax.grid(alpha=.3); plt.tight_layout(); plt.savefig(figuras / "Q2.png", dpi=150); plt.close()

    # Q3: turmas por rede e etapa, ano a ano
    if tem_dados(r["Q3"], "Q3"):
        d = r["Q3"].pivot_table(index="ano", columns=["dependencia", "etapadetalhada"], values="turmas")
        ax = d.plot(marker="o", figsize=(9, 4))
        ax.set_title("Q3: turmas por rede e etapa, São Carlos"); ax.grid(alpha=.3)
        plt.tight_layout(); plt.savefig(figuras / "Q3.png", dpi=150); plt.close()

    # Q4a e Q4b: as duas orientações do pivot
    if tem_dados(r["Q4a"], "Q4a"):
        a = ano(r["Q4a"])
        d = r["Q4a"].drop(columns="ano").set_index("etapadetalhada").fillna(0)
        ax = d.div(d.sum(axis=1), axis=0).mul(100).plot.barh(stacked=True, figsize=(9, 4))
        ax.set_title(f"Q4a: participação de cada rede por etapa (%), São Carlos, {a}")
        plt.tight_layout(); plt.savefig(figuras / "Q4a.png", dpi=150); plt.close()
    if tem_dados(r["Q4b"], "Q4b"):
        d = r["Q4b"].set_index("dependencia").T.dropna(how="all")
        ax = d.plot(marker="o", figsize=(9, 4))
        ax.set_title("Q4b: matrículas nos anos finais por rede, São Carlos"); ax.grid(alpha=.3)
        plt.tight_layout(); plt.savefig(figuras / "Q4b.png", dpi=150); plt.close()

    # Q5: dispersão IDEB x abandono; cor = % de docências fora do grupo 1
    if tem_dados(r["Q5"], "Q5"):
        d = r["Q5"]
        fig, ax = plt.subplots(figsize=(8, 5))
        sc = ax.scatter(d["ideb"], d["taxaabandono"], c=d["pc_fora_grupo1"], cmap="viridis_r",
                        s=40 + d["qtmatriculas"] / d["qtmatriculas"].max() * 200, edgecolor="k")
        fig.colorbar(sc, label="% de docências fora do grupo 1")
        ax.set_xlabel("IDEB"); ax.set_ylabel("Taxa de abandono (%)"); ax.grid(alpha=.3)
        ax.set_title(f"Q5: escolas de anos finais, São Carlos, IDEB {ano(d)} (tamanho = matrículas)")
        plt.tight_layout(); plt.savefig(figuras / "Q5.png", dpi=150); plt.close()

    # Q6: taxa de escolarização bruta por etapa
    if tem_dados(r["Q6"], "Q6"):
        d = r["Q6"]
        ax = d.plot.bar(x="etapadetalhada", y="taxa_escolarizacao_bruta", rot=0, legend=False,
                        figsize=(9, 4))
        ax.axhline(100, ls="--", c="gray"); ax.set_xlabel("")
        ax.set_title(f"Q6: taxa de escolarização bruta (%), São Carlos, {ano(d)}")
        plt.tight_layout(); plt.savefig(figuras / "Q6.png", dpi=150); plt.close()

    # Q7: turmas por sala e matrículas por equipamento multimídia, por rede
    if tem_dados(r["Q7"], "Q7"):
        d = r["Q7"].set_index("dependencia")
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
        d["turmas_por_sala"].plot.bar(ax=a1, rot=0, title="Turmas por sala utilizada")
        d["matriculas_por_multimidia"].plot.bar(ax=a2, rot=0, color="tab:orange",
                                                title="Matrículas por equipamento multimídia")
        for a in (a1, a2):
            a.set_xlabel(""); a.grid(axis="y", alpha=.3)
        fig.suptitle(f"Q7: São Carlos, {ano(r['Q7'])}")
        plt.tight_layout(); plt.savefig(figuras / "Q7.png", dpi=150); plt.close()

    # Q8: IDEB e abandono por perfil de infraestrutura, uma figura por medida
    if tem_dados(r["Q8"], "Q8"):
        d = r["Q8"]
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.5))
        d.pivot(index="perfil", columns="dependencia", values="ideb_medio").plot.barh(ax=a1)
        d.pivot(index="perfil", columns="dependencia", values="abandono").plot.barh(ax=a2, legend=False)
        a1.set_title("IDEB médio"); a2.set_title("Taxa de abandono (%)")
        a1.set_ylabel(""); a2.set_ylabel(""); a2.set_yticklabels([])
        fig.suptitle(f"Q8: anos finais, SP, IDEB {ano(d)}, por perfil de infraestrutura")
        plt.tight_layout(); plt.savefig(figuras / "Q8.png", dpi=150); plt.close()

    log.info("tabelas em %s; gráficos em %s", resultados, figuras)
    return r
