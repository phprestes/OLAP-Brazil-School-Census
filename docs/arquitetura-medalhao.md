# Arquitetura: lakehouse medalhão

Este documento descreve como os dados fluem das fontes até as consultas. Ele substitui o antigo plano de estrutura do repositório.

## 1. Visão geral

```
Fontes (INEP, IBGE)
   │  download verificado (TLS ligado, md5 quando publicado)
   ▼
BRONZE   cópia fiel, imutável, tudo como texto + metadados de origem
   │  Spark: tipar, despivotar, padronizar códigos, harmonizar layouts por ano
   ▼
SILVER   tabelas limpas e conformadas, escopo nacional, uma linha = um fato da fonte
   │  Spark: chaves artificiais, dimensões desnormalizadas, fatos no grão definido
   ▼
GOLD     modelo dimensional (9 estrelas + constelação) + agregações pré-calculadas
   │  DuckDB lê o Gold em modo somente leitura
   ▼
SERVING  banco DuckDB com views de hierarquia e as consultas OLAP (sql/queries)
```

| Camada | Função | Quem escreve | Formato | Regra |
|---|---|---|---|---|
| **Bronze** | preservar a fonte exatamente como foi publicada | `src/censo_dw/bronze` | arquivos originais (ZIP/CSV/XLSX) em `landing/` e tabelas Delta com colunas de texto em `tables/` | nunca editar; reprocessar a partir daqui |
| **Silver** | dado confiável e padronizado, sem regra de negócio dimensional | `src/censo_dw/silver` | Delta, particionado por `ano` | tipos corretos, códigos canônicos, nulos explícitos, sem duplicatas |
| **Gold** | modelo dimensional para análise | `src/censo_dw/gold` | Delta (dimensões e fatos) | chaves substitutas, grão único por fato, FKs íntegras |
| **Serving** | consulta interativa | `src/censo_dw/serving` | DuckDB (`data/serving/dw.duckdb`) | só leitura sobre o Gold |

### 1.1 Escolhas

- **Spark (PySpark)** faz bronze → silver → gold: lê CSV e planilhas, despivota colunas largas, grava Delta particionado.
- **Delta Lake** como formato de tabela: transações, histórico de versões e evolução de esquema, úteis porque os layouts mudam entre anos. Se a leitura de Delta pelo DuckDB trouxer problema, o formato troca para Parquet puro sem mudar as camadas (`armazenamento.formato_tabelas` em `config/settings.yaml`).
- **DuckDB** na camada de consulta: sem servidor, lê o Gold direto e traz `ROLLUP`, `CUBE`, `GROUPING SETS` e `PIVOT`, que cobrem os operadores exigidos no enunciado.
- **Docker** para fixar versões de Java, Spark, Python e DuckDB; qualquer integrante ou avaliador roda o pipeline com os mesmos comandos.

## 2. Bronze

- Uma pasta por fonte e por ano: `data/bronze/landing/<fonte>/<ano>/`.
- Cada arquivo tem um registro no manifesto: URL, data do download, tamanho, hash (o md5 publicado pelo INEP quando existe) e versão do código.
- As tabelas Delta em `data/bronze/tables/` guardam o conteúdo como texto, com colunas de controle `_arquivo_origem`, `_planilha`, `_ano`, `_ingerido_em`. Nada é corrigido aqui, nem os cabeçalhos errados ou deslocados da fonte.
- **Conexão com o INEP:** o servidor `download.inep.gov.br` envia só o certificado da folha. O módulo de download completa a cadeia com o certificado intermediário (RNP ICPEdu GR46, indicado no próprio certificado) e mantém a verificação TLS **sempre ligada**. Detalhes em `config/sources.yaml`.
- Os links do INEP não seguem padrão único entre anos (nomes e pastas mudam); por isso ficam listados em `config/sources.yaml`.

## 3. Silver

Tabelas nacionais (todas as UFs e municípios), padronizadas e no grão da fonte, já despivotadas quando a fonte é larga.

| Tabela | Fonte | Grão | Observações |
|---|---|---|---|
| `censo_escola` | Censo | escola × ano | cadastro, localização, endereço |
| `censo_matricula_etapa` | Censo | escola × etapa × ano (série guardada de 2023 em diante) | despivota `QT_MAT_*`; sentinelas viram nulo |
| `censo_turma_docente_etapa` | Censo | escola × etapa × ano | despivota `QT_TUR_*` e `QT_DOC_*` |
| `indicador_distorcao` | Indicadores | escola × etapa × ano | despivota etapas (e séries); `--` vira nulo |
| `indicador_rendimento` | Indicadores | escola × etapa × tipo de taxa × ano letivo | aprovação, reprovação, abandono |
| `censo_oferta_etapa` | Censo | escola × etapa × ano | flags de etapa (“possui uma ou mais matrículas”) |
| `censo_infraestrutura` | Censo | escola × ano | flags contínuas em 2015–2024 (dimensão bugiganga) e medidas contínuas (estrela 9) |
| `indicador_formacao_docente` | Indicadores (AFD) | escola × etapa × grupo × ano | despivota os grupos 1 a 5 |
| `ideb_escola` | IDEB | escola × etapa × edição | arquivo de 2025 despivotado por edição (2005–2025); `ND` e `-` viram nulo |
| `saeb_proficiencia_uf` | SAEB | UF × série × perfil × rede × edição | agregado dos microdados com o peso amostral; nenhum aluno é guardado |
| `ibge_populacao_idade` | IBGE | município × idade × ano | Censo 2022, idades de 0 a 17 anos |
| `ibge_localidade` | IBGE | município | hierarquia territorial completa |

