# Arquitetura: lakehouse medalhão e pipeline

Este documento descreve como os dados vão das fontes até as consultas. Ele segue o relatório da segunda entrega (`docs/relatorio/02/main.tex`, Seções 4 e 5). Os passos E1 a C2 aqui são os mesmos do relatório.

## 1. Visão geral

```
Fontes: INEP (F1, F2, F3) e IBGE (F4)
   │  01_extrair      E1   download com TLS verificado (cadeia completada com config/rnp.pem)
   ▼
01_BRONZE  arquivos/   ZIP, CSV, XLSX e JSON como publicados
           tabelas/    02_bronze   E2   cópia fiel em Parquet, tudo como texto
   │  03_silver       T1–T3   limpeza, integração e despivotagem, já no recorte
   ▼
02_SILVER  tabelas limpas, no grão da fonte (escola × ano, escola × etapa × ano, ...)
   │  04_gold         T4–T5   dimensões, chaves artificiais e fatos
   ▼
03_GOLD    parquet/    modelo dimensional: 7 dimensões e 5 tabelas de fatos
           csv/        a mesma gold, um CSV por tabela, no formato do \copy
   │  05_carregar     C1   psql \copy numa transação (TRUNCATE + carga)
   ▼
SERVING    PostgreSQL: o data warehouse, com PK, FK e restrições de domínio
   │  06_validar      C2   verificações de src/sql/04_validar.sql
   │  07_consultas         Q1 a Q8 (src/sql/03_consultas.sql), tabelas e gráficos
   ▼
Analista: resultados/*.csv e docs/relatorio/02/figuras/*.png

03_GOLD csv/ ──► painel (src/painel/, docker compose): banco censo_dw_painel, carga C1, app Dash
   ▼
Gestor: http://localhost:8050, Q1 a Q8 para o município e o ano escolhidos; aba Explorar o cubo
```

| Camada | Pasta | Passos | Formato | Regra |
|---|---|---|---|---|
| **Bronze** | `data/01_bronze/arquivos`, `data/01_bronze/tabelas` | E1, E2 | arquivos originais; Parquet com colunas de texto | nunca editar; tudo é refeito a partir daqui |
| **Silver** | `data/02_silver` | T1, T2, T3 | Parquet | tipos corretos, nulos explícitos, rótulos canônicos, uma linha por grão da fonte |
| **Gold** | `data/03_gold/parquet`, `data/03_gold/csv` | T4, T5 | Parquet e CSV | chaves artificiais, grão único por fato, FKs íntegras |
| **Serving** | PostgreSQL (`censo_dw`) | C1, C2, consultas | tabelas relacionais | só recebe a gold; recarregado por inteiro |

### 1.1 Escolhas

- **Apache Spark (PySpark)** faz bronze → silver → gold. Ele roda em modo local (`local[*]`) por padrão. Para usar um cluster, basta definir `SPARK_MASTER`, sem mudar o código.
- **Parquet** em todas as camadas do lake. É colunar: a silver lê só as cerca de 50 colunas usadas das cerca de 400 de F1.
  - Não há Delta Lake: as cargas são completas e não há atualização parcial, então transações e histórico de versões não pagariam a dependência extra.
- **PostgreSQL** na camada de consulta (serving). Ele traz `ROLLUP` e `FILTER`, que as consultas usam.
  - As restrições do banco (PK, FK e `CHECK`) fazem parte da validação.
  - A carga usa `psql \copy`, sem driver Python.
- **pandas** só aparece em dois pontos:
  - na leitura das planilhas XLSX do INEP (o Spark não lê Excel sem pacotes extras);
  - nos gráficos.
- **Configuração única** em `config/pipeline.yaml`: período, recorte territorial, URLs (com exceções por ano) e de-paras de colunas. Datas de referência e etapas também ficam lá.

## 2. Bronze (E1, E2)

