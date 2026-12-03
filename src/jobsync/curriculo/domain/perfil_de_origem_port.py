"""Porta para ler o perfil que sustenta o rascunho do currículo adaptado."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem


class PerfilDeOrigemPort(ABC):
    """Contrato de leitura do perfil de origem, implementado na composição a partir do perfil estruturado."""

    @abstractmethod
    def buscar(self, perfil_identificador: str) -> PerfilDeOrigem | None:
        """Devolve o perfil do identificador informado, ou None se não existir."""
        raise NotImplementedError
