# Modelagem dimensional

O modelo tem **7 estrelas** em uma constelação, **7 dimensões** e **8 consultas** ([`consultas.md`](consultas.md)). É o mesmo modelo do relatório (`docs/relatorio/main.tex`), que traz os desenhos na notação da disciplina; mudanças devem ser feitas nos dois.

**Convenção de hierarquia.** `a ≺ b` significa que `a` é mais detalhado que `b` (escola ≺ município). *Drill-down* desce a hierarquia; *roll-up* sobe.

## 1. Processos de negócio e grão

| # | Tabela de fatos | Processo | Grão (uma linha) | Dimensões | Fonte |
|---|---|---|---|---|---|
| 1 | `matricula` | matrícula | escola × etapa × ano-censo | tempo, escola, etapa | F1 Censo |
| 2 | `rendimentoDistorcao` | rendimento e distorção | escola × etapa × ano letivo | tempo, escola, etapa, infraestrutura | F2 Indicadores |
| 3 | `turmasDocentes` | turmas e docentes | escola × etapa × ano-censo | tempo, escola, etapa | F1 Censo |
| 4 | `desempenhoEscolar` | desempenho escolar (IDEB) | escola × etapa × edição bienal | tempo, escola, etapa, infraestrutura | F3 IDEB |
| 5 | `formacaoDocente` | formação docente (AFD) | escola × etapa × grupo de adequação × ano-censo | tempo, escola, etapa, grupoAdequacao | F2 Indicadores |
| 6 | `populacao` | população residente | município × idade × ano do Censo Demográfico | tempo, localizacao, faixaEtaria | F4 IBGE |
| 7 | `infraestruturaEscola` | infraestrutura | escola × ano-censo | tempo, escola, infraestrutura | F1 Censo |

**Por que escola e etapa.** O INEP publica os microdados do Censo ao nível de escola (LAI e LGPD), sem aluno, turma ou docente individuais. A matrícula por série só existe nos arquivos de 2023 em diante; de 2015 a 2022 há apenas o total por etapa. Para ter um grão uniforme em toda a série, as estrelas do Censo e dos Indicadores usam a etapa.

**Granularidade do tempo.** O nível mais detalhado é o **ano**: o Censo é um retrato em uma data de referência anual (última quarta-feira de maio), o rendimento é do ano letivo, o IDEB é bienal e a população é de 2022.

**Período.** 2015 a 2025 (`config/settings.yaml`). O arquivo do IDEB traz edições desde 2005, mas a Gold carrega só as de 2015 a 2025, que têm Censo para a infraestrutura e para os pesos.

## 2. Dimensões

| Dimensão | Atributos (PK em primeiro) | Hierarquias | Fonte |
|---|---|---|---|
| `tempo` | chaveTempo, ano, tipoAno, fase | ano ≺ fase | gerada |
| `escola` | chaveEscola, coEntidade, nomeEscola, zona, dependencia, esfera, codMunicipio, municipio, uf, regiao, pais | escola ≺ dependencia ≺ esfera; escola ≺ municipio ≺ uf ≺ regiao ≺ pais | F1, F2, F3, F4 |
| `etapa` | chaveEtapa, etapaDetalhada, nivel, faixaEtariaReferencia | etapaDetalhada ≺ nivel ≺ Educação Básica | de-para entre F1, F2, F3 |
| `infraestrutura` (bugiganga) | chaveInfraestrutura, temBiblioteca, temLabCiencias, temLabInformatica, temQuadra, temInternet, temBandaLarga, temAlimentacao, temAguaRedePublica, temEnergiaRedePublica, temEsgotoRedePublica | — | F1 |
| `grupoAdequacao` | chaveGrupoAdequacao, grupo, descricao | — | F2 (AFD), Nota Técnica INEP 020/2014 |
| `faixaEtaria` | chaveFaixaEtaria, idade, faixaEscolar, etapaReferencia | idade ≺ faixaEscolar | F4 |
| `localizacao` | chaveLocalizacao, codMunicipio, municipio, uf, regiao, pais | municipio ≺ uf ≺ regiao ≺ pais | F4 |

