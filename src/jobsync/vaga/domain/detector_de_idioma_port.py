"""Porta para detectar o idioma de uma descrição de vaga."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jobsync.vaga.domain.idioma_detectado import IdiomaDetectado


class DetectorDeIdiomaPort(ABC):
    """Contrato de detecção do idioma (português ou inglês) de uma descrição de vaga."""

    @abstractmethod
    def detectar(self, descricao_vaga: str) -> IdiomaDetectado:
        raise NotImplementedError
