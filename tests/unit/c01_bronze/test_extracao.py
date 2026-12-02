import json
import zipfile

import certifi
import requests

from censo_dw.utils.http import bundle_tls
from censo_dw.c01_bronze.extracao_ibge import extrair_f4
from censo_dw.c01_bronze.extracao_inep import extrair_do_zip, extrair_f1, extrair_f2


class ClienteFalso:
    """Registra pedidos; 'arquivos' mapeia URL -> função que escreve o destino."""

    def __init__(self, arquivos=None, jsons=None, erro_json=None):
        self.arquivos, self.jsons, self.erro_json = arquivos or {}, jsons or {}, erro_json
        self.urls = []

    def baixar(self, url, destino):
        self.urls.append(url)
        if url not in self.arquivos:
            return False
        destino.parent.mkdir(parents=True, exist_ok=True)
        self.arquivos[url](destino)
        return True

    def obter_json(self, url):
        self.urls.append(url)
        if self.erro_json:
            raise self.erro_json
        return self.jsons[url]


def _zip(conteudo: dict):
    def escrever(destino):
        with zipfile.ZipFile(destino, "w") as z:
            for nome, texto in conteudo.items():
                z.writestr(nome, texto)
    return escrever


def test_bundle_tls_soma_intermediario_ao_certifi(tmp_path):
    inter = tmp_path / "rnp.pem"
    inter.write_text("-----BEGIN CERTIFICATE-----\nXYZ\n-----END CERTIFICATE-----\n")
    bundle = bundle_tls(inter, tmp_path / "cadeia")
    texto = bundle.read_text()
    assert texto.startswith(open(certifi.where()).read()[:200])
    assert texto.rstrip().endswith("-----END CERTIFICATE-----") and "XYZ" in texto


def test_extrair_do_zip_copia_o_arquivo_pedido(tmp_path):
    z = tmp_path / "a.zip"
    _zip({"dados/microdados_ed_basica_2024.CSV": "x;y\n1;2\n", "leia.pdf": "-"})(z)
    destino = extrair_do_zip(z, lambda n: n.endswith("microdados_ed_basica_2024.csv"),
                             tmp_path / "escolas_2024")
    assert destino.name == "escolas_2024.csv" and destino.read_text() == "x;y\n1;2\n"


def test_f1_de_2025_extrai_tabelas_por_assunto(cfg, tmp_path):
    from censo_dw.config import carregar
    c = carregar(anos="2025", dados=tmp_path)
    tabelas = {f"m/tabela_{t}_2025.csv": "CO_ENTIDADE\n1\n" for t in c.f1["tabelas"]}
    cli = ClienteFalso({c.url_f1(2025): _zip(tabelas)})
    extrair_f1(c, cli)
    assert sorted(p.name for p in (tmp_path / "01_bronze" / "arquivos" / "F1").glob("*.csv")) == \
        ["docente_2025.csv", "escola_2025.csv", "matricula_2025.csv", "turma_2025.csv"]


def test_f2_pula_afd_antes_de_2016_e_segue_quando_falha(tmp_path):
    from censo_dw.config import carregar
    c = carregar(anos="2015", dados=tmp_path)
    cli = ClienteFalso({c.url_f2("rendimento", 2015): _zip({"r.xlsx": "planilha"})})
    extrair_f2(c, cli)
    assert not any("AFD" in u for u in cli.urls)
    assert (tmp_path / "01_bronze" / "arquivos" / "F2" / "rendimento_2015.xlsx").exists()
    assert not (tmp_path / "01_bronze" / "arquivos" / "F2" / "distorcao_2015.zip").exists()


def _municipios():
    return [{"id": 3548906, "nome": "São Carlos"}, {"id": 3550308, "nome": "São Paulo"},
            {"id": 3304557, "nome": "Rio de Janeiro"}]


def test_f4_pede_sidra_em_lotes_da_uf_e_junta_cabecalho_uma_vez(tmp_path):
    from censo_dw.config import carregar
    c = carregar(dados=tmp_path)
    c.bruto["fontes"]["f4"]["sidra_lote"] = 1
    cab = {"V": "Valor", "D1C": "Município (Código)"}
    jsons = {c.f4["sidra"].format(municipios=m): [cab, {"V": "1", "D1C": str(m)}]
             for m in (3548906, 3550308)}
    escrever = lambda d: d.write_text(json.dumps(_municipios()), encoding="utf-8")
    cli = ClienteFalso({c.f4["localidades"]: escrever}, jsons)
    extrair_f4(c, cli)
    linhas = json.loads((tmp_path / "01_bronze" / "arquivos" / "F4" / "populacao_35.json").read_text())
    assert linhas == [cab, {"V": "1", "D1C": "3548906"}, {"V": "1", "D1C": "3550308"}]


def test_f4_sem_municipios_avisa_e_nao_quebra(tmp_path, caplog):
    from censo_dw.config import carregar
    extrair_f4(carregar(dados=tmp_path), ClienteFalso())
    assert "municípios" in caplog.text


def test_f4_erro_http_do_sidra_vira_aviso(tmp_path, caplog):
    from censo_dw.config import carregar
    c = carregar(dados=tmp_path)
    escrever = lambda d: d.write_text(json.dumps(_municipios()), encoding="utf-8")
    cli = ClienteFalso({c.f4["localidades"]: escrever}, erro_json=requests.HTTPError("500"))
    extrair_f4(c, cli)
    assert not (tmp_path / "01_bronze" / "arquivos" / "F4" / "populacao_35.json").exists()
    assert "SIDRA" in caplog.text
