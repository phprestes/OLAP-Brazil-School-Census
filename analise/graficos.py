"""Executa as consultas de sql/03_consultas.sql e gera um gráfico por consulta.

Usa o psql para executar o SQL (não precisa de driver Python de banco).
Uso, a partir da raiz do projeto:
    python analise/graficos.py                 # banco padrão: censo_dw
    PGDATABASE=outro python analise/graficos.py
Saída: tabelas em CSV e gráficos em PNG na pasta analise/resultados/
(ou na pasta indicada em RESULTADOS, usada pelo teste com dados sintéticos).
"""
import io
import os
import re
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / os.environ.get("RESULTADOS", "analise/resultados")
BANCO = os.environ.get("PGDATABASE", "censo_dw")


def consultas() -> dict:
    """Separa o arquivo SQL em consultas, usando o rótulo Qx do comentário."""
    texto = (RAIZ / "sql" / "03_consultas.sql").read_text(encoding="utf-8")
    blocos = re.split(r"\n-- -{20,}\n-- (Q\d+[ab]?)\b[^\n]*", texto)
    resultado = {}
    for rotulo, corpo in zip(blocos[1::2], blocos[2::2]):
        sql = "\n".join(l for l in corpo.splitlines() if not l.strip().startswith("--"))
        resultado[rotulo] = sql.strip()
    return resultado


def executar(sql: str) -> pd.DataFrame:
    saida = subprocess.run(["psql", "-d", BANCO, "--csv", "-v", "ON_ERROR_STOP=1", "-c", sql],
                           capture_output=True, text=True, check=True).stdout
    return pd.read_csv(io.StringIO(saida))


def barras(df, x, y, titulo, arquivo, **kw):
    ax = df.plot.bar(x=x, y=y, rot=0, **kw)
    ax.set_title(titulo); ax.set_xlabel(""); ax.grid(axis="y", alpha=.3)
    plt.tight_layout(); plt.savefig(SAIDA / arquivo, dpi=150); plt.close()


def tem_dados(df: pd.DataFrame, nome: str) -> bool:
    """Evita erro de gráfico quando a consulta volta vazia (ex.: ano ainda não carregado)."""
    numericas = df.select_dtypes("number")
    if df.empty or numericas.dropna(how="all").empty:
        print(f"  {nome}: sem dados para o gráfico (confira os anos carregados)")
        return False
    return True


