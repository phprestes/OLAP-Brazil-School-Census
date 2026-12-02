"""E1 para F1, F2 e F3 (INEP): ZIPs gravados sem alteração, com só as tabelas usadas extraídas."""
import shutil
import zipfile
from pathlib import Path

from censo_dw.config import Config
from censo_dw.log import log


def extrair_do_zip(zip_path: Path, filtro, destino_sem_ext: Path) -> Path:
    """Copia o primeiro arquivo que passa no filtro (nome em minúsculas), mantendo a extensão."""
    with zipfile.ZipFile(zip_path) as z:
        nomes = [n for n in z.namelist() if filtro(n.lower())]
        if not nomes:
            raise FileNotFoundError(f"nada encontrado em {zip_path.name}")
        destino = destino_sem_ext.with_suffix("." + nomes[0].rsplit(".", 1)[-1].lower())
        if not destino.exists():
            tmp = destino.with_suffix(destino.suffix + ".parcial")
            with z.open(nomes[0]) as src, open(tmp, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            tmp.rename(destino)
            log.info("  extraído: %s (de %s)", destino.name, nomes[0])
        return destino


def _planilha(n: str) -> bool:
    return n.endswith((".xlsx", ".xls"))


def extrair_f1(cfg: Config, cliente):
    pasta = cfg.arquivos / "F1"
    for ano in cfg.anos:
        zip_path = pasta / f"censo_{ano}.zip"
        if not cliente.baixar(cfg.url_f1(ano), zip_path):
            continue
        alvo = cfg.f1["csv_unico"].format(ano=ano).lower()
        try:
            extrair_do_zip(zip_path, lambda n: n.endswith(alvo), pasta / f"escolas_{ano}")
            continue
        except FileNotFoundError:
            log.info("  %d: pacote com uma tabela por assunto", ano)
        for tabela, padrao in cfg.f1["tabelas"].items():
            prefixo = padrao.format(ano=ano)
            try:
                extrair_do_zip(zip_path, lambda n, p=prefixo: n.rsplit("/", 1)[-1].startswith(p)
                               and n.endswith(".csv"), pasta / f"{tabela}_{ano}")
            except FileNotFoundError:
                log.warning("%d: tabela %s não encontrada no pacote", ano, tabela)


def extrair_f2(cfg: Config, cliente):
    pasta = cfg.arquivos / "F2"
    for ano in cfg.anos:
        for tipo in ("rendimento", "distorcao", "afd"):
            url = cfg.url_f2(tipo, ano)
            if url is None:
                log.info("  %s não existe em %d", tipo, ano)
                continue
            zip_path = pasta / f"{tipo}_{ano}.zip"
            if cliente.baixar(url, zip_path):
                extrair_do_zip(zip_path, _planilha, pasta / f"{tipo}_{ano}")


def extrair_f3(cfg: Config, cliente):
    pasta = cfg.arquivos / "F3"
    for etapa in cfg.f3["etapas"]:
        url = cfg.f3["url"].format(etapa=etapa, edicao=cfg.f3["edicao"])
        zip_path = pasta / f"ideb_{etapa}.zip"
        if cliente.baixar(url, zip_path):
            extrair_do_zip(zip_path, _planilha, pasta / f"ideb_{etapa}")
