"""Executor de tarefas em threads, com teto de chamadas simultâneas por processo.

Uma instância deve ser única por processo: o semáforo dela é o teto que protege o limite de taxa dos
provedores, somando as tarefas de todas as requisições em andamento.
"""
from __future__ import annotations

import os
import threading
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait
from typing import TypeVar

from jobsync.shared_kernel.adapters.variaveis_de_ambiente import ler_inteiro
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorDeTarefas

T = TypeVar("T")

MAXIMO_PADRAO_DE_CHAMADAS = 6
VARIAVEL_DO_TETO = "JOBSYNC_MAX_CHAMADAS_IA"


class _Lote:
    """Estado de uma chamada de `executar_todas`: a primeira falha e o aviso de cancelamento."""

    def __init__(self) -> None:
        self._trava = threading.Lock()
        self.cancelado = threading.Event()
        self.primeira_falha: BaseException | None = None

    def registrar_falha(self, erro: BaseException) -> None:
        with self._trava:
            if self.primeira_falha is None:
                self.primeira_falha = erro
        self.cancelado.set()


class ExecutorDeTarefasEmThreads(ExecutorDeTarefas):
    def __init__(self, maximo_de_chamadas: int = MAXIMO_PADRAO_DE_CHAMADAS) -> None:
        if isinstance(maximo_de_chamadas, bool) or not isinstance(maximo_de_chamadas, int) or maximo_de_chamadas < 1:
            raise ValueError("O máximo de chamadas simultâneas deve ser um inteiro maior que zero.")
        self._maximo = maximo_de_chamadas
        self._semaforo = threading.BoundedSemaphore(maximo_de_chamadas)

    @classmethod
    def do_ambiente(cls, ambiente: Mapping[str, str] | None = None) -> ExecutorDeTarefasEmThreads:
        ambiente = os.environ if ambiente is None else ambiente
        return cls(ler_inteiro(ambiente, VARIAVEL_DO_TETO, padrao=MAXIMO_PADRAO_DE_CHAMADAS))

    def executar_todas(self, tarefas: Sequence[Callable[[], T]]) -> tuple[T, ...]:
        if not tarefas:
            return ()
        lote = _Lote()
        pool = ThreadPoolExecutor(max_workers=min(len(tarefas), self._maximo))
        futuros = [pool.submit(self._rodar, tarefa, lote) for tarefa in tarefas]
        wait(futuros, return_when=FIRST_EXCEPTION)
        if lote.primeira_falha is not None:
            pool.shutdown(wait=False, cancel_futures=True)
            raise lote.primeira_falha
        pool.shutdown()
        return tuple(futuro.result() for futuro in futuros)

    def _rodar(self, tarefa: Callable[[], T], lote: _Lote) -> T | None:
        with self._semaforo:
            if lote.cancelado.is_set():
                return None
            try:
                return tarefa()
            except BaseException as erro:
                lote.registrar_falha(erro)
                raise
