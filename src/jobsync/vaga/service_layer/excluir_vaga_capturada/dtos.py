"""DTOs para o caso de uso ExcluirVagaCapturada."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExcluirVagaCapturadaInputDto:
    vaga_id: str
    perfil_identificador: str
