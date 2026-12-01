"""Porta para melhorar o texto de uma responsabilidade ou conquista via LLM."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
    from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
    from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
    from jobsync.curriculo.domain.refino import PedidoRefino


class MelhoradorDeItemPort(ABC):
    """Reescreve o texto de um item que o candidato está adicionando a uma experiência."""

    @abstractmethod
    def melhorar(
        self,
        destino: DestinoDoConteudo,
        texto: str,
        requisito: str,
        experiencia: ExperienciaAdaptada | None,
        contexto: ContextoVaga,
        refino: PedidoRefino,
    ) -> str:
        """Devolve o texto melhorado, só com os fatos do texto e da experiência.

        Levanta ValueError se o modelo responder fora do formato.
        """
        raise NotImplementedError
