"""C1: cria o banco e as tabelas, se faltarem, e recarrega a gold (CSV) numa transação."""
from censo_dw.comum import banco
from censo_dw.config import RAIZ, Config
from censo_dw.log import log


def executar(cfg: Config, nome_banco: str, criar_tabelas: bool = False):
    banco.criar(nome_banco)
    tem_tabelas = banco.consultar(nome_banco, "SELECT to_regclass('public.tempo') IS NOT NULL AS t")["t"][0]
    if criar_tabelas or not tem_tabelas:
        log.info("C1 criando tabelas em %s", nome_banco)
        banco.executar_arquivo(nome_banco, RAIZ / "sql" / "01_criar_tabelas.sql")
    log.info("C1 carregando %s em %s", cfg.gold_csv, nome_banco)
    # os caminhos do \copy são relativos à pasta de dados
    banco.executar_arquivo(nome_banco, RAIZ / "sql" / "02_carregar.sql", pasta=cfg.dados)
