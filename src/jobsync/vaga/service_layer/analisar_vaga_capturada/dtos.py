"""DTOs para o caso de uso AnalisarVagaCapturada."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AnalisarVagaCapturadaInputDto:
    vaga_id: str
    perfil_identificador: str