### 2.1 Dicionário de atributos

**tempo** (uma linha por par `ano`, `tipoAno`)

| Atributo | Significado | Papel |
|---|---|---|
| chaveTempo | chave artificial | chave |
| ano | ano civil de referência do fato | hierárquico |
| tipoAno | o que o ano significa para o fato: censo (foto de maio do Censo Escolar), letivo (ano letivo do rendimento), edição bienal (IDEB) ou censo demográfico (IBGE) | descritivo |
| fase | pré-pandemia (até 2019), pandemia (2020 e 2021), pós-pandemia (2022 em diante) | hierárquico |

**escola** (uma linha por escola e por versão cadastral)

| Atributo | Significado | Papel | Povoamento |
|---|---|---|---|
| chaveEscola | chave artificial; nova a cada versão cadastral | chave | gerada |
| coEntidade | código INEP da escola (8 dígitos) | natural | F1/F2 `CO_ENTIDADE`, F3 `ID_ESCOLA` |
| nomeEscola | nome da escola | descritivo | F1 `NO_ENTIDADE` |
| zona | urbana ou rural | classificatório | F1 `TP_LOCALIZACAO` (código); F2 `NO_CATEGORIA` (texto) |
| dependencia | federal, estadual, municipal ou privada | hierárquico | F1 `TP_DEPENDENCIA` (1–4); F2 `NO_DEPENDENCIA` e F3 `REDE` (texto) |
| esfera | pública ou privada | hierárquico | regra sobre `dependencia` |
| codMunicipio | código IBGE de 7 dígitos | hierárquico | F1 `CO_MUNICIPIO` |
| municipio, uf, regiao | nomes geográficos | hierárquico | F4, API de Localidades, pelo código |
| pais | Brasil | hierárquico | constante |

**etapa**

| Atributo | Significado | Papel |
|---|---|---|
| chaveEtapa | chave artificial | chave |
| etapaDetalhada | creche, pré-escola, anos iniciais, anos finais, ensino médio, EJA fundamental, EJA médio | hierárquico |
| nivel | educação infantil, ensino fundamental, ensino médio, EJA | hierárquico |
| faixaEtariaReferencia | idade adequada à etapa: 0–3, 4–5, 6–10, 11–14, 15–17 (o Dicionário de Indicadores, item C.3, usa 4–6 e 7–14; o modelo separa anos iniciais e finais) | descritivo |

Educação profissional e especial ficam fora: a especial em classes comuns e parte da profissional (integrada ao médio) já estão contadas nas etapas regulares. Em São Carlos, 2024, a soma de todas as colunas de etapa dá 56.347, contra 52.453 em `QT_MAT_BAS`.

**grupoAdequacao**: grupo 1 a 5 do AFD. 1: licenciatura na disciplina ou bacharelado com complementação pedagógica; 2: bacharelado na disciplina sem complementação; 3: licenciatura em outra área; 4: outra formação superior; 5: sem superior completo.

**faixaEtaria**: `idade` (0 a 17, convertida do texto do SIDRA), `faixaEscolar` (0–3, 4–5, 6–10, 11–14, 15–17) e `etapaReferencia`, com os mesmos valores de `etapa.faixaEtariaReferencia`.

**localizacao**: mesmos atributos geográficos de `escola`, com os mesmos nomes e valores (os nomes vêm de F4 nas duas); é a versão reduzida da hierarquia geográfica de `escola`, a partir do município.

### 2.2 Conformidade e escolhas de projeto

