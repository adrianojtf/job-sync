"""Configuração central do log da API: o nome da thread distingue as tarefas simultâneas."""
from __future__ import annotations

import logging

FORMATO_DO_LOG = "%(asctime)s [%(levelname)s] [%(threadName)s] %(name)s - %(message)s"


def configurar_log() -> None:
    logging.basicConfig(level=logging.INFO, format=FORMATO_DO_LOG)
