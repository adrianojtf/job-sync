"""Porta para avaliar, por significado, se trechos do currículo comprovam um requisito."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from jobsync.vaga.domain.analise_vaga import RequisitoTecnico

NIVEL_MAXIMO_DE_USO = 4


@dataclass(frozen=True)
class PedidoDeEvidencia:
    """`trechos` já chegam sem dados pessoais; `indice` liga a resposta ao requisito avaliado."""

    indice: int
    requisito: RequisitoTecnico
    trechos: tuple[str, ...]


@dataclass(frozen=True)
class RespostaDeEvidencia:
    """`comprova` é a certeza de 0 a 1; `nivel_de_uso`: 0 nenhuma, 1 citado, 2 usado, 3 com resultados, 4 aprofundado."""

    indice: int
    comprova: float
    nivel_de_uso: int

    def __post_init__(self) -> None:
        if not math.isfinite(self.comprova) or not 0 <= self.comprova <= 1:
            raise ValueError("A certeza da evidência deve estar entre 0 e 1.")
        if not 0 <= self.nivel_de_uso <= NIVEL_MAXIMO_DE_USO:
            raise ValueError("O nível de uso deve estar entre 0 e 4.")


class AvaliadorDeEvidenciaPort(ABC):
    """Levanta `RuntimeError` ou `ValueError` quando não consegue responder."""

    @abstractmethod
    def avaliar(self, pedidos: Sequence[PedidoDeEvidencia]) -> tuple[RespostaDeEvidencia, ...]:
        raise NotImplementedError
