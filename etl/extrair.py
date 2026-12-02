"""Passo E1: extração. Baixa as fontes para dados/brutos, sem alterá-las.

Uso:  python etl/extrair.py               (F1, F2, F3 e F4)
      python etl/extrair.py f2 f3         (só as fontes indicadas)
"""
import json
import shutil
import sys
import time
import zipfile

import requests

import config as C


# O servidor do INEP às vezes derruba a conexão ("Connection reset by peer"),
# sobretudo em pedidos seguidos: por isso há novas tentativas com espera crescente.
CABECALHO = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) dw-censo-escolar/1.0"}
TENTATIVAS = 5
ESPERA_INICIAL = 10   # segundos; dobra a cada tentativa (10, 20, 40, 80)


def baixar(url: str, destino) -> bool:
    """Baixa url para destino. Devolve False (com aviso) se não conseguir,
    para que as outras fontes e anos continuem sendo baixados."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        print(f"  já existe: {destino.name}")
        return True
    tmp = destino.with_suffix(destino.suffix + ".parcial")
    for tentativa in range(1, TENTATIVAS + 1):
        print(f"  baixando {url}" + (f"  (tentativa {tentativa})" if tentativa > 1 else ""))
        try:
            with requests.get(url, stream=True, timeout=(30, 600), headers=CABECALHO) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for parte in r.iter_content(1 << 20):
                        f.write(parte)
            tmp.rename(destino)
            return True
        except requests.HTTPError as e:
            tmp.unlink(missing_ok=True)
            print(f"  aviso: o servidor respondeu {e.response.status_code}; "
                  f"baixe manualmente pela página do INEP para {destino}")
            return False
        except requests.RequestException as e:
            # inclui ConnectionError, Timeout e ChunkedEncodingError (conexão
            # derrubada no meio da transferência)
            tmp.unlink(missing_ok=True)
            if tentativa == TENTATIVAS:
                print(f"  aviso: não foi possível baixar após {TENTATIVAS} tentativas ({type(e).__name__}).")
                print(f"         Rode o script de novo mais tarde ou baixe pelo navegador para {destino}")
                return False
            espera = ESPERA_INICIAL * 2 ** (tentativa - 1)
            print(f"  conexão interrompida ({type(e).__name__}); nova tentativa em {espera}s")
            time.sleep(espera)


def obter_json(url: str):
    """GET de uma API com as mesmas novas tentativas do download de arquivos."""
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            r = requests.get(url, timeout=(30, 300), headers=CABECALHO)
            r.raise_for_status()
            return r.json()
        except requests.HTTPError:
            raise
        except requests.RequestException:
            if tentativa == TENTATIVAS:
                raise
            espera = ESPERA_INICIAL * 2 ** (tentativa - 1)
            print(f"  conexão interrompida; nova tentativa em {espera}s")
            time.sleep(espera)


def extrair_do_zip(zip_path, filtro, destino_sem_ext):
    """Copia do ZIP o primeiro arquivo que passa no filtro, mantendo a extensão."""
    with zipfile.ZipFile(zip_path) as z:
        nomes = [n for n in z.namelist() if filtro(n.lower())]
        if not nomes:
            raise FileNotFoundError(f"nada encontrado em {zip_path.name}: {z.namelist()}")
        ext = "." + nomes[0].rsplit(".", 1)[-1].lower()
        destino = destino_sem_ext.with_suffix(ext)
        if not destino.exists():
            # copia em blocos (sem carregar o arquivo inteiro na memória) para um
            # temporário: uma extração interrompida não deixa arquivo pela metade
            tmp = destino.with_suffix(destino.suffix + ".parcial")
            with z.open(nomes[0]) as src, open(tmp, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            tmp.rename(destino)
            print(f"  extraído: {destino.name}  (de {nomes[0]})")


def extrair_f1():
    """Microdados do Censo: baixa o ZIP de cada ano e extrai o CSV de escolas."""
    for ano in C.ANOS:
        url = C.URL_F1_EXCECOES.get(ano, C.URL_F1.format(ano=ano))
        zip_path = C.BRUTOS / "F1" / f"censo_{ano}.zip"
        if not baixar(url, zip_path):
            continue
        alvo = C.PADRAO_CSV_F1.format(ano=ano).lower()
        try:
            extrair_do_zip(zip_path, lambda n: n.endswith(alvo), C.BRUTOS / "F1" / f"escolas_{ano}")
        except FileNotFoundError:
            # A partir de 2025 o pacote tem uma tabela por assunto (Escola, Matrícula, ...)
            print(f"  {ano}: pacote com uma tabela por assunto; extraindo {', '.join(C.TABELAS_F1)}")
            for tabela, padrao in C.TABELAS_F1.items():
                alvo = padrao.format(ano=ano)
                try:
                    extrair_do_zip(zip_path,
                                   lambda n, a=alvo: n.rsplit("/", 1)[-1].startswith(a) and n.endswith(".csv"),
                                   C.BRUTOS / "F1" / f"{tabela}_{ano}")
                except FileNotFoundError as e:
                    print(f"  aviso {ano}: tabela {tabela} não encontrada: {e}")


def extrair_f2():
    """Indicadores de rendimento, distorção e AFD: um ZIP por ano com uma planilha."""
    planilha = lambda n: n.endswith((".xlsx", ".xls"))
    for ano in C.ANOS:
        for url, nome in [(C.URL_RENDIMENTO, C.ARQ_RENDIMENTO), (C.URL_DISTORCAO, C.ARQ_DISTORCAO),
                          (C.URL_AFD, C.ARQ_AFD)]:
            zip_path = C.BRUTOS / "F2" / f"{nome.format(ano=ano)}.zip"
            if baixar(url.format(ano=ano), zip_path):
                extrair_do_zip(zip_path, planilha, C.BRUTOS / "F2" / nome.format(ano=ano))


def extrair_f3():
    """IDEB por escola: a edição mais recente traz todas as edições, um ZIP por etapa."""
    planilha = lambda n: n.endswith((".xlsx", ".xls"))
    for etapa in C.ETAPAS_IDEB:
        nome = f"ideb_{etapa}"
        zip_path = C.BRUTOS / "F3" / f"{nome}.zip"
        if baixar(C.URL_IDEB.format(etapa=etapa, edicao=C.EDICAO_IDEB), zip_path):
            extrair_do_zip(zip_path, planilha, C.BRUTOS / "F3" / nome)


def extrair_f4():
    """Municípios (API de Localidades) e população por idade (SIDRA 9514, em lotes)."""
    arq_mun = C.BRUTOS / "F4" / "municipios.json"
    baixar(C.URL_LOCALIDADES, arq_mun)
    municipios = json.loads(arq_mun.read_text(encoding="utf-8"))
    for uf in (C.UFS or C.UFS_BRASIL):
        destino = C.BRUTOS / "F4" / f"populacao_{uf}.json"
        if destino.exists():
            print(f"  já existe: {destino.name}")
            continue
        codigos = [str(m["id"]) for m in municipios if int(m["id"]) // 100000 == uf]
        linhas = []
        for i in range(0, len(codigos), C.SIDRA_LOTE):
            lote = ",".join(codigos[i:i + C.SIDRA_LOTE])
            dados = obter_json(C.URL_SIDRA.format(municipios=lote))
            linhas += dados if not linhas else dados[1:]   # cabeçalho só uma vez
        destino.write_text(json.dumps(linhas, ensure_ascii=False), encoding="utf-8")
        print(f"  população da UF {uf}: {len(codigos)} municípios, {len(linhas) - 1} linhas")


if __name__ == "__main__":
    fontes = sys.argv[1:] or ["f1", "f2", "f3", "f4"]
    if "f1" in fontes:
        print("F1: microdados do Censo Escolar"); extrair_f1()
    if "f2" in fontes:
        print("F2: indicadores de rendimento e distorção"); extrair_f2()
    if "f3" in fontes:
        print("F3: IDEB por escola"); extrair_f3()
    if "f4" in fontes:
        print("F4: IBGE"); extrair_f4()
