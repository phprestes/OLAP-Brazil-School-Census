# Integração entre fontes

Regras que a camada Silver aplica quando o mesmo dado vem de fontes diferentes ou de anos com codificações diferentes. As fontes são F1 (Censo), F2 (Indicadores), F3 (IDEB) e F4 (IBGE), como no relatório.

## 1. Chaves

| Entidade | Chave canônica | Onde aparece |
|---|---|---|
| Escola | código INEP de 8 dígitos | F1 e F2 `CO_ENTIDADE`; F3 `ID_ESCOLA` |
| Município | código IBGE de 7 dígitos | F1, F2 e F3 `CO_MUNICIPIO`; F4 (código do município no SIDRA e na API) |

`ID_ESCOLA` e `CO_ENTIDADE` são o mesmo código [V]. As planilhas podem trazê-lo como número; o ETL padroniza para texto de 8 dígitos e procura o código em todas as versões da dimensão `escola`, não só no Censo mais recente. Em São Carlos, a única escola de ensino médio do IDEB sem par no Censo de 2024 (SESI 106, 35115228) foi extinta em 2022 e casa com os Censos anteriores [V].

## 2. Padronização de valores

| Tema | Representações | Regra |
|---|---|---|
| Dependência | F1 código 1–4; F2 `NO_DEPENDENCIA` (`Dependad` nos arquivos antigos) e F3 `REDE`, em texto | `dependencia` (federal, estadual, municipal, privada) e `esfera` (pública, privada); F1 prevalece |
| Zona | F1 `TP_LOCALIZACAO` (1 urbana, 2 rural); F2 `NO_CATEGORIA` (`TIPOLOCA` nos arquivos antigos), em texto | urbana, rural; F1 prevalece |
| Nomes geográficos | F1 traz nomes; F4 é a referência | município, UF e região lidos de F4 pelo código, em `escola` e em `localizacao` |
| Etapa | colunas por etapa de F1 e F2; um arquivo por etapa em F3; colunas por etapa do AFD | de-para único para (`etapaDetalhada`, `nivel`), detalhado no relatório |
| Idade | F4 em texto (“Menos de 1 ano”, “1 ano”…) | inteiro de 0 a 17 |
| Faixa etária × etapa | idades de F4; etapas de F1 | 0–3 creche, 4–5 pré-escola, 6–10 anos iniciais, 11–14 anos finais, 15–17 médio (o Dicionário de Indicadores, item C.3, usa 4–6 e 7–14) |
| Tempo | ano-censo (F1), ano letivo (F2, rendimento), edição bienal (F3), Censo Demográfico (F4) | uma linha por par (`ano`, `tipoAno`) em `tempo`; cada fato aponta para a linha da sua origem e as estrelas se juntam pelo atributo `ano` |

## 3. Layouts por ano

| Fonte | Mudança | Tratamento |
|---|---|---|
| F1 | arquivo único até 2024; seis tabelas em 2025 | `censo_arquivo_unico.yaml` e `censo_tabelas_2025.yaml`; junção por `CO_ENTIDADE` |
| F1 | matrícula por série só a partir de 2023 | grão de etapa em todos os anos |
| F2 rendimento | nomes técnicos antigos (`tap_*`, `tre_*`, `tab_*`) até 2020, novos (`1_CAT_*`…) a partir de 2021; nos antigos, os nomes não correspondem às séries (`tap_F04` = anos finais, `tap_F58` = 1º ano) | mapeamento pelos rótulos legíveis, em `indicadores_rendimento.yaml` |
| F2 distorção | nomes antigos (`TDI_*`, `DEPENDAD`) até 2018, novos (`FUN_CAT_0`…) a partir de 2019; 2015 usa `Código da UF` e `Rede` | `indicadores_tdi.yaml` |
| F3 | todas as edições em colunas (`VL_OBSERVADO_2005` … `_2025`) | despivotar por edição; a Gold usa 2015 a 2025 |

## 4. Valores especiais

| Valor | Origem | Regra |
|---|---|---|
| `--` | F2 | nulo |
| `ND`, `-` | F3 | nulo |
| 88888 | quantidades de equipamentos em F1, desde 2019 (valor extremo) [V] | nulo |
| 99999, 77777; zero como ausência | colunas `QT_*` de F1 (relato de terceiros) [P] | conferir no dicionário de cada ano |
| matrícula 0 ou nula | F1 | não gera linha de fato |

## 5. Rendimento e ano letivo

O rendimento de um ano letivo só é apurado no Censo do ano seguinte, mas o ano no nome do arquivo é o **ano letivo** avaliado: as taxas de aprovação por série do arquivo de 2021 coincidem com as do IDEB 2021 [V]. O fato aponta para (`ano` = letivo, `tipoAno` = letivo) e se alinha à matrícula do Censo do mesmo ano.

## 6. Docentes antes de 2022

O INEP publicou uma nota (01/11/2022) informando que as contagens de docentes dos microdados de 2007 a 2021 tinham um deslocamento de linhas; as versões corrigidas foram republicadas. A carga usa sempre a versão corrigida e registra a versão no manifesto.