Regras da Silver: tipos explícitos; códigos canônicos (cor/raça, dependência, sexo, etapa, município de 7 dígitos); layout por ano em `config/layouts/*.yaml`; colunas `_dq_*` marcam registros com problema em vez de descartá-los em silêncio.

## 4. Gold

- **Dimensões (10):** `tempo`, `escola` (com dependência e hierarquia geográfica), `etapa`, `infraestrutura` (bugiganga), `grupoAdequacao`, `faixaEtaria`, `localizacao`, `unidadeFederacao`, `rede` e `perfilAluno`.
- **Fatos:** nove estrelas definidas em [`modelagem.md`](modelagem.md), mais as agregações pré-calculadas usadas pelas consultas.
- Chaves substitutas inteiras em todas as dimensões; o código natural da fonte vira atributo.
- **Escopo:** a Gold materializa o recorte definido em `config/settings.yaml` (Brasil, UF ou município, mais UFs de comparação). Ver [`escopo-geografico.md`](escopo-geografico.md).

## 5. Qualidade

Verificações executadas ao fim de cada camada:

| Verificação | Camada |
|---|---|
| hash do arquivo confere com o md5 publicado | Bronze |
| número de colunas e rótulos conferem com `config/layouts/` do ano | Bronze → Silver |
| sentinelas (88888, 99999, 77777) e `--` tratados | Silver |
| unicidade da chave natural de cada tabela | Silver |
| grão único por fato; toda FK existe na dimensão; sem nulos em chaves | Gold |
| mesmo total ao subir de escola para município, UF e Brasil | Gold |


## 6. Estrutura do repositório

```
.
├── README.md
├── Makefile                  # alvos: bronze, silver, gold, serving, queries, test, all
├── docker-compose.yml
├── docker/Dockerfile         # Java + Spark + Delta + DuckDB, versões fixas
├── pyproject.toml
├── config/
│   ├── settings.yaml         # período, escopo geográfico, formato das tabelas
│   ├── sources.yaml          # URLs, cadeia TLS, nomes de tabelas-chave
│   └── layouts/              # colunas por ano e por arquivo
├── data/                     # fora do git
│   ├── bronze/  silver/  gold/  serving/
├── docs/                     # esta documentação
│   ├── relatorio/            # relatório (LaTeX) para o Overleaf
│   └── historico/            # documentos superados, mantidos por registro
├── src/censo_dw/
│   ├── cli.py  config.py  spark.py
│   ├── common/               # http (TLS), hashing, delta, escopo
│   ├── bronze/               # um módulo por fonte (Censo, Indicadores, IDEB, SAEB, IBGE) + manifesto
│   ├── silver/               # um módulo por fonte + mappings/
│   ├── gold/{dims,facts}/    # um módulo por dimensão e por fato
│   ├── serving/              # carga no DuckDB e views
│   └── quality/              # verificações e conciliação
├── sql/{ddl,views,queries}/  # DDL, hierarquias e as consultas Q1 a Q10
├── notebooks/
├── tests/{unit,integration,fixtures}/
└── .github/workflows/ci.yml
```

Convenções: `snake_case`; prefixos `dim_` e `fato_`; um arquivo por tabela; comentários curtos explicando o porquê; explicações longas em `docs/`.

## 7. Execução

```
make bronze     # baixa e registra no manifesto
make silver     # padroniza e despivota
make gold       # dimensões e fatos do escopo configurado
make serving    # carrega o DuckDB e as views
make queries    # executa as consultas de sql/queries e salva os resultados
make test       # testes unitários e de integração (amostra em tests/fixtures)
make all
```

Todas as etapas são idempotentes: rodar de novo produz o mesmo resultado.

## 8. Marcos

| Marco | Entrega | Aceite |
|---|---|---|
| M1 Infraestrutura | Docker, Makefile, `config/`, CI | o container sobe e executa Spark e DuckDB |
| M2 Bronze | download das fontes (Censo, Indicadores, IDEB, SAEB, IBGE) com manifesto | hashes conferem; todos os anos do período presentes |
| M3 Silver | tabelas padronizadas | unicidade e layouts |
| M4 Gold núcleo | dimensões `tempo`, `escola`, `etapa` e estrelas 1, 2 e 3 | grão único e FKs íntegras |
| M5 Serving núcleo | DuckDB, views e consultas Q1 a Q5 (as do enunciado) | todas as consultas rodam e conferem com resultado manual |
| M6 Gold ampliado | estrelas 4 a 9 e dimensões restantes | grão único e FKs íntegras |
| M7 Serving ampliado | consultas Q6 a Q10 | rodam e conferem |
| M8 Entrega | relatório e apresentação | todos os integrantes apresentam |

## 9. Riscos

| Risco | Mitigação |
|---|---|
| Layout muda entre anos (Censo em 2025; indicadores em 2015) | `config/layouts/` por ano e teste de esquema na passagem Bronze → Silver |
| Links do INEP sem padrão | lista explícita em `config/sources.yaml` |
| Códigos sentinela e ausências codificadas como zero | tratamento na Silver com teste |
| Escopo crescer | entregar o núcleo (estrelas 1 a 3 e Q1 a Q5) antes das estrelas 4 a 9 |
| IDEB republicado a cada edição | usar o arquivo mais recente (hoje, 2025), que traz todas as edições |
| SAEB com máscaras e variáveis que mudam de nome entre edições | restringir ao nível UF e mapear as variáveis por edição em `config/layouts/saeb.yaml` |
