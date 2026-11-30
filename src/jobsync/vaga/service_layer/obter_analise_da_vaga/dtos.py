"""DTOs para o caso de uso ObterAnaliseDaVaga."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ObterAnaliseDaVagaInputDto:
    vaga_id: str
    perfil_identificador: str
