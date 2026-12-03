# Data Warehouse do Censo Escolar

Projeto da disciplina SCC0245 (Processamento Analítico de Dados, ICMC/USP): um *data warehouse* sobre a educação básica brasileira, de 2022 a 2025, com recorte configurável (Brasil, UFs ou municípios) e exemplos em São Carlos/SP.

## O que há aqui

- **Modelo:** cinco estrelas numa constelação de fatos:
  - `atendimentoEscolar`;
  - `desempenhoEscolar`;
  - `formacaoDocente`;
  - `populacao`;
  - `infraestruturaEscola`.

  As estrelas compartilham sete dimensões ([`docs/02-modelagem.md`](docs/02-modelagem.md)).
- **Pipeline:** um lakehouse medalhão em **Apache Spark (PySpark)**, com as camadas bronze, silver e gold em Parquet. A camada de consulta (serving) é o **PostgreSQL** ([`docs/04-arquitetura-medalhao.md`](docs/04-arquitetura-medalhao.md)).
- **Consultas:** oito consultas OLAP (Q1 a Q8), cada uma ligada a uma decisão de gestão, com tabelas e gráficos ([`docs/05-consultas.md`](docs/05-consultas.md)).
- **Fontes públicas:**
  - microdados do Censo Escolar, Indicadores Educacionais e IDEB por escola (INEP);
  - população e localidades (IBGE).

O entregável corrente é o relatório da 2ª entrega, [`docs/relatorio/02/`](docs/relatorio/02/), que é a fonte da verdade do modelo. Para entender o trabalho inteiro numa leitura só, da lógica de negócio ao código, leia o guia [`docs/guia/guia.pdf`](docs/guia/guia.pdf). O índice da documentação está em [`docs/README.md`](docs/README.md).

## Estrutura

```
config/                pipeline.yaml (período, recorte, URLs, de-paras) e rnp.pem
src/pipeline/          um script por passo, na ordem: 01_extrair ... 07_consultas
src/sql/               01_criar_tabelas, 02_carregar, 03_consultas, 04_validar
src/censo_dw/          o pacote, com as camadas numeradas: c01_bronze, c02_silver,
                       c03_gold, c04_serving, c05_qualidade; utils/ (http, banco)
src/painel/            app separado: painel Dash das consultas, com compose próprio
tests/                 unit/ (espelha src/censo_dw), integracao/ e dados sintéticos
docs/                  documentação numerada, relatórios e apresentações
data/                  fora do git: 01_bronze/, 02_silver/, 03_gold/
resultados/            fora do git: CSV das consultas
```

| Script | Passo | Lê | Grava |
|---|---|---|---|
| `src/pipeline/01_extrair.py` | E1 | portais do INEP e do IBGE | `data/01_bronze/arquivos` |
| `src/pipeline/02_bronze.py` | E2 | arquivos originais | `data/01_bronze/tabelas` (Parquet, texto) |
| `src/pipeline/03_silver.py` | T1–T3 | bronze | `data/02_silver` (limpo, integrado, despivotado) |
| `src/pipeline/04_gold.py` | T4–T5 | silver | `data/03_gold/parquet` e `csv` (dimensões e fatos) |
| `src/pipeline/05_carregar.py` | C1 | gold em CSV | PostgreSQL (`psql \copy`) |
| `src/pipeline/06_validar.py` | C2 | PostgreSQL | relatório; termina com erro se houver problema |
| `src/pipeline/07_consultas.py` | Q1–Q8 | PostgreSQL | `resultados/*.csv` e `docs/relatorio/02/figuras/*.png` |

## Requisitos

- **PostgreSQL 14+**, com o cliente `psql` no PATH e um usuário com permissão para criar bancos. No Debian ou Ubuntu:

  ```bash
  sudo apt install postgresql
  sudo -u postgres createuser -s "$USER"
  ```

- **Java 17 ou 21**, exigido pelo Spark (confira com `java -version`).
- **Python 3.10+**. O `make setup` cria a `.venv` com o `requirements.txt`.
- Para o painel (`make painel`): **Docker** com o plugin `compose`.
- Para compilar o relatório (`make relatorio`): `pdflatex`, `bibtex` e `texlive-lang-portuguese`; sem eles, use o Overleaf.
- Para compilar o guia do trabalho (`make guia`, gera `docs/guia/guia.pdf`): `pandoc` e `xelatex`, com as fontes FreeSerif e DejaVu.

O Spark roda em modo local (`local[*]`). Variáveis opcionais:
- `SPARK_DRIVER_MEMORY`: padrão `4g`; use `8g` com todas as UFs.
- `SPARK_MASTER`: para rodar num cluster, por exemplo `spark://<mestre>:7077`. Nesse caso, a pasta `data/` precisa estar num volume visto por todos os nós.

**Certificado do INEP.** O servidor `download.inep.gov.br` não envia o certificado intermediário da RNP, e o download falharia com erro de SSL. O extrator soma o `config/rnp.pem` (`http.certificado_intermediario` no YAML) ao repositório do `certifi`, com a verificação TLS sempre ligada. Não é preciso instalar nada no sistema.

## Como executar

Todos os comandos rodam na raiz do projeto.

```bash
make setup                 # .venv com as dependências
make tudo                  # 01_extrair ... 07_consultas
```

Também dá para rodar passo a passo:

```bash
make extrair ANOS=2024     # comece com um ano; o período padrão está no YAML
make bronze ANOS=2024
make silver ANOS=2024
make gold ANOS=2024
make carregar              # cria o banco censo_dw e as tabelas, se faltarem
make validar
make consultas
```

Cada passo lê só a camada anterior e pode ser repetido. Os scripts aceitam as mesmas opções (`python src/pipeline/04_gold.py --help`).

## Painel

O painel é um app Dash em `src/painel/`, separado do pipeline: consulta o PostgreSQL ao vivo e deixa escolher o município e o ano das oito consultas; na aba "Explorar o cubo", qualquer estrela, medida e atributo das dimensões vira linha, coluna ou filtro ([`docs/05-consultas.md`](docs/05-consultas.md), "Painel das consultas"). Ele sobe em containers, com um banco próprio (`censo_dw_painel`) carregado pelos mesmos scripts do passo C1. Precisa da gold em `data/03_gold/csv`.

```bash
cp src/painel/.env.exemplo src/painel/.env   # e troque as senhas
make painel               # banco, carga e app: http://localhost:8050
make painel-carga         # recarrega o banco do painel depois de um novo make gold
make painel-parar
make painel-local         # sem container, contra o banco local censo_dw
```

## Testes

```bash
make teste              # unidade e camadas em Spark sobre dados sintéticos
make teste-integrado    # inclui carga, validação e consultas no banco censo_dw_teste
make sinteticos         # gera tests/data para rodar os scripts sem baixar nada:
python src/pipeline/02_bronze.py --data tests/data --anos 2022-2024
```

Os dados sintéticos são falsos e ficam separados dos reais: arquivos em `tests/data`, banco `censo_dw_teste`. O gerador se recusa a escrever na pasta `data/`.

## Dados

Os dados não entram no repositório, por causa da licença CC BY-ND 3.0 do INEP e do volume. O pipeline os baixa das fontes oficiais; os endereços e as exceções por ano estão em `config/pipeline.yaml`.

Pontos a conferir ao rodar com outros anos estão em [`docs/07-viabilidade.md`](docs/07-viabilidade.md), Seção 4:
- layouts de F1 de 2016 a 2019 e de 2021;
- URLs de F2 de 2015 a 2018;
- datas de referência do Censo de cada ano.
