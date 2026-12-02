# Pipeline do DW do Censo Escolar, em camadas (bronze, silver, gold) e PostgreSQL.
# Cada alvo roda um script numerado de src/pipeline/. Período, recorte e fontes:
# config/pipeline.yaml; para sobrescrever: make gold ANOS=2024 BANCO=outro
PY      ?= .venv/bin/python
export PYTHONPATH := src:.
ANOS    ?=
BANCO   ?=
OPCOES   = $(if $(ANOS),--anos $(ANOS)) $(if $(BANCO),--banco $(BANCO))

.PHONY: setup extrair bronze silver gold banco carregar validar consultas tudo \
        teste teste-integrado sinteticos relatorio

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

extrair:   ; $(PY) src/pipeline/01_extrair.py $(OPCOES)
bronze:    ; $(PY) src/pipeline/02_bronze.py $(OPCOES)
silver:    ; $(PY) src/pipeline/03_silver.py $(OPCOES)
gold:      ; $(PY) src/pipeline/04_gold.py $(OPCOES)
banco:     ; $(PY) -m censo_dw banco $(OPCOES)          # cria (ou recria) as tabelas
carregar:  ; $(PY) src/pipeline/05_carregar.py $(OPCOES)
validar:   ; $(PY) src/pipeline/06_validar.py $(OPCOES)
consultas: ; $(PY) src/pipeline/07_consultas.py $(OPCOES)

tudo: extrair bronze silver gold carregar validar consultas

# unidade e camadas em Spark sobre dados sintéticos (sem banco)
teste:
	$(PY) -m pytest -m "not banco"

# inclui o fluxo com PostgreSQL num banco separado (censo_dw_teste)
teste-integrado:
	$(PY) -m pytest

# dados sintéticos em tests/data, para rodar o pipeline sem baixar nada
sinteticos:
	$(PY) -m tests.sinteticos tests/data

relatorio:
	cd docs/relatorio/02 && latexmk -pdf -interaction=nonstopmode -outdir=.build main.tex
