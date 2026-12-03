"""Medição da duração de etapas, para diagnosticar onde o tempo vai.

Registra uma linha por etapa no logger `jobsync.medicao`, no formato `chave=valor`, fácil de filtrar
e somar. Só entram nomes de etapa, contadores e o tipo da exceção: nunca texto do candidato nem da
vaga, nem a mensagem do erro.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

LOGGER_DE_MEDICAO = "jobsync.medicao"

_logger = logging.getLogger(LOGGER_DE_MEDICAO)


@contextmanager
def medir_etapa(
    etapa: str,
    *,
    relogio: Callable[[], float] = time.perf_counter,
    **campos: int | str,
) -> Iterator[None]:
    """Mede o bloco e registra `etapa=... duracao_ms=... [campos] resultado=ok|erro:Tipo`."""
    inicio = relogio()
    resultado = "ok"
    try:
        yield
    except BaseException as erro:
        resultado = f"erro:{type(erro).__name__}"
        raise
    finally:
        duracao_ms = round((relogio() - inicio) * 1000)
        extras = "".join(f" {chave}={valor}" for chave, valor in campos.items())
        _logger.info("etapa=%s duracao_ms=%d%s resultado=%s", etapa, duracao_ms, extras, resultado)
