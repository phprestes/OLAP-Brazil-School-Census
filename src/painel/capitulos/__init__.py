"""Capítulos do painel: cada consulta vira título-conclusão, gráficos, decisão, tabela e nota."""
import logging

import pandas as pd

from painel.capitulos import (fluxo, infraestrutura, prioridades, quem_atende, retrato, salas, turmas,
                              vagas)

log = logging.getLogger(__name__)

# ordem das perguntas de um gestor: (id, rótulo, módulo, consultas necessárias)
ORDEM = [
    ("Q1", "Retrato", retrato, ["Q1a", "Q1b"]),
    ("Q6", "Vagas", vagas, ["Q6"]),
    ("Q4", "Quem atende", quem_atende, ["Q4a"]),
    ("Q2", "Fluxo", fluxo, ["Q2"]),
    ("Q5", "Escolas prioritárias", prioridades, ["Q5"]),
    ("Q3", "Turmas e professores", turmas, ["Q3"]),
    ("Q7", "Salas e equipamentos", salas, ["Q7"]),
    ("Q8", "Infraestrutura", infraestrutura, ["Q8"]),
]


def montar(resultados: dict[str, pd.DataFrame], ano: int) -> list[dict]:
    saida = []
    for cid, rotulo, modulo, precisa in ORDEM:
        base = {"id": cid, "rotulo": rotulo}
        if any(resultados.get(n) is None or resultados[n].empty for n in precisa):
            saida.append({**base, "aviso": "Sem dados para este município e ano."})
            continue
        try:
            saida.append({**base, "subtitulo": "", **modulo.montar(resultados, ano)})
        except Exception:
            # um capítulo com dados incompletos não pode derrubar os outros
            log.exception("%s: falha ao montar o capítulo", cid)
            saida.append({**base, "aviso": "Os dados deste recorte estão incompletos para este capítulo."})
    return saida
