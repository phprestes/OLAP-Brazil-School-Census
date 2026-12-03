# Escopo geográfico

**Pergunta:** o projeto pode ser configurado para o Brasil inteiro, para qualquer estado ou para qualquer município?

**Resposta:** sim. As quatro fontes (Censo, Indicadores, IDEB e IBGE) publicam o território nacional completo, então o escopo é uma configuração, não uma limitação dos dados. A carga atual cobre o estado de São Paulo.

## 1. Hierarquia

```
município ≺ UF ≺ região ≺ país
```

A hierarquia fica só na dimensão `localizacao`, ligada a todas as tabelas de fatos. A escola aponta para o município do ano em `chaveLocalizacao`. Assim a população e a matrícula se juntam pela chave da mesma dimensão (Q6), e o *roll-up* do município à UF (Q1, Q2) usa os atributos de `localizacao`.

## 2. Cobertura por fonte

| Fonte | Brasil | Qualquer UF | Qualquer município | Qualquer escola | Evidência |
|---|---|---|---|---|---|
| F1 Censo Escolar | sim | sim | sim | sim | arquivo de 2024: 215.545 linhas, 27 UFs, 5.570 municípios |
| F2 Indicadores Educacionais | sim | sim | sim | sim | arquivos por escola de todo o país (cerca de 127 mil a 179 mil linhas por ano) |
| F3 IDEB por escola | sim | sim | sim | sim | `ID_ESCOLA` e `CO_MUNICIPIO` reais; anos finais, 48.021 linhas |
| F4 IBGE | sim | sim | sim | não | SIDRA 9514 e API de Localidades cobrem todos os municípios |

## 3. Como o escopo é aplicado

Em `config/pipeline.yaml`:

```yaml
recorte:
  ufs: [35]          # códigos IBGE; lista vazia = Brasil inteiro
  municipios: []     # códigos de 7 dígitos; vazio = todos os municípios das UFs
```

| Camada | Efeito do recorte |
|---|---|
| bronze | F1 a F3 chegam com o país inteiro; o SIDRA é pedido só para as UFs do recorte |
| silver | as tabelas de F1 e da população ficam só com as UFs e municípios do recorte (a população já vem recortada da extração); F2 e F3 cobrem o país inteiro |
| gold | F2 e F3 ficam só com as escolas do recorte, na ligação ao Censo (T5) |
| gold | `localizacao` traz todos os municípios do país; fatos e `escola`, só o recorte |

- O território das consultas é uma variável do psql em `src/sql/03_consultas.sql`: `cod_municipio` (padrão São Carlos, 3548906) e `uf` (padrão SP). Para outro território, passe `-v cod_municipio=<código IBGE> -v uf=<sigla>` ao `psql`, ou escolha o município no painel (`src/painel/`). O município precisa estar no recorte carregado.
- Com só SP carregado, o topo do *roll-up* da Q1 aparece como "Total carregado"; com todas as UFs, é o país.

## 4. Cuidados ao ampliar o escopo

- **Municípios pequenos:** poucas matrículas por escola deixam as taxas instáveis; a fonte marca células sem dado com `--`.
- **5.570 contra 5.571:** o Censo tem 5.570 municípios e a API do IBGE lista 5.571; escolas com município fora da lista do IBGE são descartadas na gold, com aviso.
- **Memória:** com todas as UFs, use `SPARK_DRIVER_MEMORY=8g` (o padrão do YAML é `4g`).
- **Redes por etapa:** cada rede oferta etapas diferentes; comparar redes exige fixar a etapa.