- `01_extrair` grava em `data/01_bronze/arquivos/<fonte>/`:
  - F1: um ZIP por ano, do qual extrai só o CSV de escolas. Em 2025, extrai as quatro tabelas por assunto usadas: escola, matrícula, turma e docente.
  - F2: rendimento, distorção e AFD, uma planilha por ano. O AFD existe a partir de 2016.
  - F3: um arquivo por etapa da edição de 2025 do IDEB, que traz todas as edições.
  - F4: a lista de municípios e a população do SIDRA, em lotes de 100 municípios por chamada.
- **Conexão com o INEP.** O servidor `download.inep.gov.br` envia só o certificado da folha. O extrator soma o intermediário `config/rnp.pem` ao repositório do `certifi`, e a verificação TLS continua ligada.
- **Falhas de rede.** Downloads interrompidos são refeitos com espera crescente. Uma fonte que falha gera aviso e não interrompe as demais.
- `02_bronze` grava cada arquivo em `data/01_bronze/tabelas/<fonte>/...` como Parquet, com todas as colunas como texto e sem alterar valores.
  - A conversão é incremental: só reconverte o que mudou (`--forcar` refaz tudo).
  - Nas planilhas do INEP, o pandas acha o cabeçalho técnico abaixo do título e das notas.

## 3. Silver (T1–T3)

Tabelas no grão da fonte. F1 e a população ficam no recorte de `config/pipeline.yaml` (`recorte.ufs`, `recorte.municipios`); F2 e F3 cobrem o país inteiro e só são recortadas na gold, na ligação ao Censo (T5):

| Tabela | Grão | Conteúdo | Passos |
|---|---|---|---|
| `censo_escola` | escola × ano | código, município, nome normalizado, zona, dependência, esfera, 10 indicadores `IN_*` (booleano; nulo = não informado), salas e equipamentos | T1, T2 |
| `censo_etapa` | escola × etapa × ano | matrículas, turmas e docentes (só etapas com matrícula > 0) | T3 |
| `indicador_taxas` | escola × etapa × ano letivo | aprovação, reprovação, abandono e distorção | T1, T3 |
| `indicador_afd` | escola × etapa × grupo × ano | percentual de docências por grupo de adequação | T1, T3 |
| `ideb_escola` | escola × etapa × edição | notas, indicador de rendimento e IDEB (edições do período) | T1, T3 |
| `ibge_municipio` | município | nome, UF e região | T2 |
| `ibge_populacao` | município × idade | pessoas de 0 a 17 anos (Censo Demográfico 2022) | T1 |
| `conferencia_matriculas` | município × ano × nível | `QT_MAT_INF` e `QT_MAT_FUND` publicados em F1, para o C2 | — |
| `conferencia_populacao` | município × grupo de idade | grupos 0–4, 5–9 e 10–14 publicados no SIDRA, para o C2 | — |

As regras de cada passo estão em [`03-integracao.md`](03-integracao.md):
- **T1:** marcas de ausência viram nulo, vírgula decimal, nomes e idade do SIDRA;
- **T2:** conflitos de nome, valor e layout, incluindo a junção das tabelas de 2025;
- **T3:** colunas por etapa, grupo ou edição viram linhas.

## 4. Gold (T4, T5)

- **Dimensões (7):**
  - `tempo`: calendário diário;
  - `escola`: SCD tipo 2;
  - `localizacao`, `etapa`, `faixaEtaria` e `grupoAdequacao`;
  - `infraestrutura`: dimensão bugiganga.

  As chaves artificiais são numeradas numa ordem fixa (`row_number`) e se repetem a cada execução.
- **Fatos (5):** `atendimentoEscolar`, `desempenhoEscolar`, `formacaoDocente`, `populacao` e `infraestruturaEscola`, como em [`02-modelagem.md`](02-modelagem.md).
- **Tempo** (conflito semântico):
  - o Censo do ano *t*, as taxas do ano letivo *t* e a edição *t* do IDEB apontam para a data de referência do Censo *t*, a última quarta-feira de maio (substituível em `datas_referencia_censo`);
  - a população aponta para 31/07/2022.
- Linhas de F2 e F3 de escolas do recorte sem registro no Censo do mesmo ano são descartadas, com aviso. Isso inclui rendimento e distorção sem matrícula na etapa.
- A gold é gravada em Parquet e exportada em CSV (cabeçalho; nulo como campo vazio).

