"""Capítulos do painel: cada consulta vira título-conclusão, gráficos, decisão, tabela e nota."""
import logging

import pandas as pd

from painel.capitulos import (comum, fluxo, infraestrutura, prioridades, quem_atende, retrato, salas, turmas,
                              vagas)

log = logging.getLogger(__name__)

SEM_DADOS = "Sem dados para este município e ano."
SEM_IDEB = "Sem edição do IDEB até este ano, ou sem escolas com IDEB neste recorte."

# ordem das perguntas P1 a P6 do relatório e dos slides: (id, rótulo, módulo, consultas necessárias)
ORDEM = [
    ("Q1", "Retrato", retrato, ["Q1a", "Q1b"]),
    ("Q6", "Vagas", vagas, ["Q6"]),
    ("Q4", "Quem atende", quem_atende, ["Q4a"]),
    ("Q3", "Professores e turmas", turmas, ["Q3"]),
    ("Q7", "Salas e equipamentos", salas, ["Q7"]),
    ("Q2", "Atraso e abandono", fluxo, ["Q2"]),
    ("Q5", "Escolas prioritárias", prioridades, ["Q5"], SEM_IDEB),
    ("Q8", "Infraestrutura", infraestrutura, ["Q8"], SEM_IDEB),
]


def montar(resultados: dict[str, pd.DataFrame], ano: int) -> list[dict]:
    saida, onde = [], comum.local(resultados)
    for cid, rotulo, modulo, precisa, *aviso in ORDEM:
        base = {"id": cid, "rotulo": rotulo}
        if any(resultados.get(n) is None or resultados[n].empty for n in precisa):
            saida.append({**base, "aviso": aviso[0] if aviso else SEM_DADOS})
            continue
        try:
            saida.append({**base, "subtitulo": "", **modulo.montar(resultados, ano, onde)})
        except Exception:
            # um capítulo com dados incompletos não pode derrubar os outros
            log.exception("%s: falha ao montar o capítulo", cid)
            saida.append({**base, "aviso": "Os dados deste recorte estão incompletos para este capítulo."})
    return saida
