"""Porta para rodar tarefas independentes sem que o serviço conheça threads."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Protocol, TypeVar

T = TypeVar("T")


class ExecutorDeTarefas(Protocol):
    def executar_todas(self, tarefas: Sequence[Callable[[], T]]) -> tuple[T, ...]:
        """Roda as tarefas e devolve os resultados na ordem de entrada.

        Na primeira exceção, o que ainda não começou não roda e essa exceção é relançada.
        Uma tarefa não deve chamar `executar_todas` do mesmo executor.
        """
        ...


class ExecutorSequencial(ExecutorDeTarefas):
    """Roda uma tarefa por vez na thread chamadora: o comportamento de antes da paralelização."""

    def executar_todas(self, tarefas: Sequence[Callable[[], T]]) -> tuple[T, ...]:
        return tuple(tarefa() for tarefa in tarefas)
