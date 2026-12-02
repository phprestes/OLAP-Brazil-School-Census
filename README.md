# Data Warehouse do Censo Escolar

Projeto da disciplina SCC0245 (Processamento Analítico de Dados, ICMC/USP): um *data warehouse* sobre a educação básica brasileira, com recorte configurável (Brasil, qualquer UF ou qualquer município) e foco inicial em São Carlos/SP.

## O que há aqui

- Implementação em **PostgreSQL + Python**, com a transformação em **Apache Spark (PySpark)**: cinco estrelas (`atendimentoEscolar`, `desempenhoEscolar`, `formacaoDocente`, `populacao` e `infraestruturaEscola`) em uma constelação de fatos.
- **Oito consultas OLAP** (Q1 a Q8), cada uma ligada a uma decisão de gestão, com tabelas e gráficos gerados por `analise/graficos.py`.
- Fontes públicas: microdados do Censo Escolar, Indicadores Educacionais e IDEB por escola (INEP), e população e localidades do IBGE.

> **Nota:** a documentação em `docs/` e o relatório descrevem o modelo com 7 estrelas (matrícula, rendimento e distorção, turmas e docentes em estrelas separadas) e um *lakehouse* medalhão com Delta Lake e DuckDB. A implementação junta matrícula, rendimento e distorção, turmas e docentes em `atendimentoEscolar` (mesmo grão: escola × etapa × ano) e usa Parquet na staging e PostgreSQL na consulta.

## Documentação

O entregável é o relatório em [`docs/relatorio/`](docs/relatorio/) (`main.tex` e `referencias.bib`, para o Overleaf). A documentação em `docs/` descreve o modelo com mais detalhe; o índice está em [`docs/README.md`](docs/README.md).

## Estrutura

```
etl/config.py              anos, UFs, URLs, de-paras, datas de referência, pasta de dados
etl/extrair.py             passo E1: baixa F1, F2, F3 e F4 para dados/brutos
etl/sessao.py              sessão Spark comum (modo local ou cluster)
etl/ingerir.py             passo E2 em PySpark: brutos (CSV, XLSX, JSON) -> staging em Parquet
etl/transformar.py         passos T1–T5 em PySpark: lê a staging e gera dados/tratados/*.csv
sql/01_criar_tabelas.sql   criação das dimensões e tabelas de fatos
sql/02_carregar.sql        carga dos CSVs tratados (\copy)
sql/03_consultas.sql       consultas Q1a, Q1b, Q2, Q3, Q4a, Q4b, Q5, Q6, Q7, Q8
sql/04_validar.sql         verificações da carga (passo C2)
analise/graficos.py        executa as consultas e gera tabelas (CSV) e gráficos (PNG)
tests/gerar_dados_sinteticos.py   dados falsos para testar o pipeline sem baixar nada
rnp.pem                    certificado intermediário do servidor do INEP (ver abaixo)
config/                    lista de fontes e layouts por ano (referência da documentação)
docs/                      documentação, relatório e apresentação
dados/                     brutos, staging e tratados (fora do git; recriados pelos scripts)
```

## Dados

Os dados não entram no repositório: licença CC BY-ND 3.0 do INEP e volume. O pipeline os baixa das fontes oficiais, com a verificação TLS sempre ligada.

## Requisitos

- PostgreSQL 14+ (com o cliente `psql` no PATH)
- Python 3.10+: `pip install -r requirements.txt` (inclui o `pyspark`)
- Java 17 ou 21, exigido pelo Spark: `sudo apt install openjdk-17-jre-headless`
  (confiram com `java -version`)

O Spark roda em modo local (`local[*]`, todos os núcleos, sem cluster). Variáveis
opcionais: `SPARK_DRIVER_MEMORY` (padrão `4g`; usem `8g` com todas as UFs e anos),
`SPARK_MASTER` e `SPARK_PARTICOES`. Para rodar num cluster (ex.: o da aula, com
`SPARK_MASTER=spark://<mestre>:7077`), a pasta `dados/` precisa estar num volume
visto por todos os nós de trabalho.