## 5. Serving e qualidade (C1, C2)

- `05_carregar` cria o banco e as tabelas, se faltarem (`src/sql/01_criar_tabelas.sql`), e roda `src/sql/02_carregar.sql`.
  - A carga carrega primeiro as dimensões, depois os fatos e por fim os totais de conferência (esquema `conferencia`), tudo numa transação.
  - Pode ser repetida quantas vezes for preciso.
- `06_validar` roda os blocos de `src/sql/04_validar.sql`:

| Verificação (deve voltar vazia) | O que pega |
|---|---|
| `versao_unica_da_escola_por_ano` | fato apontando para duas versões da mesma escola no ano |
| `taxas_fora_das_etapas_com_rendimento` | taxa em creche, pré-escola ou EJA |
| `rendimento_nao_soma_100` | aprovação + reprovação + abandono ≠ 100% (tolerância de 1 ponto) |
| `grupos_de_formacao_nao_somam_100` | os cinco grupos de AFD ≠ 100% |
| `matriculas_diferem_dos_totais_de_F1` | soma do DW por município, ano e nível ≠ `QT_MAT_INF` / `QT_MAT_FUND` de F1 |
| `populacao_difere_dos_grupos_do_SIDRA` | idades simples somadas ≠ grupos 0–4, 5–9 e 10–14 do SIDRA |

Os relatórios do mesmo arquivo trazem:
- linhas por tabela;
- cobertura das taxas e do IDEB;
- os números de São Carlos levantados na 1ª entrega.

Chaves estrangeiras e domínios (taxas de 0 a 100, matrícula > 0) são garantidos pelas restrições do banco.

## 6. Estrutura do repositório

Tudo o que é executado fica em `src/`: os scripts de entrada, o pacote com a lógica e o SQL do serving. Na raiz ficam só a configuração, a documentação, os testes e os arquivos de projeto.

```
.
├── README.md                 visão geral, requisitos e execução
├── Makefile                  alvos na ordem do pipeline (make tudo, make teste, ...)
├── pyproject.toml            pacote (src/) e configuração do pytest
├── requirements.txt
├── config/
│   ├── pipeline.yaml         período, recorte, URLs, de-paras, datas de referência
│   └── rnp.pem               intermediário TLS do servidor do INEP
├── src/
│   ├── pipeline/             um script por passo, na ordem de execução; só chamam o pacote
│   │   ├── 01_extrair.py     E1
│   │   ├── 02_bronze.py      E2
│   │   ├── 03_silver.py      T1–T3
│   │   ├── 04_gold.py        T4–T5
│   │   ├── 05_carregar.py    C1
│   │   ├── 06_validar.py     C2
│   │   └── 07_consultas.py   Q1–Q8, tabelas e gráficos
│   ├── sql/                  serving (PostgreSQL), na ordem de uso
│   │   ├── 01_criar_tabelas.sql   DDL das dimensões, fatos e esquema conferencia
│   │   ├── 02_carregar.sql        \copy da gold
│   │   ├── 03_consultas.sql       Q1a a Q8; recorte em variáveis do psql (padrão: o do relatório)
│   │   └── 04_validar.sql         verificações e relatórios do C2
│   ├── censo_dw/             o pacote: a lógica, testada
│   │   ├── cli.py            python -m censo_dw <passo>; os scripts chamam main()
│   │   ├── config.py         leitura do YAML e caminhos (camadas, src/sql)
│   │   ├── spark.py  log.py  sessão Spark e mensagens
│   │   ├── utils/            http.py (TLS, novas tentativas), banco.py (psql)
│   │   ├── c01_bronze/       extracao_inep.py, extracao_ibge.py (E1), ingestao.py (E2)
│   │   ├── c02_silver/       limpeza.py (T1), integracao.py (T2), despivotagem.py (T3)
│   │   ├── c03_gold/         dimensoes.py (T4), fatos.py (T5), saida.py (CSV)
│   │   ├── c04_serving/      carga.py (C1), consultas.py (Q1–Q8 e gráficos)
│   │   └── c05_qualidade/    validacao.py (C2)
│   └── painel/               app Dash separado; não importa censo_dw
│       ├── app.py            layout, filtros e callbacks (gunicorn painel.app:server)
│       ├── consultas.py      executa os blocos de src/sql/03_consultas.sql com o recorte escolhido
│       ├── cubo.py           catálogo do explorador: estrelas, atributos, hierarquias e medidas
│       ├── explorador.py     aba Explorar o cubo: SQL com CUBE, operações OLAP, pivô e callbacks
│       ├── banco.py  config.py   pool psycopg; variáveis de ambiente PAINEL_*
│       ├── capitulos/        um módulo por capítulo: título-conclusão, gráficos, tabela, nota
│       ├── figuras.py  estilo.py  formato.py   Plotly, paleta por rede, números pt-BR
│       ├── sql/              anos.sql e municipios.sql (filtros); carga/: carregar.sh, papel_leitura.sql
│       └── Dockerfile  compose.yaml  .env.exemplo
├── tests/                    espelha src/censo_dw
│   ├── unit/                 test_config.py e uma pasta por subpacote testado (c01_bronze/ a c04_serving/, utils/, painel/)
│   ├── integracao/           camadas sobre dados sintéticos; fluxo com PostgreSQL; SQL do painel e do explorador
│   └── sinteticos.py         gerador de arquivos falsos no formato das fontes
├── docs/                     documentação numerada, relatórios e apresentações por entrega
├── data/                     fora do git: 01_bronze/, 02_silver/, 03_gold/
└── resultados/               fora do git: CSV das consultas
```

