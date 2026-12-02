"""E1 para F4 (IBGE): lista de municípios e população por idade do SIDRA 9514."""
import json

import requests

from censo_dw.config import Config
from censo_dw.log import log

UFS_BRASIL = [11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29,
              31, 32, 33, 35, 41, 42, 43, 50, 51, 52, 53]


def extrair_f4(cfg: Config, cliente):
    pasta = cfg.arquivos / "F4"
    arq_mun = pasta / "municipios.json"
    if not cliente.baixar(cfg.f4["localidades"], arq_mun):
        log.warning("lista de municípios indisponível; população não extraída")
        return
    municipios = json.loads(arq_mun.read_text(encoding="utf-8"))
    lote = cfg.f4["sidra_lote"]
    for uf in cfg.ufs or UFS_BRASIL:
        destino = pasta / f"populacao_{uf}.json"
        if destino.exists():
            log.info("  já existe: %s", destino.name)
            continue
        codigos = [str(m["id"]) for m in municipios if int(m["id"]) // 100000 == uf]
        linhas = []
        try:
            for i in range(0, len(codigos), lote):
                dados = cliente.obter_json(cfg.f4["sidra"].format(municipios=",".join(codigos[i:i + lote])))
                linhas += dados if not linhas else dados[1:]   # rótulos só uma vez
        except requests.RequestException as e:
            log.warning("SIDRA falhou para a UF %d (%s); rode a extração de novo", uf, e)
            continue
        destino.write_text(json.dumps(linhas, ensure_ascii=False), encoding="utf-8")
        log.info("  população da UF %d: %d municípios, %d linhas", uf, len(codigos), len(linhas) - 1)