Outras variáveis: `ANOS` (ex.: `2024` ou `2022-2025`; padrão `2015-2025`),
`MUNICIPIOS` (códigos IBGE separados por vírgula), `DADOS` (pasta de dados; padrão
`dados`) e, em `graficos.py`, `PGDATABASE` e `RESULTADOS` (padrão `analise/resultados`).
O filtro de UF é `UFS` em `config.py` (hoje `[35]`, só São Paulo). Com ele, o topo do
roll-up da Q1a aparece como "Total carregado", e não como "Brasil".

**Certificado do INEP.** O servidor `download.inep.gov.br` não envia o certificado
intermediário da RNP, e o download falha com erro de SSL. O `rnp.pem` é esse
intermediário. Instalem uma vez no sistema e apontem o `requests` para o repositório
do sistema (ele usa o do `certifi` por padrão):

```bash
sudo cp rnp.pem /usr/local/share/ca-certificates/rnp-icpedu-gr46-2025.crt
sudo update-ca-certificates
export REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
```

O pipeline segue o padrão ELT da aula de Big Data Warehousing:

```
extrair.py (requests) -> dados/brutos -> ingerir.py (Spark, EL) -> dados/staging (Parquet)
  -> transformar.py (Spark, T) -> dados/tratados (CSV) -> psql \copy -> PostgreSQL
```

`ingerir.py` grava cada arquivo bruto em Parquet sem alterar os valores: F1 em
`staging/F1/ano=<ano>`, as planilhas em `staging/F2/<nome>` e `staging/F3/<nome>`,
e os JSON em `staging/F4/municipios` e `staging/F4/populacao`. O Parquet é colunar:
o CSV de F1 tem cerca de 400 colunas, e a transformação lê só as ~50 que usa. A
ingestão é incremental (só converte o que mudou desde a última execução;
`--forcar` refaz tudo). O Spark não lê `.xlsx` sem pacotes extras, então o pandas
só acha a linha de cabeçalho das planilhas do INEP antes de o Spark gravá-las.

## Como executar

Todos os comandos são executados na raiz do projeto.

```bash
createdb censo_dw
psql -d censo_dw -f sql/01_criar_tabelas.sql

# 1. Extração (F1, F2, F3 e F4; comecem com um ano: ANOS=2024 python etl/extrair.py)
python etl/extrair.py

# 2. Ingestão na staging (Parquet) e transformação
#    (comecem com um ano e uma UF; ver ANOS e UFS em config.py)
ANOS=2024 python etl/ingerir.py
ANOS=2024 python etl/transformar.py

# 3. Carga e validação
psql -d censo_dw -v ON_ERROR_STOP=1 -f sql/02_carregar.sql
psql -d censo_dw -f sql/04_validar.sql

# 4. Consultas e gráficos
psql -d censo_dw -f sql/03_consultas.sql
PGDATABASE=censo_dw python analise/graficos.py
```

Para testar o fluxo inteiro sem baixar nada:

```bash
python tests/gerar_dados_sinteticos.py                  # grava em tests/dados/brutos
DADOS=tests/dados ANOS=2022-2024 python etl/ingerir.py
DADOS=tests/dados ANOS=2022-2024 python etl/transformar.py
createdb censo_dw_teste
psql -d censo_dw_teste -f sql/01_criar_tabelas.sql
(cd tests && psql -d censo_dw_teste -v ON_ERROR_STOP=1 -f ../sql/02_carregar.sql)
PGDATABASE=censo_dw_teste RESULTADOS=tests/resultados python analise/graficos.py
```

Os dados sintéticos são falsos e ficam separados dos reais: arquivos em `tests/dados`,
banco `censo_dw_teste` e gráficos em `tests/resultados`. O gerador se recusa a rodar se
`DADOS` apontar para `dados/`. A carga é feita de dentro de `tests/` porque o
`02_carregar.sql` lê `dados/tratados/` relativo à pasta atual.

## Fontes: o que já foi conferido e o que falta

**Conferido** (páginas e API oficiais, dezembro de 2026):

- **F1, microdados do Censo:** `https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_{ano}.zip`
  para 2015 a 2024; em 2025 o nome termina em `_2025_.zip` (já tratado em `config.py`).
- **F2, rendimento e distorção por escola:**
  `.../informacoes_estatisticas/indicadores_educacionais/{ano}/tx_rend_escolas_{ano}.zip` e
  `.../{ano}/TDI_{ano}_ESCOLAS.zip`, padrão usado por vários projetos públicos para 2019 a 2025.
  Valores ausentes aparecem como `--` e `***` (ambos viram nulo).
