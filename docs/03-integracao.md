# Integração entre fontes (T1 a T3)

Regras que a camada silver aplica quando o mesmo dado vem de fontes diferentes ou de anos com codificações diferentes, e a resolução do tempo na gold. As fontes são F1 (Censo), F2 (Indicadores), F3 (IDEB) e F4 (IBGE), como no relatório 02 (Seção 4.2). Os de-paras ficam em `config/pipeline.yaml`; o código, em `src/censo_dw/c02_silver/`.

## 1. T1: limpeza (`c02_silver/limpeza.py`)

| Valor | Origem | Regra |
|---|---|---|
| `--`, `***` | F2 | nulo |
| `ND`, `-` | F3 | nulo |
| 88888 | quantidades de equipamentos em F1, desde 2019 (valor extremo) [V]; a limpeza o trata como nulo em qualquer coluna numérica, porque nenhuma contagem real chega a esse valor | nulo |
| vírgula decimal (`95,3`) | F2, F3 | ponto decimal; texto vira número |
| nome da escola | F1 `NO_ENTIDADE` | maiúsculas, sem espaços repetidos |
| idade do SIDRA (`Menos de 1 ano`, `1 ano`, `12 anos`) | F4 | inteiro; total, grupos (`0 a 4 anos`) e meses são descartados |
| notas de rodapé e títulos das planilhas | F2, F3 | linhas sem código de escola numérico são descartadas |

As marcas de ausência estão em `nulos` e `codigos_nulos` no YAML. 99999, 77777 e zero como ausência em `QT_*` aparecem em relatos de terceiros, sem confirmação nos dicionários [P].

## 2. T2: integração (`c02_silver/integracao.py`)

### 2.1 Conflitos de nome

| Entidade | Chave canônica | Onde aparece |
|---|---|---|
| Escola | `coEntidade`, código INEP de 8 dígitos | F1 e F2 `CO_ENTIDADE` (ou `PK_COD_ENTIDADE` e `COD_ENTIDADE` em planilhas antigas); F3 `ID_ESCOLA` |
| Município | `codMunicipio`, código IBGE de 7 dígitos | F1 `CO_MUNICIPIO`; F4 (código do município no SIDRA e na API) |

`ID_ESCOLA` e `CO_ENTIDADE` são o mesmo código [V].

### 2.2 Conflitos de valores

| Tema | Representações | Regra |
|---|---|---|
| Dependência | F1 código 1–4; F2 `NO_DEPENDENCIA` e F3 `REDE`, em texto | F1 prevalece: `dependencia` (Federal, Estadual, Municipal, Privada) e `esfera` (Pública, Privada) |
| Zona | F1 `TP_LOCALIZACAO` (1, 2); F2 `NO_CATEGORIA`, em texto | F1 prevalece: Urbana, Rural |
| Nomes geográficos | F1 e F4 | F4 prevalece: município, UF e região da API de Localidades, pelo código |
| Etapa | colunas por etapa em F1 e F2; um arquivo por etapa em F3; colunas por etapa no AFD | de-paras `etapas_f1`, `rendimento`, `distorcao`, `etapas_afd` e `fontes.f3.etapas` |
| Faixa etária × etapa | idades de F4; etapas de F1 | 0–3 creche, 4–5 pré-escola, 6–10 anos iniciais, 11–14 anos finais, 15–17 médio |

Em F1, dependência e zona são lidas sempre do Censo, e a dimensão `escola` vem só de F1. Os textos de F2 e F3 não são usados.

### 2.3 Conflitos de layout entre anos