- **Dimensões conformadas.** `tempo`, `escola` e `etapa` são as mesmas em todas as estrelas que as usam. `localizacao` repete os níveis superiores de `escola`; `faixaEtaria.etapaReferencia` liga a população à etapa.
- **Tipo de ano.** O mesmo número de ano significa coisas diferentes em cada fonte. A dimensão `tempo` tem uma linha por par (`ano`, `tipoAno`), e cada fato aponta para a linha da sua origem. O *drill-across* junta pelo atributo `ano`, e não pela chave.
- **Dimensão que muda lentamente.** `escola`: uma mudança cadastral (dependência, zona) gera nova tupla com nova chave artificial; cada fato aponta para a versão vigente no seu ano.
- **Infraestrutura no fato.** A chave de `infraestrutura` em cada fato é a combinação de indicadores da escola no Censo do mesmo ano do fato.

## 3. Fatos e agregação

| Tabela de fatos | Medida | Classe | Agregação |
|---|---|---|---|
| matricula | `qtMatriculas` | semiaditiva | SOMA entre escolas, municípios e etapas; não no tempo (retrato anual) |
| rendimentoDistorcao | `taxaAprovacao`, `taxaReprovacao`, `taxaAbandono`, `taxaDistorcao` | não aditiva | média ponderada por `qtMatriculas` da mesma escola, etapa e ano |
| turmasDocentes | `qtTurmas` | semiaditiva | SOMA entre escolas e etapas; não no tempo |
| | `qtDocentes` | semiaditiva | SOMA entre escolas dentro de uma etapa, contando vínculos professor-escola; não entre etapas nem no tempo |
| desempenhoEscolar | `notaMatematica`, `notaPortugues`, `notaPadronizada`, `indicadorRendimento`, `ideb` | não aditiva | média ponderada por `qtMatriculas` (aproximação; ver abaixo) |
| formacaoDocente | `pcDocencias` | não aditiva | média ponderada por `qtTurmas` da mesma escola, etapa e ano |
| populacao | `qtPessoas` | semiaditiva | SOMA entre idades e municípios; não no tempo (retrato do Censo Demográfico; hoje só 2022) |
| infraestruturaEscola | `qtSalasUtilizadas`, `qtEquipDvd`, `qtEquipSom`, `qtEquipTv`, `qtEquipMultimidia` | semiaditiva | SOMA entre escolas; não no tempo |

- **IDEB.** O valor por escola é o oficial do INEP. A média entre escolas é aproximação: o INEP calcula o Ideb de rede e município a partir das notas e da aprovação da rede inteira, e a média de N × P não é o produto das médias.
- **`pcDocencias`.** Percentual das docências (professor × disciplina × turma) da escola, na etapa, em cada grupo; os cinco grupos somam 100%. As turmas aproximam o número de docências, que não é publicado.
- **Pesos.** Entram só no *roll-up*, nas consultas; nenhuma tabela de fatos guarda peso. O ano letivo *t* usa a matrícula do Censo *t*; a edição *t* do IDEB, o Censo *t*. Limitação: a taxa de rendimento é calculada sobre a situação do aluno no fim do ano, e o peso é a matrícula de maio.
- **Razões das consultas.** Taxa de escolarização bruta, turmas por sala, alunos por sala e alunos por equipamento multimídia são calculadas no nível pedido, depois de somar numerador e denominador.
- **Sem dados esparsos.** Zeros de matrícula e células `--` ou `ND` não geram linha de fato.

## 4. Recursos de modelagem

| Recurso | Uso |
|---|---|
| Chave artificial | todas as dimensões; o código natural (por exemplo `CO_ENTIDADE`) é atributo |
| Dimensão bugiganga | `infraestrutura`, ligada às estrelas 2, 4 e 7 |
| Dimensão que muda lentamente | `escola`, nova tupla por versão cadastral |
| Dimensão degenerada | não usada: nenhuma fonte pública traz identificador de matrícula, turma ou docente |
| Tabela de fatos sem fatos | não usada: a oferta de etapa equivale a haver linha em `matricula` |