- **F4, SIDRA 9514:** variável 93 (população residente), `c287` = idade,
  `c286/113635` = forma de declaração "Total"; sexo omitido = "Total". Cada município
  devolve cerca de 134 linhas (total, grupos, meses e idades simples); o ETL fica só com
  as idades simples de 0 a 17. Para São Carlos, as faixas batem com os números do
  relatório da 1ª entrega (10.626 pessoas de 0 a 3 anos, 6.082 de 4 a 5, etc.).

- **F2, AFD:** `.../indicadores_educacionais/{ano}/AFD_{ano}_ESCOLAS.zip` (mesmo padrão).
- **F3, IDEB por escola:** `https://download.inep.gov.br/ideb/resultados/divulgacao_{anos_iniciais|anos_finais|ensino_medio}_escolas_2025.zip`.
  O arquivo da edição de 2025 traz todas as edições; a planilha tem título e notas antes
  do cabeçalho, notas de rodapé no fim, `-` nos ausentes e a escola em `ID_ESCOLA`.

**A conferir ao rodar com os arquivos reais:**

1. **Nome do CSV dentro do ZIP de F1** (`microdados_ed_basica_{ano}.csv`), separador `;` e
   codificação latin-1 (Leia-me de cada ano). O `extrair.py` lista o conteúdo do ZIP se não achar.
2. **2025 em F1:** o pacote vem com uma tabela por assunto (Escola, Matrícula, Turma, Docente,
   Gestor, Curso Técnico), todas com uma linha por escola. `extrair.py` extrai as quatro usadas,
   `ingerir.py` grava cada uma em `staging/F1_tabelas/ano=2025/<tabela>` e `transformar.py`
   as junta por `CO_ENTIDADE`, reconstruindo o layout de 2015–2024 (`TABELAS_F1` em `config.py`).
3. **F2 antes de 2019:** o nome do ZIP pode ser outro; se o download falhar, baixem pela
   página do INEP e salvem como `dados/brutos/F2/rendimento_{ano}.xlsx` e `distorcao_{ano}.xlsx`.
   Planilhas `.xls` antigas exigem `pip install xlrd`.
4. **Nomes das colunas de F2 por etapa** (`COLUNAS_RENDIMENTO` e `COLUNAS_DISTORCAO`): mudam
   entre anos; o script avisa quando nenhuma coluna conhecida é encontrada.
5. **Datas de referência** do Censo de cada ano (Leia-me), em `DATAS_REFERENCIA_CENSO`.
6. **Colunas do IDEB e do AFD:** o ETL procura `VL_<medida>_<ano>` no IDEB e
   `<etapa>_CAT_<grupo>` no AFD (ex.: `FUN_AF_CAT_1`). Se não achar, avisa e mostra o arquivo.
7. **Edições do IDEB:** só entram as edições dentro de `ANOS` (bienais: 2015, 2017, ..., 2025).
   A Q5 e a Q8 usam a última edição carregada (hoje 2025); `ANOS` precisa incluir ao
   menos um ano de edição, senão as duas voltam vazias.

## Decisões de implementação

- As chaves artificiais são geradas em `transformar.py`, que precisa delas para
  trocar os códigos naturais nas tabelas de fatos; a carga é uma cópia direta.
- `escola` é uma dimensão que muda lentamente (tipo 2): uma nova versão é criada
  quando nome, zona ou dependência mudam, e cada fato aponta para a versão
  vigente no seu ano. Os atributos da escola vêm de F1, que prevalece sobre F2.
- `infraestrutura` é uma dimensão bugiganga: uma linha por combinação distinta
  dos 10 indicadores; nulo significa "não informado".
- Matrícula zero ou nula não gera linha. As taxas de F2 (ano letivo *t*) entram
  na linha do Censo *t* e ficam nulas nas etapas sem rendimento.
- A carga recarrega tudo (`TRUNCATE` + `\copy`), para poder ser repetida.
- O Spark grava cada tabela num único CSV (`coalesce(1)`) no formato do `\copy`:
  cabeçalho, nulo como campo vazio e aspas duplicadas. As chaves artificiais são
  numeradas numa ordem fixa (`row_number`), então são as mesmas a cada execução.
