# Escopo geográfico

**Pergunta:** o projeto pode ser configurado para o Brasil inteiro, para qualquer estado ou para qualquer município de qualquer estado?

**Resposta:** sim, exceto no SAEB. O Censo, os Indicadores, o IDEB e o IBGE publicam o território nacional completo, então o escopo é uma configuração, não uma limitação dos dados. Os microdados do SAEB só têm geografia real no nível de UF.

## 1. Hierarquia

```
Escola ≺ Município ≺ UF ≺ Região ≺ Brasil
Município ≺ Microrregião ≺ Mesorregião ≺ UF
Município ≺ Região geográfica imediata ≺ Região geográfica intermediária ≺ UF
```

A ordem vai do nível mais detalhado para o menos detalhado (convenção de [`modelagem.md`](modelagem.md)). A hierarquia geográfica fica dentro da dimensão `escola` (escola, município, microrregião, mesorregião, UF, região e país), como a dimensão `filial` do material de aula. Para as estrelas de grão mais grosso há dimensões com os níveis agregados: `localizacao` (a partir do município) e `unidadeFederacao` (a partir da UF). Cada fato aponta para a dimensão do seu grão e sobe a hierarquia por agregação (*roll-up*).

## 2. Cobertura por fonte

| Fonte | Brasil | Qualquer UF | Qualquer município | Qualquer escola | Evidência |
|---|---|---|---|---|---|
| Censo Escolar (microdados) | sim | sim | sim | sim | arquivo de 2024: 215.545 linhas, 27 UFs, 5.570 municípios |
| Indicadores Educacionais | sim | sim | sim | sim | arquivos por escola: cerca de 127 mil a 179 mil linhas por ano, todo o país |
| IDEB por escola | sim | sim | sim | sim | `ID_ESCOLA` e `CO_MUNICIPIO` reais; em 2021, 46.257 linhas de anos finais |
| IBGE | sim | sim | sim | não | API de Localidades; SIDRA 9514 aceita qualquer município |
| **SAEB (microdados, estrela 8)** | sim | **sim (`ID_UF`)** | **não** | **não** | `ID_MUNICIPIO` e `ID_ESCOLA` são códigos fictícios iniciados em 6 |

Consequência: as estrelas 1 a 7 e 9 funcionam para qualquer escopo. A estrela 8 (SAEB) funciona para Brasil, região e qualquer UF, mas não por município nem por escola; o desempenho por escola vem do IDEB (estrela 4).

## 3. Como o escopo é aplicado

- **Bronze e Silver são sempre nacionais.** Os arquivos já chegam com o país inteiro e o volume por ano (cerca de 215 mil escolas) é pequeno para o Spark; filtrar cedo só criaria retrabalho quando o escopo mudasse.
- **O escopo filtra a Gold.** Em `config/settings.yaml`:

```yaml
escopo:
  nivel: municipio        # brasil | uf | municipio
  ufs: [SP]               # usado quando nivel = uf
  municipios: [3548906]   # códigos IBGE de 7 dígitos
comparacao:
  ufs: [SP]               # materializadas além do escopo
```

| `nivel` | O que a Gold materializa |
|---|---|
| `brasil` | todas as escolas e municípios; as UFs de comparação já estão incluídas |
| `uf` | todas as escolas e municípios das UFs listadas, mais as UFs de comparação |
| `municipio` | as escolas dos municípios listados, mais as UFs de comparação em nível de UF e município |

Exemplos: `nivel: brasil` gera o modelo nacional; `nivel: uf` com `ufs: [MG]` gera Minas Gerais; `nivel: municipio` com `municipios: [3106200]` gera Belo Horizonte. Nenhum código fixa São Carlos.

- **Consultas parametrizadas.** As consultas em `sql/queries/` recebem o nível e o código territorial (por exemplo, `:nivel` e `:codigo`) em vez de um município fixo.

## 4. Cuidados ao ampliar o escopo

- **Municípios pequenos:** cada escola e município tem poucas matrículas; taxas por série podem ser instáveis e a fonte marca células sem dado com `--`.
- **5.570 contra 5.571:** o Censo tem 5.570 municípios e a API de Localidades do IBGE lista 5.571; as dimensões `escola` e `localizacao` devem incluir os dois conjuntos e registrar a diferença.
- **Redes por etapa:** em qualquer território, comparar redes exige filtrar a dependência, porque cada rede oferta etapas diferentes.
- **Volume dos fatos:** o número de linhas das estrelas cresce com o escopo; o grão não muda.