| Fonte | Mudança | Tratamento |
|---|---|---|
| F1 | tabela única de escolas até 2024; uma tabela por assunto em 2025 | as tabelas escola, matrícula, turma e docente são juntadas por `CO_ENTIDADE`, reconstruindo o layout anterior (`fontes.f1.tabelas`) |
| F1 | colunas ausentes em algum ano | a silver avisa e preenche com nulo |
| F2 rendimento | nomes antigos (`tap_*`, `tre_*`, `tab_*`) até 2020, novos (`1_CAT_*`…) a partir de 2021; nos antigos, os nomes não correspondem às séries (`tap_F04` = anos finais) | de-para `rendimento`, montado pelos rótulos legíveis |
| F2 distorção | nomes antigos (`TDI_*`) até 2018, novos (`*_CAT_0`) a partir de 2019 | de-para `distorcao` |
| F2 | planilha sem nenhuma coluna conhecida | erro, pedindo para atualizar o YAML |
| F3 | todas as edições em colunas (`VL_OBSERVADO_2005` … `_2025`) | despivotar por edição (T3); só as edições do período |

### 2.4 Ligação ao Censo

As linhas de F2 e F3 recebem as chaves da escola no Censo do mesmo ano. A função fica em `c02_silver/integracao.py` (`ligar_ao_censo`), mas roda na gold, ao montar os fatos (T5): na silver, F2 e F3 ainda cobrem o país inteiro.
- **Escolas fora do recorte** (outras UFs ou municípios) são ignoradas, com uma mensagem informativa.
- **Escolas do recorte sem registro no Censo do ano** são descartadas, com aviso.
- **Rendimento ou distorção sem matrícula** na escola, etapa e ano também são descartados, com aviso.

## 3. T3: despivotagem (`c02_silver/despivotagem.py`)

| Origem | Colunas | Linhas geradas |
|---|---|---|
| F1 | `QT_MAT_<etapa>`, `QT_TUR_<etapa>`, `QT_DOC_<etapa>` | (escola, etapa, ano); matrícula zero ou nula não gera linha |
| F2 rendimento e distorção | uma coluna por medida e etapa | (escola, etapa, ano), com uma coluna por taxa; célula nula (`--`) não gera linha |
| F2 AFD | `<etapa>_CAT_<grupo>` | (escola, etapa, grupo, ano); grupo nulo não gera linha |
| F3 | `VL_<medida>_<edição>` | (escola, etapa, edição); edição sem nenhum resultado não gera linha |

## 4. Tempo (gold, `c03_gold/dimensoes.py`)

O mesmo número de ano significa coisas diferentes em cada fonte: retrato de maio (F1), ano letivo (F2), edição bienal (F3) e Censo Demográfico (F4). A dimensão `tempo` é um calendário diário, e cada fato aponta para uma data:

| Fato | Data |
|---|---|
| Censo do ano *t* (F1) | data de referência do Censo *t*: última quarta-feira de maio, ou a data de `datas_referencia_censo` |
| Taxas do ano letivo *t* (F2) | a mesma data do Censo *t* |
| Edição *t* do IDEB (F3) | a mesma data do Censo *t* |
| População (F4) | 31/07/2022 (`fontes.f4.data_referencia`) |

**Rendimento e ano letivo.** O rendimento de um ano letivo só é apurado no Censo seguinte, mas o ano no nome do arquivo é o ano letivo avaliado: as taxas de aprovação por série do arquivo de 2021 coincidem com as do IDEB 2021 [V]. Por isso as taxas do ano letivo *t* ficam na linha do Censo *t*, ao lado da matrícula de maio que serve de peso. A limitação é que a taxa usa a situação do aluno no fim do ano, e o peso, a matrícula de maio.

**Comparação com a população.** A matrícula de 2022 e a população de 2022 apontam para datas diferentes (25/05 e 31/07), então a Q6 as junta pelo atributo `tempo.ano`, além de `chaveLocalizacao`.

## 5. Docentes antes de 2022

O INEP publicou uma nota (01/11/2022) informando que as contagens de docentes dos microdados de 2007 a 2021 tinham um deslocamento de linhas; as versões corrigidas foram republicadas. O extrator baixa sempre o pacote atual do portal, que já traz a versão corrigida.
