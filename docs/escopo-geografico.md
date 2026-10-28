# Escopo geográfico

**Pergunta:** o projeto pode ser configurado para o Brasil inteiro, para qualquer estado ou para qualquer município?

**Resposta:** sim. As quatro fontes (Censo, Indicadores, IDEB e IBGE) publicam o território nacional completo, então o escopo é uma configuração, não uma limitação dos dados.

## 1. Hierarquia

```
escola ≺ município ≺ UF ≺ região ≺ país
```

A hierarquia fica dentro da dimensão `escola`. A estrela de população, que é de grão municipal, usa a dimensão `localizacao`, com os mesmos níveis a partir do município e os mesmos valores. Cada fato sobe a hierarquia por agregação (*roll-up*).

## 2. Cobertura por fonte

| Fonte | Brasil | Qualquer UF | Qualquer município | Qualquer escola | Evidência |
|---|---|---|---|---|---|
| F1 Censo Escolar | sim | sim | sim | sim | arquivo de 2024: 215.545 linhas, 27 UFs, 5.570 municípios |
| F2 Indicadores Educacionais | sim | sim | sim | sim | arquivos por escola de todo o país (cerca de 127 mil a 179 mil linhas por ano) |
| F3 IDEB por escola | sim | sim | sim | sim | `ID_ESCOLA` e `CO_MUNICIPIO` reais; anos finais, 48.021 linhas |
| F4 IBGE | sim | sim | sim | não | SIDRA 9514 e API de Localidades cobrem todos os municípios |

## 3. Como o escopo é aplicado

- **Bronze e Silver são sempre nacionais.** Os arquivos já chegam com o país inteiro e o volume por ano é pequeno para o Spark.
- **O escopo filtra a Gold.** Em `config/settings.yaml`:

```yaml
escopo:
  nivel: municipio        # brasil | uf | municipio
  ufs: [SP]               # usado quando nivel = uf
  municipios: [3548906]   # códigos IBGE de 7 dígitos
comparacao:
  ufs: [SP]               # UFs materializadas além do escopo
  brasil: true            # agregados nacionais por etapa, rede e ano
```

| `nivel` | O que a Gold materializa |
|---|---|
| `brasil` | todas as escolas e municípios |
| `uf` | escolas e municípios das UFs listadas, mais as UFs de comparação e os agregados nacionais |
| `municipio` | escolas dos municípios listados, mais as UFs de comparação e os agregados nacionais |

Os agregados de comparação (UF e Brasil) são o que permite à Q2 comparar o território com a UF e o país mesmo com escopo municipal. Nenhum código fixa São Carlos.

- **Consultas parametrizadas.** As consultas recebem o nível e o código territorial (`:nivel`, `:codigo`).

## 4. Cuidados ao ampliar o escopo

- **Municípios pequenos:** poucas matrículas por escola deixam as taxas instáveis; a fonte marca células sem dado com `--`.
- **5.570 contra 5.571:** o Censo tem 5.570 municípios e a API do IBGE lista 5.571; `escola` e `localizacao` registram a diferença.
- **Redes por etapa:** cada rede oferta etapas diferentes; comparar redes exige fixar a etapa.