def ano(df: pd.DataFrame) -> str:
    """Ano a que o resultado se refere (coluna ano devolvida pela consulta)."""
    anos = sorted(df["ano"].dropna().astype(int).unique())
    return "–".join(map(str, [anos[0], anos[-1]] if len(anos) > 1 else anos))


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    q = consultas()
    r = {k: executar(v) for k, v in q.items()}
    for k, df in r.items():
        df.to_csv(SAIDA / f"{k}.csv", index=False)
        print(f"\n{k}\n{df.to_string(index=False)}")

    # Q1a: roll-up (total carregado, SP, São Carlos) por nível de ensino
    if tem_dados(r["Q1a"], "Q1a"):
        piv = r["Q1a"].pivot(index="territorio", columns="nivel", values="matriculas")
        piv = piv.div(piv.sum(axis=1), axis=0) * 100
        ax = piv.plot.barh(stacked=True)
        ax.set_title(f"Q1a: distribuição das matrículas por nível (%), {ano(r['Q1a'])}"); ax.set_ylabel("")
        plt.tight_layout(); plt.savefig(SAIDA / "Q1a.png", dpi=150); plt.close()

    # Q1b: drill-down em São Carlos (só as etapas detalhadas)
    if tem_dados(r["Q1b"], "Q1b"):
        d = r["Q1b"].dropna(subset=["etapadetalhada"])
        barras(d, "etapadetalhada", "matriculas", f"Q1b: matrículas por etapa, São Carlos, {ano(d)}",
               "Q1b.png", legend=False, figsize=(9, 4))

    # Q2: abandono nos anos finais por ano, uma linha por nível e rede
    if tem_dados(r["Q2"], "Q2"):
        d = r["Q2"]
        fig, ax = plt.subplots(figsize=(9, 4))
        for (nivel, dep), g in d.groupby(["nivel", "dependencia"]):
            ax.plot(g["ano"], g["abandono"], marker="o", label=f"{nivel} ({dep})")
        ax.set_title("Q2: taxa de abandono nos anos finais (%)"); ax.legend(fontsize=7, ncol=2)
        ax.grid(alpha=.3); plt.tight_layout(); plt.savefig(SAIDA / "Q2.png", dpi=150); plt.close()

    # Q3: turmas por rede e etapa, ano a ano
    if tem_dados(r["Q3"], "Q3"):
        d = r["Q3"].pivot_table(index="ano", columns=["dependencia", "etapadetalhada"], values="turmas")
        ax = d.plot(marker="o", figsize=(9, 4))
        ax.set_title("Q3: turmas por rede e etapa, São Carlos"); ax.grid(alpha=.3)
        plt.tight_layout(); plt.savefig(SAIDA / "Q3.png", dpi=150); plt.close()

    # Q4a e Q4b: as duas orientações do pivot
    if tem_dados(r["Q4a"], "Q4a"):
        a = ano(r["Q4a"])
        d = r["Q4a"].drop(columns="ano").set_index("etapadetalhada").fillna(0)
        ax = d.div(d.sum(axis=1), axis=0).mul(100).plot.barh(stacked=True, figsize=(9, 4))
        ax.set_title(f"Q4a: participação de cada rede por etapa (%), São Carlos, {a}")
        plt.tight_layout(); plt.savefig(SAIDA / "Q4a.png", dpi=150); plt.close()
    if tem_dados(r["Q4b"], "Q4b"):
        d = r["Q4b"].set_index("dependencia").T.dropna(how="all")
        ax = d.plot(marker="o", figsize=(9, 4))
        ax.set_title("Q4b: matrículas nos anos finais por rede, São Carlos"); ax.grid(alpha=.3)
        plt.tight_layout(); plt.savefig(SAIDA / "Q4b.png", dpi=150); plt.close()

    # Q5: dispersão IDEB x abandono; cor = % de docências fora do grupo 1
    if tem_dados(r["Q5"], "Q5"):
        d = r["Q5"]
        fig, ax = plt.subplots(figsize=(8, 5))
        sc = ax.scatter(d["ideb"], d["taxaabandono"], c=d["pc_fora_grupo1"], cmap="viridis_r",
                        s=40 + d["qtmatriculas"] / d["qtmatriculas"].max() * 200, edgecolor="k")
        fig.colorbar(sc, label="% de docências fora do grupo 1")
        ax.set_xlabel("IDEB"); ax.set_ylabel("Taxa de abandono (%)"); ax.grid(alpha=.3)
        ax.set_title(f"Q5: escolas de anos finais, São Carlos, IDEB {ano(d)} (tamanho = matrículas)")
        plt.tight_layout(); plt.savefig(SAIDA / "Q5.png", dpi=150); plt.close()

    # Q6: taxa de escolarização bruta por etapa
    if tem_dados(r["Q6"], "Q6"):
        d = r["Q6"]
        ax = d.plot.bar(x="etapadetalhada", y="taxa_escolarizacao_bruta", rot=0, legend=False,
                        figsize=(9, 4))
        ax.axhline(100, ls="--", c="gray"); ax.set_xlabel("")
        ax.set_title(f"Q6: taxa de escolarização bruta (%), São Carlos, {ano(d)}")
        plt.tight_layout(); plt.savefig(SAIDA / "Q6.png", dpi=150); plt.close()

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
        plt.tight_layout(); plt.savefig(SAIDA / "Q7.png", dpi=150); plt.close()

    # Q8: IDEB e abandono por perfil de infraestrutura, uma figura por medida
    if tem_dados(r["Q8"], "Q8"):
        d = r["Q8"]
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.5))
        d.pivot(index="perfil", columns="dependencia", values="ideb_medio").plot.barh(ax=a1)
        d.pivot(index="perfil", columns="dependencia", values="abandono").plot.barh(ax=a2, legend=False)
        a1.set_title("IDEB médio"); a2.set_title("Taxa de abandono (%)")
        a1.set_ylabel(""); a2.set_ylabel(""); a2.set_yticklabels([])
        fig.suptitle(f"Q8: anos finais, SP, IDEB {ano(d)}, por perfil de infraestrutura")
        plt.tight_layout(); plt.savefig(SAIDA / "Q8.png", dpi=150); plt.close()

    print(f"\nGráficos e tabelas em {SAIDA}")


if __name__ == "__main__":
    main()