| Onde mexer | Quando |
|---|---|
| `config/pipeline.yaml` | nova fonte, novo ano com layout diferente, outro recorte |
| `src/censo_dw/cNN_<camada>/` | regra de limpeza, integração, dimensão ou fato |
| `src/sql/` | tabela do serving, consulta ou verificação de qualidade |
| `src/pipeline/` | só para um passo novo; a lógica vai para o pacote |

Convenções:
- código e nomes em português;
- `snake_case` nos módulos e `camelCase` nas colunas do modelo (como no relatório);
- comentários curtos explicando o porquê; explicações longas ficam em `docs/`;
- as camadas do pacote são numeradas na ordem do pipeline com o prefixo `c` (de camada), porque um nome de módulo Python não pode começar com dígito: `from censo_dw.c02_silver import limpeza`;
- os testes de `tests/unit/` espelham os subpacotes de `src/censo_dw/` (`tests/unit/c02_silver/`, ...).

## 7. Execução

```bash
make setup                     # .venv com requirements.txt
make tudo                      # src/pipeline/01_extrair ... 07_consultas, na ordem
make gold ANOS=2024            # um passo, sobrescrevendo o período do YAML
make teste                     # unidade e camadas sobre dados sintéticos
make teste-integrado           # inclui carga, validação e consultas no PostgreSQL
make relatorio                 # compila docs/relatorio/02
make guia                      # compila docs/guia/guia.pdf (pandoc e xelatex)
make painel                    # painel em containers (src/painel/compose.yaml)
```

`make relatorio` usa `pdflatex` e `bibtex` e precisa do pacote de idioma português (`texlive-lang-portuguese`). Sem ele, compile no Overleaf (`main.tex`, `referencias.bib` e `figuras/`).

Cada passo lê só a camada anterior, então pode ser repetido isoladamente. Todos os passos são idempotentes.

## 8. Riscos

| Risco | Mitigação |
|---|---|
| Layout muda entre anos (F1 em 2025; nomes técnicos de F2 até 2020) | de-paras em `config/pipeline.yaml`; a silver avisa colunas ausentes e falha se nenhuma coluna conhecida existir |
| Links do INEP sem padrão (F2 de 2015 a 2018) | `url_por_ano` em `config/pipeline.yaml` |
| Códigos de ausência (`--`, `***`, `ND`, `-`, 88888) | T1, com teste de unidade |
| Servidor do INEP instável | novas tentativas com espera crescente; falha de uma fonte não para as outras |
| Totais do DW divergirem das fontes | verificações de conferência no C2 |
