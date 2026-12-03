# Viabilidade: o modelo cabe nos dados?

Verificação do modelo ([`02-modelagem.md`](02-modelagem.md)) contra os arquivos oficiais, com São Carlos como teste. **[V]** conferido nos arquivos; **[P]** pendente. Detalhes das fontes em [`01-dados-e-perguntas.md`](01-dados-e-perguntas.md). A verificação foi feita na 1ª entrega, antes da implementação. Hoje, o passo C2 (`src/sql/04_validar.sql`) confere a carga contra os totais das fontes a cada execução.

## 1. Estrelas

| Estrela | Veredito | Evidência |
|---|---|---|
| 1 `atendimentoEscolar` | cabe no grão de etapa | matrícula, turmas e docentes por etapa em 2015, 2020, 2022–2025 (em 2025, tabelas Matrícula, Turma e Docente); séries só de 2023 em diante; rendimento e distorção em 22 planilhas de 2015 a 2025, taxas por etapa em todos os anos; ano do arquivo = ano letivo (96 de 96 taxas iguais às do IDEB 2021) [V] |
| 2 `desempenhoEscolar` | cabe | arquivo da edição de 2025 com todas as edições; códigos casam com o Censo de 2024 em 29 de 29 (anos iniciais), 28 de 28 (anos finais) e 25 de 26 (médio); a que falta foi extinta em 2022 e casa com Censos anteriores [V] |
| 3 `formacaoDocente` | cabe | AFD de 2016 a 2025, mesmo cabeçalho; grupos somam 100% [V] |
| 4 `populacao` | cabe, um ano | SIDRA 9514, Censo 2022 [V] |
| 5 `infraestruturaEscola` | cabe | salas e equipamentos nos anos conferidos (2015, 2020, 2022–2025); código 88888 tratado como nulo; transporte fora (só de 2023 em diante) [V] |

## 2. Dimensões

| Dimensão | Evidência |
|---|---|
| tempo | calendário diário gerado, sem depender das fontes |
| escola | `CO_ENTIDADE`, `NO_ENTIDADE`, `TP_LOCALIZACAO`, `TP_DEPENDENCIA` em todos os anos conferidos [V]; o município (`CO_MUNICIPIO`) vai para `localizacao`; endereço, bairro e distrito ficam fora por não serem contínuos [V] |
| etapa | de-para entre colunas de etapa de F1, F2 e arquivos do IDEB (`config/pipeline.yaml`) |
| infraestrutura | as 10 flags existem nos anos conferidos (2015, 2020, 2022–2025) [V] |
| grupoAdequacao | grupos 1 a 5 pela Nota Técnica INEP nº 020/2014 [V] |
| faixaEtaria | idades 0 a 17 do SIDRA [V] |
| localizacao | API de Localidades e código do SIDRA [V] |

## 3. Consultas (testadas em São Carlos)

| Consulta | Veredito | Resultado de teste |
|---|---|---|
| Q1 | cabe | fundamental 2024: 28.258 = 16.066 + 12.192 [V] |
| Q2 | cabe | abandono nos anos finais, ano letivo 2023: estadual 0,87%, municipal 0,21%, privada 0,0% [V] |
| Q3 | cabe | rede estadual 2024: 260 turmas e 578 vínculos (anos finais), 217 e 525 (médio) [V] |
| Q4 | cabe | anos finais 2024: estadual 8.112, municipal 847, privada 3.233 [V] |
| Q5 | cabe | 24 escolas de anos finais com as quatro medidas em 2023 [V] |
| Q6 | cabe | 2022: creche 57,3%, pré-escola 90,9%, anos iniciais 105,0%, anos finais 106,0%, médio 105,7% [V] |
| Q7 | cabe | matrículas por sala 2024, levantadas nos arquivos na 1ª entrega: estadual 43,9, municipal 27,2, privada 16,5 [V] (a carga atual dá 44,7, 27,2 e 16,0); turmas por sala é a leitura principal |
| Q8 | cabe | em São Carlos, 28 escolas de anos finais caem em 8 combinações de infraestrutura (Censo 2023) [V]; por isso a consulta usa SP e só biblioteca e banda larga |

## 4. O que falta confirmar

| Item | Como confirmar |
|---|---|
| layouts do Censo de 2016–2019 e 2021 | rodar o pipeline com esses anos; a silver avisa colunas ausentes (2015, 2020 e 2022 a 2025 já conferidos) |
| URLs de F2 de 2015 a 2018 | conferir o download com `make extrair ANOS=2015-2018` (exceções em `config/pipeline.yaml`) |
| códigos 99999 e 77777 e zeros como ausência | dicionário de cada ano (88888 já confirmado) |
| data de referência de cada Censo | Leia-me de cada pacote; preencher `datas_referencia_censo` (hoje vale a regra da última quarta-feira de maio) |
