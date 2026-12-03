# Um alvo por script de src/pipeline/; ANOS e BANCO sobrescrevem config/pipeline.yaml.
PY      ?= .venv/bin/python
export PYTHONPATH := src:.
ANOS    ?=
BANCO   ?=
OPCOES   = $(if $(ANOS),--anos $(ANOS)) $(if $(BANCO),--banco $(BANCO))

.PHONY: setup extrair bronze silver gold banco carregar validar consultas tudo \
        painel painel-carga painel-parar painel-local teste teste-integrado sinteticos relatorio guia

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

# painel (src/painel/): app Dash com banco próprio em containers; precisa de src/painel/.env
COMPOSE = docker compose -f src/painel/compose.yaml
painel:       ; $(COMPOSE) up --build -d
painel-carga: ; RECARREGAR=1 $(COMPOSE) run --rm carga
painel-parar: ; $(COMPOSE) down
# sem container, contra o banco local (BANCO, ou censo_dw)
painel-local:
	PAINEL_BANCO="dbname=$(or $(BANCO),censo_dw)" $(PY) -m painel

# sem PostgreSQL
teste:
	$(PY) -m pytest -m "not banco"

# inclui o banco censo_dw_teste
teste-integrado:
	$(PY) -m pytest

sinteticos:
	$(PY) -m tests.sinteticos tests/data

TEX = pdflatex -interaction=nonstopmode -halt-on-error -output-directory=.build main.tex >/dev/null

relatorio:
	cd docs/relatorio/02 && mkdir -p .build && cp referencias.bib .build/ && $(TEX) \
	  && (cd .build && bibtex main >/dev/null) && $(TEX) && $(TEX) && echo docs/relatorio/02/.build/main.pdf

# guia de leitura do trabalho inteiro (pandoc + xelatex)
guia:
	cd docs/guia && pandoc metadata.yaml guia.md -o guia.pdf --pdf-engine=xelatex --toc --number-sections \
	  -V toc-depth=2 --resource-path=. && echo docs/guia/guia.pdf
