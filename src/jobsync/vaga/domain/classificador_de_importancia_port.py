"""Porta para classificar a importância de requisitos sem seção declarada no anúncio."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from jobsync.vaga.domain.analise_vaga import ImportanciaRequisito


@dataclass(frozen=True)
class PedidoDeImportancia:
    id: str
    nome: str


@dataclass(frozen=True)
class ClassificacaoDeImportancia:
    importancia: ImportanciaRequisito
    confianca: float


class ClassificadorDeImportanciaPort(ABC):
    """Classifica, a partir do texto da vaga, a importância de cada requisito pedido."""

    @abstractmethod
    def classificar(
        self, descricao_vaga: str, pedidos: Sequence[PedidoDeImportancia]
    ) -> Mapping[str, ClassificacaoDeImportancia]:
        raise NotImplementedError
