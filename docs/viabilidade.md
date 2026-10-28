# Viabilidade: o modelo cabe nos dados?

Verificação do modelo ([`modelagem.md`](modelagem.md)) contra os arquivos oficiais, com São Carlos como teste. **[V]** conferido nos arquivos; **[P]** pendente. Detalhes das fontes em [`dados-e-perguntas.md`](dados-e-perguntas.md).

## 1. Estrelas

| Estrela | Veredito | Evidência |
|---|---|---|
| 1 Matrícula | cabe no grão de etapa | colunas por etapa em 2015, 2020, 2022–2025; séries só de 2023 em diante; em 2024 a soma das séries bate com o total da etapa em todas as escolas de São Carlos [V] |
| 2 Rendimento e distorção | cabe | 22 planilhas de 2015 a 2025, taxas por etapa em todos os anos; ano do arquivo = ano letivo (96 de 96 taxas iguais às do IDEB 2021) [V] |
| 3 Turmas e docentes | cabe | `QT_TUR_*` e `QT_DOC_*` por etapa em todos os anos; em 2025, tabelas Turma e Docente [V] |
| 4 Desempenho escolar | cabe | arquivo da edição de 2025 com todas as edições; códigos casam com o Censo de 2024 em 29 de 29 (anos iniciais), 28 de 28 (anos finais) e 25 de 26 (médio); a que falta foi extinta em 2022 e casa com Censos anteriores [V] |
| 5 Formação docente | cabe | AFD de 2016 a 2025 (2023 a 2025 abertos), mesmo cabeçalho; grupos somam 100% [V] |
| 6 População | cabe, um ano | SIDRA 9514, Censo 2022; SP em uma chamada [V] |
| 7 Infraestrutura | cabe | salas e equipamentos de 2015 a 2025; código 88888 a tratar; transporte fora (só de 2023 em diante) [V] |

## 2. Dimensões

| Dimensão | Evidência |
|---|---|
| tempo | gerada a partir dos anos das fontes |
| escola | `CO_ENTIDADE`, `NO_ENTIDADE`, `TP_LOCALIZACAO`, `TP_DEPENDENCIA`, `CO_MUNICIPIO` em todos os anos [V]; endereço, bairro e distrito ficam fora por não serem contínuos [V] |
| etapa | de-para entre colunas de etapa de F1, F2 e arquivos do IDEB; definido no relatório |
| infraestrutura | as 10 flags existem de 2015 a 2025 [V] |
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
| Q7 | cabe | matrículas por sala 2024: estadual 43,9, municipal 27,2, privada 16,5 [V]; turmas por sala é a leitura principal |
| Q8 | cabe | 28 escolas de anos finais do arquivo do IDEB em 8 combinações de infraestrutura (Censo 2023) [V]; mais informativa por UF ou país |

## 4. O que falta confirmar

| Item | Como confirmar |
|---|---|
| layouts do Censo de 2016–2019 e 2021 | abrir os arquivos (2015, 2020 e 2022 a 2025 já conferidos) |
| códigos 99999 e 77777 e zeros como ausência | dicionário de cada ano (88888 já confirmado) |
| de-para de etapas | montar e testar na Silver |
