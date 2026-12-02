#!/bin/sh
# Serviço carga do compose: os mesmos 01_criar_tabelas.sql e 02_carregar.sql do passo C1, e o papel do app.
set -eu
psql() { command psql -X -q -v ON_ERROR_STOP=1 "$@"; }

if [ ! -d /dados/03_gold/csv ]; then
    echo "carga: data/03_gold/csv não existe; rode o pipeline até a gold (make gold) antes." >&2
    exit 1
fi

tem_tabelas=$(psql -At -c "SELECT to_regclass('public.atendimentoescolar') IS NOT NULL")
if [ "$tem_tabelas" != "t" ]; then
    echo "carga: criando as tabelas"
    psql -f /sql/01_criar_tabelas.sql
fi
if [ "$tem_tabelas" != "t" ] || [ "${RECARREGAR:-0}" = "1" ]; then
    echo "carga: carregando data/03_gold/csv"
    # os caminhos do \copy em 02_carregar.sql são relativos à pasta de dados
    cd /dados && psql -f /sql/02_carregar.sql
fi
psql -v papel=painel_leitura -v senha="$PAINEL_SENHA" -f /carga/papel_leitura.sql
echo "carga: pronto"
