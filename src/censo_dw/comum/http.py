"""Downloads com novas tentativas e verificação TLS sempre ligada."""
import time
from pathlib import Path

import certifi
import requests

from censo_dw.config import RAIZ, Config
from censo_dw.log import log

CABECALHO = {"User-Agent": "dw-censo-escolar/2.0"}


def bundle_tls(intermediario: Path, pasta: Path) -> Path:
    """Repositório do certifi + intermediário da RNP, que o servidor do INEP não envia."""
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / "cadeia.pem"
    destino.write_text(Path(certifi.where()).read_text() + "\n" + intermediario.read_text())
    return destino


class Cliente:
    def __init__(self, cfg: Config):
        h = cfg.bruto["http"]
        self.tentativas, self.espera = h["tentativas"], h["espera_inicial"]
        inter = h.get("certificado_intermediario")
        self.verify = str(bundle_tls(RAIZ / inter, cfg.dados)) if inter else True

    def _repetir(self, acao, url):
        for tentativa in range(1, self.tentativas + 1):
            try:
                return acao()
            except requests.HTTPError:
                raise
            except requests.RequestException as e:
                if tentativa == self.tentativas:
                    raise
                espera = self.espera * 2 ** (tentativa - 1)
                log.info("conexão interrompida em %s (%s); nova tentativa em %ds",
                         url, type(e).__name__, espera)
                time.sleep(espera)

    def baixar(self, url: str, destino: Path) -> bool:
        """Baixa para destino; falha vira aviso para as outras fontes seguirem."""
        if destino.exists():
            log.info("  já existe: %s", destino.name)
            return True
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_suffix(destino.suffix + ".parcial")

        def acao():
            log.info("  baixando %s", url)
            with requests.get(url, stream=True, timeout=(30, 600), headers=CABECALHO,
                              verify=self.verify) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for parte in r.iter_content(1 << 20):
                        f.write(parte)
            tmp.rename(destino)
            return True
        try:
            return self._repetir(acao, url)
        except requests.RequestException as e:
            tmp.unlink(missing_ok=True)
            log.warning("não foi possível baixar %s (%s); baixe manualmente para %s",
                        url, type(e).__name__, destino)
            return False

    def obter_json(self, url: str):
        def acao():
            r = requests.get(url, timeout=(30, 300), headers=CABECALHO, verify=self.verify)
            r.raise_for_status()
            return r.json()
        return self._repetir(acao, url)
